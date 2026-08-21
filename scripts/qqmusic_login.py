#!/usr/bin/env python3
"""QQ 音乐扫码登录，产出二维码 PNG 与本地凭证 credential.json。"""

import argparse
import asyncio
import json
import mimetypes
from pathlib import Path

from qqmusic_api import Client, LoginError
from qqmusic_api.models.login import QRLoginType
from qqmusic_api.modules.login_utils import QRCodeLoginSession


async def run(output_dir: Path, timeout: float) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    async with Client() as client:
        session = QRCodeLoginSession(
            client.login,
            QRLoginType.QQ,
            interval=1.5,
            timeout_seconds=timeout,
        )
        qr = await session.get_qrcode()
        ext = mimetypes.guess_extension(qr.mimetype) if qr.mimetype else ".png"
        if not ext:
            ext = ".png"
        qr_file = output_dir / f"login_qr{ext}"
        qr_file.write_bytes(qr.data)
        print(f"QR_READY:{qr_file}", flush=True)

        try:
            credential = await session.wait_qrcode_login()
        except LoginError as exc:
            print(f"LOGIN_FAIL:{exc}", flush=True)
            raise SystemExit(1)

        cred_file = output_dir / "credential.json"
        cred_file.write_text(
            json.dumps(credential.model_dump(), ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"LOGIN_OK:{credential.musicid}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="QQ 音乐扫码登录")
    ap.add_argument("--output-dir", required=True, help="二维码与 credential.json 的输出目录")
    ap.add_argument("--timeout", type=float, default=300.0, help="二维码超时秒数")
    args = ap.parse_args()
    asyncio.run(run(Path(args.output_dir), args.timeout))


if __name__ == "__main__":
    main()
