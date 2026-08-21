#!/usr/bin/env python3
"""生成「导入前 vs 导入后」对比表 HTML（深色主题，支持筛选与搜索，含专辑列）。

输入 match.py 产出的 match_result.json，输出一张可交互的对比表：
列出导入前（网易云）与导入后（QQ 音乐）的歌名、歌手、专辑，并高亮标注差异。
"""

import argparse
import json
from collections import Counter
from pathlib import Path

CATEGORY_LABEL = {
    "name": "歌名不同",
    "artist": "歌手写法不同",
    "album": "专辑不同",
    "unmatched": "未匹配",
}


def classify(m):
    """返回差异类别标签列表；空列表表示完全一致。"""
    tags = []
    if not m.get("name_same", True):
        tags.append("name")
    if not m.get("artist_same", True):
        tags.append("artist")
    if not m.get("album_same", True) and m.get("album") and m.get("qq_album"):
        tags.append("album")
    return tags


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def main() -> None:
    ap = argparse.ArgumentParser(description="生成导入前后对比表 HTML")
    ap.add_argument("--match-json", required=True, help="match.py 产出的 match_result.json")
    ap.add_argument("--netease-json", required=False, help="可选：fetch_netease.py 产出，用于读取歌单名")
    ap.add_argument("--output", required=True, help="输出 HTML 路径")
    args = ap.parse_args()

    mr = json.loads(Path(args.match_json).read_text(encoding="utf-8"))
    matched = mr["matched"]
    unmatched = mr.get("unmatched", [])

    playlist_name = "网易云歌单"
    if args.netease_json:
        ne = json.loads(Path(args.netease_json).read_text(encoding="utf-8"))
        playlist_name = ne.get("name", playlist_name)

    total = len(matched) + len(unmatched)
    stats = Counter()
    rows_data = []

    for m in matched:
        tags = classify(m)
        key = "ok" if not tags else "+".join(sorted(tags))
        stats[key] += 1
        rows_data.append({
            "idx": m["idx"] + 1,
            "name": m["name"],
            "artist": m["artist"],
            "album": m.get("album", ""),
            "qq_name": m["qq_name"],
            "qq_singer": m["qq_singer"],
            "qq_album": m.get("qq_album", ""),
            "tags": tags,
        })

    for u in unmatched:
        stats["unmatched"] += 1
        rows_data.append({
            "idx": u["idx"] + 1,
            "name": u["name"],
            "artist": u["artist"],
            "album": u.get("album", ""),
            "qq_name": "（未匹配）",
            "qq_singer": "（未匹配）",
            "qq_album": "",
            "tags": ["unmatched"],
        })

    rows_data.sort(key=lambda x: x["idx"])
    ok_count = stats["ok"]
    diff_count = total - ok_count - stats.get("unmatched", 0)

    data_json = json.dumps(rows_data, ensure_ascii=False)
    label_json = json.dumps(CATEGORY_LABEL, ensure_ascii=False)

    html_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>网易云 → QQ 音乐 导入对比表</title>
<style>
  :root {{ --bg:#0f1115; --card:#171a21; --card2:#1d212b; --fg:#e8eaf0; --muted:#8b91a0;
         --brand:#31c27c; --line:#262b36; --ok:#31c27c; --name:#d9a441; --artist:#7c6cf0; --album:#38bdf8; --both:#e0566b; --unmatched:#e0566b; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif; background:var(--bg); color:var(--fg); line-height:1.55; }}
  .wrap {{ max-width:1240px; margin:0 auto; padding:28px 18px 60px; }}
  h1 {{ font-size:21px; margin:0 0 2px; }}
  .sub {{ color:var(--muted); font-size:13px; margin-bottom:18px; }}
  .stats {{ display:flex; gap:12px; flex-wrap:wrap; margin:16px 0; }}
  .stat {{ flex:1; min-width:120px; background:var(--card); border:1px solid var(--line); border-radius:12px; padding:13px 15px; }}
  .stat .n {{ font-size:26px; font-weight:700; }}
  .stat .l {{ font-size:12px; color:var(--muted); margin-top:2px; }}
  .stat.ok .n {{ color:var(--ok); }}
  .stat.diff .n {{ color:var(--both); }}
  .stat.unmatched .n {{ color:var(--unmatched); }}
  .toolbar {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin:18px 0 10px; }}
  .toolbar input[type=search] {{ flex:1; min-width:220px; background:var(--card); border:1px solid var(--line); border-radius:9px; color:var(--fg); padding:9px 13px; font-size:14px; }}
  .toolbar input[type=search]:focus {{ outline:none; border-color:var(--brand); }}
  .fbtn {{ background:var(--card); border:1px solid var(--line); color:var(--muted); border-radius:9px; padding:8px 14px; font-size:13px; cursor:pointer; }}
  .fbtn.on {{ background:var(--brand); border-color:var(--brand); color:#fff; }}
  .legend {{ font-size:12px; color:var(--muted); margin:6px 0 10px; }}
  .legend span {{ margin-right:14px; }}
  .dot {{ display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:5px; vertical-align:middle; }}
  .scroll {{ max-height:64vh; overflow:auto; border:1px solid var(--line); border-radius:12px; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  thead th {{ position:sticky; top:0; background:var(--card2); color:var(--muted); font-weight:600; text-align:left; padding:10px 10px; z-index:2; border-bottom:1px solid var(--line); }}
  tbody td {{ padding:8px 10px; border-bottom:1px solid var(--line); vertical-align:top; }}
  tbody tr:hover {{ background:rgba(49,194,124,.06); }}
  td.idx {{ color:var(--muted); width:44px; }}
  tr.has-diff td {{ background:rgba(217,164,65,.05); }}
  tr.unmatched td {{ background:rgba(224,86,107,.12); }}
  .tag {{ display:inline-block; font-size:10.5px; padding:1px 7px; border-radius:20px; margin-left:5px; vertical-align:middle; }}
  .tag.name {{ background:rgba(217,164,65,.18); color:var(--name); }}
  .tag.artist {{ background:rgba(124,108,240,.18); color:var(--artist); }}
  .tag.album {{ background:rgba(56,189,248,.18); color:var(--album); }}
  .tag.unmatched {{ background:rgba(224,86,107,.22); color:var(--unmatched); }}
  .album {{ font-size:11.5px; color:var(--muted); margin-top:2px; }}
  .arrow {{ color:var(--muted); }}
  .empty {{ text-align:center; color:var(--muted); padding:40px; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>网易云 → QQ 音乐 · 导入对比表</h1>
  <div class="sub">歌单：{esc(playlist_name)} · 共 {total} 首 · 确认无误后再正式导入</div>

  <div class="stats">
    <div class="stat ok"><div class="n">{ok_count}</div><div class="l">完全一致</div></div>
    <div class="stat diff"><div class="n">{diff_count}</div><div class="l">有差异（需核对）</div></div>
    <div class="stat unmatched"><div class="n">{stats.get("unmatched", 0)}</div><div class="l">未匹配</div></div>
  </div>

  <div class="toolbar">
    <button class="fbtn on" data-f="all">全部</button>
    <button class="fbtn" data-f="diff">仅看有差异</button>
    <button class="fbtn" data-f="ok">仅看完全一致</button>
    <input type="search" id="q" placeholder="搜索歌名 / 歌手 / 专辑…">
  </div>

  <div class="legend">
    <span><i class="dot" style="background:var(--name)"></i>歌名不同</span>
    <span><i class="dot" style="background:var(--artist)"></i>歌手写法不同</span>
    <span><i class="dot" style="background:var(--album)"></i>专辑不同</span>
    <span><i class="dot" style="background:var(--unmatched)"></i>未匹配</span>
  </div>

  <div class="scroll">
    <table id="tbl">
      <thead>
        <tr>
          <th style="width:44px">#</th>
          <th>导入前歌名</th><th>导入前歌手</th><th>导入前专辑</th>
          <th class="arrow">→</th>
          <th>导入后歌名</th><th>导入后歌手</th><th>导入后专辑</th>
        </tr>
      </thead>
      <tbody id="tbody"></tbody>
    </table>
  </div>
</div>

<script>
const ROWS = {data_json};
const LABEL = {label_json};
const tbody = document.getElementById('tbody');
let curFilter = 'all';

function render() {{
  const q = document.getElementById('q').value.trim().toLowerCase();
  tbody.innerHTML = '';
  let shown = 0;
  for (const r of ROWS) {{
    const isOk = r.tags.length === 0;
    if (curFilter === 'diff' && isOk) continue;
    if (curFilter === 'ok' && !isOk) continue;
    if (q) {{
      const hay = (r.name + r.artist + r.album + r.qq_name + r.qq_singer + r.qq_album).toLowerCase();
      if (!hay.includes(q)) continue;
    }}
    shown++;
    const tr = document.createElement('tr');
    tr.className = r.tags.includes('unmatched') ? 'unmatched' : (isOk ? 'ok' : 'has-diff');
    const tags = r.tags.map(t => '<span class="tag ' + t + '">' + (LABEL[t] || t) + '</span>').join('');
    tr.innerHTML =
      '<td class="idx">' + r.idx + '</td>' +
      '<td>' + esc(r.name) + '</td>' +
      '<td>' + esc(r.artist) + '</td>' +
      '<td class="album">' + esc(r.album) + '</td>' +
      '<td class="arrow">→</td>' +
      '<td>' + esc(r.qq_name) + tags + '</td>' +
      '<td>' + esc(r.qq_singer) + '</td>' +
      '<td class="album">' + esc(r.qq_album) + '</td>';
    tbody.appendChild(tr);
  }}
  if (!shown) tbody.innerHTML = '<tr><td colspan="8" class="empty">没有符合条件的结果</td></tr>';
}}

document.querySelectorAll('.fbtn').forEach(b => {{
  b.addEventListener('click', () => {{
    document.querySelectorAll('.fbtn').forEach(x => x.classList.remove('on'));
    b.classList.add('on');
    curFilter = b.dataset.f;
    render();
  }});
}});
document.getElementById('q').addEventListener('input', render);
render();
</script>
</body>
</html>
"""
    Path(args.output).write_text(html_doc, encoding="utf-8")
    print(f"written {args.output}")
    print(f"统计：完全一致 {ok_count}，有差异 {diff_count}，未匹配 {stats.get('unmatched', 0)}")


if __name__ == "__main__":
    main()
