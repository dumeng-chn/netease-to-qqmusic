#!/usr/bin/env python3
"""把网易云歌单歌曲匹配到 QQ 音乐（只匹配，不导入）。

匹配优先级（从高到低）：
1. 歌名精确 + 歌手一致 + 专辑一致
2. 歌名精确 + 歌手一致
3. 歌名部分包含 + 歌手一致 + 专辑一致
4. 歌名部分包含 + 歌手一致
5. 歌名部分包含（兜底，返回第一个候选）

主搜索关键词为「歌名 + 第一歌手」，命中不了再仅用歌名兜底搜一次。
输出 match_result.json，每条含网易云侧与 QQ 音乐侧的歌名/歌手/专辑及一致性标记，
供 gen_compare.py 生成导入前后对比表。
"""

import argparse
import asyncio
import json
from pathlib import Path

from qqmusic_api import Client
from qqmusic_api.models.request import Credential
from qqmusic_api.modules.search import SearchType


def norm(text: str) -> str:
    """归一化：去标点、转小写、仅保留字母数字，用于歌名/歌手/专辑比较。"""
    return "".join(ch for ch in text.lower() if ch.isalnum())


def artist_ok(candidate, arts) -> bool:
    """候选歌手是否包含网易云侧的全部歌手（按 / 分割后逐个比对）。"""
    if not arts:
        return True
    joined = "".join(norm(x.name) for x in (candidate.singer or []))
    return any(a and a in joined for a in arts)


def album_ok(candidate, album_norm: str) -> bool:
    """候选专辑名与网易云专辑名是否一致（归一化后精确相等）。"""
    if not album_norm:
        return False
    cand_album = norm((candidate.album.name if candidate.album else "") or "")
    return bool(cand_album) and cand_album == album_norm


def pick_best(candidates, name: str, artist: str, album: str):
    """在候选中选最优：优先歌名精确，其次歌手一致，再次专辑一致。"""
    if not candidates:
        return None
    name_n = norm(name)
    arts = [norm(a) for a in artist.split("/") if a.strip()]
    album_n = norm(album) if album else ""
    exact = [c for c in candidates if norm(c.name or "") == name_n]
    partial = [
        c for c in candidates
        if name_n and (name_n in norm(c.name or "") or norm(c.name or "") in name_n)
    ]
    for tier in (exact, partial):
        if not tier:
            continue
        for c in tier:
            if artist_ok(c, arts) and album_ok(c, album_n):
                return c
        for c in tier:
            if artist_ok(c, arts):
                return c
        return tier[0]
    return None


async def search_all(client, songs, name_only: bool = False):
    """批量搜索；返回与 songs 等长的结果列表（异常 -> None）。"""
    reqs = []
    for s in songs:
        if name_only:
            kw = s["name"]
            num = 15
        else:
            artist = s["artist"].split("/")[0].strip()
            kw = f"{s['name']} {artist}".strip()
            num = 10
        reqs.append(client.search.search_by_type(kw, search_type=SearchType.SONG, num=num))
    results = await client.gather(reqs, batch_size=20, return_exceptions=True)
    return [None if isinstance(r, Exception) else (r.song or []) for r in results]


async def main() -> None:
    ap = argparse.ArgumentParser(description="匹配网易云歌单歌曲到 QQ 音乐（只匹配不导入）")
    ap.add_argument("--netease-json", required=True, help="fetch_netease.py 产出的 JSON")
    ap.add_argument("--credential", required=True, help="qqmusic_login.py 产出的 credential.json")
    ap.add_argument("--output", required=True, help="match_result.json 输出路径")
    args = ap.parse_args()

    data = json.loads(Path(args.netease_json).read_text(encoding="utf-8"))
    songs = data["songs"]
    cred = Credential.model_validate(json.loads(Path(args.credential).read_text(encoding="utf-8")))
    print(f"共 {len(songs)} 首歌待匹配", flush=True)

    async with Client(credential=cred) as client:
        print("开始主搜索（批量）...", flush=True)
        prim = await search_all(client, songs, name_only=False)
        print("主搜索完成", flush=True)

        matched = {}
        unmatched_idx = []
        for idx, s in enumerate(songs):
            m = pick_best(prim[idx], s["name"], s["artist"], s.get("album", ""))
            if m is not None:
                matched[idx] = (s, m)
            else:
                unmatched_idx.append(idx)
        print(f"第一轮匹配 {len(matched)} 首，待补搜 {len(unmatched_idx)} 首", flush=True)

        if unmatched_idx:
            fb_songs = [songs[i] for i in unmatched_idx]
            fb = await search_all(client, fb_songs, name_only=True)
            still = []
            for i, idx in enumerate(unmatched_idx):
                s = songs[idx]
                m = pick_best(fb[i], s["name"], s["artist"], s.get("album", ""))
                if m is not None:
                    matched[idx] = (s, m)
                else:
                    still.append(idx)
            unmatched_idx = still
            print(f"兜底后匹配 {len(matched)} 首，仍未匹配 {len(unmatched_idx)} 首", flush=True)

    matched_rows = []
    for idx in sorted(matched):
        s, m = matched[idx]
        qq_singer = "/".join(x.name for x in (m.singer or []))
        qq_album = (m.album.name if m.album else "") or ""
        name_same = norm(s["name"]) == norm(m.name or "")
        arts = [norm(a) for a in s["artist"].split("/") if a.strip()]
        if arts:
            joined = "".join(norm(x.name) for x in (m.singer or []))
            artist_same = all(a and a in joined for a in arts)
        else:
            artist_same = True
        album_same = bool(norm(s.get("album", ""))) and norm(qq_album) == norm(s.get("album", ""))
        matched_rows.append({
            "idx": idx,
            "name": s["name"],
            "artist": s["artist"],
            "album": s.get("album", ""),
            "qq_id": m.id,
            "qq_type": m.type if m.type in (1, 2, 6) else 1,
            "qq_name": m.name,
            "qq_singer": qq_singer,
            "qq_album": qq_album,
            "name_same": name_same,
            "artist_same": artist_same,
            "album_same": album_same,
        })

    unmatched = [{"idx": i, "name": songs[i]["name"], "artist": songs[i]["artist"],
                  "album": songs[i].get("album", "")} for i in unmatched_idx]

    out = {
        "total": len(songs),
        "matched_count": len(matched_rows),
        "unmatched_count": len(unmatched),
        "matched": matched_rows,
        "unmatched": unmatched,
    }
    Path(args.output).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    diff = [r for r in matched_rows if not (r["name_same"] and r["artist_same"])]
    print(f"最终匹配 {len(matched_rows)} 首 / 未匹配 {len(unmatched)} 首", flush=True)
    print(f"其中歌名或歌手不一致 {len(diff)} 首（供对比表核对）", flush=True)
    for u in unmatched[:40]:
        print("  未匹配:", u["idx"] + 1, u["name"], "|", u["artist"])


if __name__ == "__main__":
    asyncio.run(main())
