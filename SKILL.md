---
name: netease-to-qqmusic
description: "把网易云音乐歌单迁移到 QQ 音乐：拉取歌单（含专辑）、扫码登录、按歌名+歌手+专辑匹配、生成导入前后对比表供用户确认、确认后新建歌单并严格按原顺序导入。当用户说“把网易云歌单导入到 QQ 音乐”“网易云歌单转 QQ 音乐”“把这个歌单搬到 QQ 音乐”“先出对比表再导入”“按专辑匹配”时使用。"
version: 2.0.0
agent_created: true
---

# 网易云歌单 → QQ 音乐迁移

把用户指定的网易云歌单完整迁移到 QQ 音乐，采用两阶段：先匹配并生成导入前后对比表供确认，确认后再正式导入。全程按原顺序，并按歌名、歌手、专辑三要素匹配。

## 何时使用

- 用户给了网易云歌单链接（形如 `https://music.163.com/playlist?id=11610254`）或歌单 ID，要把歌单搬到 QQ 音乐。
- 用户说"把网易云歌单导入到 QQ 音乐""网易云歌单转 QQ 音乐""把这个歌单搬到 QQ 音乐""把网易云收藏的歌同步到 QQ 音乐"。
- 用户要求"先出对比表再导入""按专辑匹配""Live 版优先"等。
- 只做网易云 → QQ 音乐单方向；不下载音频文件、不做 QQ → 网易云反向迁移。

## 前置环境检查

先运行只读环境检查（不安装、不登录）：

```bash
python scripts/check_environment.py --network
```

按返回的 `status` 路由：

- `ready`：直接进入下方流程。
- `needs_setup`：只展示缺失依赖（Python 或 qqmusic-api-python）的安装步骤，见 @references/setup-guide.md；装完重检。
- `partial` / `unavailable`：按脚本输出的 `functional_degradations` 降级或恢复，不猜测结果顶替。

## 流程

### 阶段一：匹配 + 对比表确认

1. **确认输入**：拿到网易云歌单 ID。从链接 `music.163.com/playlist?id=<id>` 提取，或用户直接给 ID。

2. **拉取源歌单**（仅标准库，无需登录）：

   ```bash
   python scripts/fetch_netease.py --playlist-id <id> --output <dir>/netease_playlist.json
   ```

   产出 `{name, count, songs:[{name, artist, album}]}`，songs 严格按原顺序，每条都带专辑字段。

3. **扫码登录 QQ 音乐**：

   ```bash
   python scripts/qqmusic_login.py --output-dir <dir>
   ```

   脚本生成二维码 PNG 并打印路径；把二维码展示给用户，让用户用手机 QQ 或 QQ 音乐 App 扫码。成功后本地生成 `credential.json`。用户没反应时先确认二维码是否已展示、是否已扫码。

4. **匹配（只匹配，不导入）**：

   ```bash
   python scripts/match.py --netease-json <dir>/netease_playlist.json --credential <dir>/credential.json --output <dir>/match_result.json
   ```

   产出 `match_result.json`，每条含网易云侧与 QQ 音乐侧的歌名、歌手、专辑及一致性标记。匹配优先"歌名精确 + 歌手一致 + 专辑一致"，命中不了再歌名兜底。

5. **生成对比表**：

   ```bash
   python scripts/gen_compare.py --match-json <dir>/match_result.json --netease-json <dir>/netease_playlist.json --output <dir>/导入对比表.html
   ```

   对比表列出导入前（网易云）与导入后（QQ 音乐）的歌名、歌手、专辑，高亮标注差异，支持按差异筛选和搜索。

6. **用户确认**：把对比表展示给用户。用户确认无误后进入阶段二。用户指出个别歌要换版本时，用「歌名 + 歌手 + 专辑名」在 QQ 音乐搜索定位正确目标，再直接编辑 `match_result.json` 对应条目的 `qq_id`/`qq_name`/`qq_singer`/`qq_album`，重新生成对比表，直到用户确认。

### 阶段二：导入

7. **正式导入**：

   ```bash
   python scripts/import_playlist.py --match-json <dir>/match_result.json --credential <dir>/credential.json --playlist-name "<歌单名>" --output-dir <dir>
   ```

   脚本按顺序完成：新建歌单 → 倒序添加 → 读回校验 → 写 `import_report.json`。

8. **汇报**：给出新歌单链接 `https://y.qq.com/n/ryqq/playlist/<tid>`、导入数、未匹配清单、顺序核对结论。多次重导会产生多个同名歌单，提醒用户只保留最新一个、删除旧歌单。

## Gotchas（必须遵守）

- **QQ 音乐 `add_songs` 逐首插入列表顶部**：正序添加会得到整体倒序。脚本已用"倒序添加"得到正序，不要改回正序。
- **网易云 v6 歌单详情的 `tracks` 只有 6 首**：必须用 v3 `song/detail?c=[...]` 批量拉全量歌曲。
- **匹配策略**：优先"歌名精确 + 歌手一致 + 专辑一致"；命中不了降级为"歌名精确 + 歌手一致"，再"歌名部分包含"；仍未命中则记录到未匹配清单，不硬塞错误版本。
- **专辑优先**：同名同歌手有多版本时（如单曲、Remix、Live、OST 等），优先选专辑名与网易云一致的版本。
- **Live 版靠专辑名识别**：QQ 音乐歌名大多不带 "Live" 后缀，需看候选的**专辑名**（含"演唱会/Live/巡回/现场"等）来认 Live 版；搜索关键词带 "live" 往往无效。
- **歌手名不完全一致会导致误匹配**：纯"歌名 + 第一歌手"搜索可能命中翻唱者（陈奕迅《爱情转移》被搜成潘广益版）；歌手别名/缩写/繁简/译名不一致（如 KDrew=Kevin Drew、いとうかなこ=伊藤加奈子、Lube=Любэ）会让歌手比对失败退化成兜底。遇到歌手比对不符时，用「歌名 + 正确歌手 + 专辑名」重搜纠正。
- **繁体字歌名**（如"我的中國心"）可能搜不到，需简繁转换或手动指定目标歌曲再兜底。
- **源歌单里同一首歌出现多次**（不同专辑）会被 QQ 合并为 1 首，最终数量可能比源少。
- **登录凭证只存本地 `credential.json`**：不回显、不写源码、不上传。

## 输出模板

对比表确认后汇报时用这个结构：

```markdown
- 新歌单：<歌单名>（链接）
- 导入 <N> 首 / 匹配 <M> 首 / 未匹配 <K> 首
- 未匹配清单：序号、歌名、歌手
- 顺序核对：一致 / 不一致位置
- 手动换过版本的歌：序号、原匹配 → 换后版本
```

## 停止条件

- Python 或 qqmusic-api-python 无法安装 → 停止并引导。
- 用户无法扫码登录 → 停止。
- 网易云接口不可达且用户无法提供歌单 → 停止。
- 匹配结果大量错误且无法修正 → 停止，先和用户确认。
- 用户未确认对比表 → 不得导入。

## 降级

- 网易云接口失效：让用户提供歌单链接或导出的歌曲清单（JSON/CSV），继续后续流程。
- 单曲匹配失败：记录到未匹配清单，不硬塞。
- 网络抖动：脚本内有限重试，持续失败停止。

## 安全

- 只新建歌单，不删除、不修改用户已有歌单。
- 只迁移歌单条目，不下载音源。
- 凭据与撤销说明见 @references/setup-guide.md。
