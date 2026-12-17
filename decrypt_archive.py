"""Authenticate and unpack the course blog during a Render build."""

from __future__ import annotations

import io
import os
import shutil
import stat
import zipfile
from pathlib import Path, PurePosixPath

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


MAGIC = b"BLOGENC1"
ARCHIVE_NAME = "encrypted-blog.bin"
ENV_NAME = "BLOG_ARCHIVE_KEY_HEX"


def unpack(root: Path) -> None:
    key_hex = os.environ.get(ENV_NAME, "").strip()
    if len(key_hex) != 64:
        raise RuntimeError(f"{ENV_NAME} must be a 64-character hex value")
    try:
        key = bytes.fromhex(key_hex)
    except ValueError as error:
        raise RuntimeError(f"{ENV_NAME} is not valid hex") from error

    payload = (root / ARCHIVE_NAME).read_bytes()
    if not payload.startswith(MAGIC) or len(payload) < len(MAGIC) + 12 + 16:
        raise RuntimeError("Encrypted blog archive has an invalid header")
    nonce = payload[len(MAGIC) : len(MAGIC) + 12]
    ciphertext = payload[len(MAGIC) + 12 :]
    try:
        plaintext = AESGCM(key).decrypt(nonce, ciphertext, MAGIC)
    except Exception as error:
        raise RuntimeError("Blog archive authentication failed") from error

    root = root.resolve()
    with zipfile.ZipFile(io.BytesIO(plaintext)) as archive:
        for member in archive.infolist():
            name = member.filename
            parts = PurePosixPath(name).parts
            if (
                not parts
                or parts[0] != "blog-deployment"
                or ".." in parts
                or "\\" in name
                or name.startswith("/")
                or ((member.external_attr >> 16) & 0o170000) == stat.S_IFLNK
            ):
                raise RuntimeError("Blog archive contains an unsafe path")
            target = (root / Path(*parts)).resolve()
            if not target.is_relative_to(root):
                raise RuntimeError("Blog archive contains an unsafe path")
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as source, target.open("wb") as destination:
                    shutil.copyfileobj(source, destination)

    for required in ("main.py", "requirements.txt", "templates/db-check.html"):
        if not (root / "blog-deployment" / required).is_file():
            raise RuntimeError(f"Blog archive is missing {required}")
    print("Course blog archive authenticated and unpacked.")


if __name__ == "__main__":
    unpack(Path(__file__).resolve().parent)
