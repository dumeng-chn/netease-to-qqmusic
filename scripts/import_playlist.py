#!/usr/bin/env python3
"""把 match.py 产出的匹配结果正式导入 QQ 音乐：新建歌单 → 倒序添加 → 读回校验 → 写报告。

QQ 音乐的 add_songs 是逐首插入列表顶部，正序添加会得到整体倒序；
因此这里按匹配结果倒序添加，最终得到与网易云一致的正序。
"""

import argparse
import asyncio
import json
from pathlib import Path

from qqmusic_api import Client
from qqmusic_api.models.request import Credential


def order_check(want: list[int], got: list[int]):
    """got 应是 want 去掉重复项后的有序子序列；返回 (是否一致, 已匹配位数)。"""
    j = 0
    seen = set()
    for w in want:
        if j < len(got) and got[j] == w:
            j += 1
            seen.add(w)
        elif w in seen:
            continue
        else:
            return False, j
    return j == len(got), j


async def main() -> None:
    ap = argparse.ArgumentParser(description="把匹配结果导入 QQ 音乐新歌单")
    ap.add_argument("--match-json", required=True, help="match.py 产出的 match_result.json")
    ap.add_argument("--credential", required=True, help="qqmusic_login.py 产出的 credential.json")
    ap.add_argument("--playlist-name", required=True, help="新建 QQ 音乐歌单名")
    ap.add_argument("--output-dir", required=True, help="报告输出目录")
    ap.add_argument("--batch", type=int, default=50, help="每批添加歌曲数")
    args = ap.parse_args()

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    mr = json.loads(Path(args.match_json).read_text(encoding="utf-8"))
    matched = sorted(mr["matched"], key=lambda x: x["idx"])
    song_infos = [(m["qq_id"], m["qq_type"]) for m in matched]
    cred = Credential.model_validate(json.loads(Path(args.credential).read_text(encoding="utf-8")))
    print(f"待导入 {len(song_infos)} 首", flush=True)

    async with Client(credential=cred) as client:
        created = await client.songlist.create(args.playlist_name, credential=cred)
        dirid, tid = created.dirid, created.id
        print(f"歌单已创建：{created.name}（tid={tid}, dirid={dirid}）", flush=True)

        reversed_infos = list(reversed(song_infos))
        total_ok = 0
        for i in range(0, len(reversed_infos), args.batch):
            chunk = reversed_infos[i:i + args.batch]
            ok = await client.songlist.add_songs(dirid=dirid, song_info=chunk, tid=tid, credential=cred)
            print(f"导入批次 {i // args.batch + 1}: {len(chunk)} 首 -> {'成功' if ok else '失败'}", flush=True)
            if ok:
                total_ok += len(chunk)
            await asyncio.sleep(0.4)

        print(f"add_songs 累计成功 {total_ok}/{len(song_infos)}", flush=True)

        readback = await client.songlist.get_detail(tid, dirid=dirid, num=100).collect_items()
        got_ids = [s.id for s in readback]
        ok_flag, ok_positions = order_check([m["qq_id"] for m in matched], got_ids)

        report = {
            "playlist_name": created.name,
            "tid": tid,
            "dirid": dirid,
            "link": f"https://y.qq.com/n/ryqq/playlist/{tid}",
            "source_count": len(matched) + len(mr.get("unmatched", [])),
            "matched_count": len(matched),
            "unmatched": mr.get("unmatched", []),
            "imported_count": len(got_ids),
            "order_ok": ok_flag,
            "order_matched_positions": ok_positions,
        }
        report_file = out_dir / "import_report.json"
        report_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({
            "playlist_name": created.name,
            "link": report["link"],
            "matched_count": len(matched),
            "imported_count": len(got_ids),
            "order_ok": ok_flag,
        }, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
