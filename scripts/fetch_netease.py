#!/usr/bin/env python3
"""拉取网易云歌单全部歌曲（按原顺序），输出 JSON。仅使用标准库，无需登录。"""

import argparse
import json
import time
import urllib.parse
import urllib.request

HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": "https://music.163.com"}


def get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    ap = argparse.ArgumentParser(description="拉取网易云歌单全部歌曲（按原顺序）")
    ap.add_argument("--playlist-id", required=True, help="网易云歌单 ID")
    ap.add_argument("--output", required=True, help="输出 JSON 文件路径")
    args = ap.parse_args()

    detail_url = f"https://music.163.com/api/v6/playlist/detail?id={args.playlist_id}"
    data = get_json(detail_url)
    playlist = data["playlist"]
    track_ids = [item["id"] for item in playlist.get("trackIds", [])]
    print(f"歌单：{playlist.get('name', '')}，共 {len(track_ids)} 首", flush=True)

    songs = []
    batch = 100
    for start in range(0, len(track_ids), batch):
        segment = track_ids[start:start + batch]
        payload = json.dumps([{"id": str(x)} for x in segment])
        song_url = "https://music.163.com/api/v3/song/detail?c=" + urllib.parse.quote(payload)
        resp = get_json(song_url)
        mapping = {s["id"]: s for s in resp.get("songs", [])}
        for song_id in segment:
            item = mapping.get(song_id)
            if item is None:
                songs.append({"name": "", "artist": "", "album": ""})
                continue
            artists = item.get("ar", [])
            artist = "/".join(a["name"] for a in artists) if artists else ""
            album = (item.get("al") or {}).get("name", "")
            songs.append({"name": item.get("name", ""), "artist": artist, "album": album})
        print(f"已拉取 {start + len(segment)}/{len(track_ids)}", flush=True)
        time.sleep(0.2)

    result = {"name": playlist.get("name", ""), "count": len(songs), "songs": songs}
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"已保存 {len(songs)} 首歌到 {args.output}", flush=True)


if __name__ == "__main__":
    main()
