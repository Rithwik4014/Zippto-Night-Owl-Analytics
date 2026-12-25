"""Copy the original extracted dataset into data/raw/ and verify SHA-256 checksums."""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any

from src.cleaning.config import (
    DATASET_FILES,
    MANIFEST_PATH,
    RAW_DIR,
    SOURCE_DATASET_DIR,
)


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest of a file without modifying it."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def copy_and_verify_raw(
    source_dir: Path = SOURCE_DATASET_DIR,
    raw_dir: Path = RAW_DIR,
    manifest_path: Path = MANIFEST_PATH,
) -> Dict[str, Any]:
    """Copy every dataset file to data/raw/ and verify byte size and SHA-256."""
    if not source_dir.exists():
        raise FileNotFoundError(f"Source dataset directory not found: {source_dir}")

    raw_dir.mkdir(parents=True, exist_ok=True)
    records = []

    for filename in DATASET_FILES:
        src = source_dir / filename
        dst = raw_dir / filename
        if not src.exists():
            raise FileNotFoundError(f"Expected dataset file missing: {src}")

        src_size = src.stat().st_size
        src_hash = sha256_file(src)

        if dst.exists():
            dst_size = dst.stat().st_size
            dst_hash = sha256_file(dst)
            if dst_size != src_size or dst_hash != src_hash:
                raise RuntimeError(
                    f"Existing copy in data/raw/ differs from source for {filename}. "
                    "Refusing to overwrite silently."
                )
            action = "already_verified"
        else:
            shutil.copy2(src, dst)
            dst_size = dst.stat().st_size
            dst_hash = sha256_file(dst)
            if dst_size != src_size or dst_hash != src_hash:
                raise RuntimeError(f"Checksum mismatch after copying {filename}!")
            action = "copied_and_verified"

        records.append(
            {
                "filename": filename,
                "source_path": str(src),
                "raw_path": str(dst),
                "size_bytes": src_size,
                "sha256": src_hash,
                "verified": True,
                "action": action,
            }
        )

    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_dir": str(source_dir),
        "raw_dir": str(raw_dir),
        "file_count": len(records),
        "all_verified": all(r["verified"] for r in records),
        "files": records,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def verify_raw_manifest(manifest_path: Path = MANIFEST_PATH) -> bool:
    """Re-verify every file in data/raw/ against its recorded SHA-256 hash."""
    if not manifest_path.exists():
        raise FileNotFoundError(f"Raw manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for entry in manifest["files"]:
        raw_path = Path(entry["raw_path"])
        src_path = Path(entry["source_path"])
        if not raw_path.exists() or not src_path.exists():
            raise FileNotFoundError(f"Missing file during verification: {entry['filename']}")
        if raw_path.stat().st_size != entry["size_bytes"]:
            raise RuntimeError(f"Raw copy size mismatch for {entry['filename']}")
        if sha256_file(raw_path) != entry["sha256"]:
            raise RuntimeError(f"Raw copy SHA-256 mismatch for {entry['filename']}")
        if sha256_file(src_path) != entry["sha256"]:
            raise RuntimeError(f"Original source SHA-256 changed for {entry['filename']}!")
    return True


if __name__ == "__main__":
    result = copy_and_verify_raw()
    print(f"Verified {result['file_count']} files in {result['raw_dir']}:")
    for f in result["files"]:
        print(f"  - {f['filename']:28s} | {f['size_bytes']:10,d} B | {f['action']:20s} | {f['sha256'][:12]}...")
