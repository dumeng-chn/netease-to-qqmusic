# netease-to-qqmusic

把网易云音乐歌单迁移到 QQ 音乐的 WorkBuddy 技能。

给定一个网易云歌单链接，自动拉取歌单（含专辑信息）、扫码登录 QQ 音乐、按「歌名 + 歌手 + 专辑」三要素匹配、生成导入前后对比表供确认，确认后新建歌单并严格按原顺序导入。

## 功能特性

- **拉取歌单（含专辑）**：调用网易云公开接口，完整拉取歌单，保留每首歌的专辑字段和原始顺序
- **三要素匹配**：优先「歌名精确 + 歌手一致 + 专辑一致」；同名同歌手有多个版本时（单曲 / Remix / Live / OST 等）优先选专辑一致的版本
- **导入前后对比表**：生成可交互 HTML 对比表，列出导入前（网易云）与导入后（QQ 音乐）的歌名、歌手、专辑，高亮差异，支持筛选和搜索
- **先确认再导入**：两阶段流程，用户确认对比表后才正式导入，避免误导入错误版本
- **严格保持顺序**：通过倒序添加规避 QQ 音乐 `add_songs` 插顶导致的整体倒序

## 工作流程

```
拉取网易云歌单 → 扫码登录 QQ 音乐 → 匹配歌曲 → 生成对比表 → 用户确认 → 正式导入
```

| 步骤 | 脚本 | 说明 |
|------|------|------|
| 1 | `scripts/fetch_netease.py` | 拉取网易云歌单（含专辑），产出 JSON |
| 2 | `scripts/qqmusic_login.py` | 扫码登录，产出二维码与本地凭证 |
| 3 | `scripts/match.py` | 匹配歌曲（只匹配不导入），产出匹配结果 |
| 4 | `scripts/gen_compare.py` | 生成导入前后对比表 HTML |
| 5 | `scripts/import_playlist.py` | 用户确认后正式导入并校验 |

## 目录结构

```
netease-to-qqmusic/
├── SKILL.md                     # 技能定义与工作流
├── skill-dependencies.json      # 依赖与环境检查清单
├── scripts/
│   ├── check_environment.py     # 启动前只读环境检查
│   ├── fetch_netease.py         # 拉取网易云歌单
│   ├── qqmusic_login.py         # 扫码登录 QQ 音乐
│   ├── match.py                 # 匹配歌曲（专辑优先）
│   ├── gen_compare.py           # 生成对比表
│   └── import_playlist.py       # 正式导入
└── references/
    └── setup-guide.md           # 依赖安装与配置指南
```

## 依赖

- Python 3.10+
- [qqmusic-api-python](https://pypi.org/project/qqmusic-api-python/) 0.7.x

## 使用方法

在 WorkBuddy 中安装本技能后，直接说「把网易云歌单导入到 QQ 音乐」并附上歌单链接即可，例如：

> 把 https://music.163.com/playlist?id=11610254 导入到我的 QQ 音乐

## 安全说明

- 仅迁移歌单条目，不下载音频文件
- 登录凭证仅保存在本地 `credential.json`，不回显、不写源码、不上传
- 只新建歌单，不删除、不修改已有歌单

## License

[MIT](LICENSE)
