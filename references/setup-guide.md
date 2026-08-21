# 配置指南

本技能需要 Python 3.10 及以上和 qqmusic-api-python 库，并在运行时扫码登录 QQ 音乐。

## python-runtime

- 用途：运行 fetch_netease.py、qqmusic_login.py、match.py、gen_compare.py、import_playlist.py 等脚本。
- 支持版本：Python 3.10 及以上（Windows / macOS / Linux）。
- 官方主页：https://www.python.org/
- 官方文档：https://docs.python.org/3/
- 下载地址：https://www.python.org/downloads/
- 登录：不需要。
- 安装步骤：
  1. 从 https://www.python.org/downloads/ 下载并安装 3.10 及以上版本。
  2. 安装时勾选把 Python 加入 PATH。
  3. 验证：运行 `python --version`，输出 3.10 及以上。
- 凭据：无。

## qqmusic-api-python

- 用途：QQ 音乐扫码登录、搜索歌曲、创建歌单、添加歌曲。
- 支持版本：0.7.x（新版 Client API）。
- 官方主页：https://pypi.org/project/qqmusic-api-python/
- 官方文档（源码仓库）：https://github.com/luren-dc/QQMusicApi
- 下载地址：https://pypi.org/project/qqmusic-api-python/#files
- 登录：库本身无需登录；QQ 音乐账号通过下方扫码登录。
- 安装步骤：
  1. 在隔离 venv 中安装：`python -m pip install qqmusic-api-python`。
  2. 默认安装到 WorkBuddy 托管 Python 的 default 环境（`~/.workbuddy/binaries/python/envs/default`），环境检查按此路径探测。
  3. 验证：运行 `python -c "import qqmusic_api"` 不报错。
- 说明：环境检查对库的探测是启发式（按默认路径）；实际以 match.py / import_playlist.py 中的 import 为准，缺失时脚本会提示安装命令。

## QQ 音乐扫码登录（账号）

- 官方主页 / 登录网址：https://y.qq.com/
- 登录方式：扫码登录。运行 qqmusic_login.py 生成二维码，用手机 QQ 或 QQ 音乐 App 扫码确认。
- 凭据存储：登录成功后在本地产出 credential.json（含 musickey），仅本地保存，不回显、不写源码、不上传。
- 验证：import_playlist.py 用该凭据调用创建歌单，成功即表示有效。
- 过期处理：凭据过期或失效时重新运行 qqmusic_login.py 扫码。
- 撤销 / 退出登录：在 QQ 音乐 App 或网页端「设置 → 账号与安全」退出登录，或在设备管理里移除授权设备。
