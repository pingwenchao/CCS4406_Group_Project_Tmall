"""Download fresh Tmall Double 11 IJCAI-15 dataset from Kaggle and verify integrity."""

from __future__ import annotations

import hashlib
import json
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.utils.config_loader import load_config


def sha256_file(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            h.update(chunk)
    return h.hexdigest()


def count_csv_rows(path: Path) -> int:
    """Fast newline count excluding CSV header."""
    lines = 0
    with path.open("rb") as f:
        while buf := f.read(8 * 1024 * 1024):
            lines += buf.count(b"\n")
    return max(0, lines - 1)


def download_zip(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"[download] Requesting {url}")
    with requests.get(url, stream=True, allow_redirects=True, timeout=60) as r:
        r.raise_for_status()
        total = int(r.headers.get("Content-Length", 0))
        downloaded = 0
        last_pct = -5
        t0 = time.time()
        with dest.open("wb") as f:
            for chunk in r.iter_content(chunk_size=4 * 1024 * 1024):
                if not chunk:
                    continue
                f.write(chunk)
                downloaded += len(chunk)
                if total > 0:
                    pct = int(downloaded * 100 / total)
                    if pct >= last_pct + 10 or downloaded == total:
                        elapsed = max(time.time() - t0, 1e-6)
                        speed = downloaded / (1024 * 1024) / elapsed
                        print(f"[download] {pct:3d}% ({downloaded/1e6:.1f}/{total/1e6:.1f} MB) @ {speed:.1f} MB/s", flush=True)
                        last_pct = pct
    print(f"[download] Saved archive to {dest} ({dest.stat().st_size:,} bytes)")


def extract_format1(zip_path: Path, target_dir: Path, expected_files: list[str]) -> list[dict]:
    target_dir.mkdir(parents=True, exist_ok=True)
    extracted_info = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        members = zf.namelist()
        for expected in expected_files:
            matches = [m for m in members if m.endswith("/" + expected) or m == expected]
            if not matches:
                raise FileNotFoundError(f"Expected file '{expected}' not found inside {zip_path}")
            member = matches[0]
            out_path = target_dir / expected
            print(f"[extract] {member} -> {out_path}", flush=True)
            with zf.open(member, "r") as src, out_path.open("wb") as dst:
                while buf := src.read(8 * 1024 * 1024):
                    dst.write(buf)
            size_bytes = out_path.stat().st_size
            row_count = count_csv_rows(out_path)
            print(f"[extract] Done {expected}: {size_bytes:,} bytes, {row_count:,} data rows", flush=True)
            extracted_info.append(
                {
                    "file": expected,
                    "archive_member": member,
                    "size_bytes": size_bytes,
                    "size_mb": round(size_bytes / (1024 * 1024), 2),
                    "row_count_excl_header": row_count,
                }
            )
    return extracted_info


def main() -> None:
    cfg = load_config()
    raw_zip: Path = cfg["abs_paths"]["raw_zip"]
    format1_dir: Path = cfg["abs_paths"]["format1_dir"]
    metrics_dir: Path = cfg["abs_paths"]["metrics_dir"]
    metrics_dir.mkdir(parents=True, exist_ok=True)

    url = cfg["dataset"]["download_url"]
    expected_files = cfg["dataset"]["expected_files"]

    t0 = time.time()
    force = "--force" in sys.argv
    if raw_zip.exists() and not force:
        print(f"[download] Archive already exists at {raw_zip} ({raw_zip.stat().st_size:,} bytes). Pass --force to re-download.")
    else:
        download_zip(url, raw_zip)

    print("[verify] Computing SHA-256 checksum of downloaded archive...", flush=True)
    digest = sha256_file(raw_zip)
    print(f"[verify] SHA-256 = {digest}", flush=True)

    extracted = extract_format1(raw_zip, format1_dir, expected_files)

    manifest = {
        "source": cfg["dataset"]["source"],
        "kaggle_slug": cfg["dataset"]["kaggle_slug"],
        "download_url": url,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "archive_path": str(raw_zip.relative_to(Path(cfg["project_root"]))),
        "archive_size_bytes": raw_zip.stat().st_size,
        "archive_sha256": digest,
        "extracted_files": extracted,
        "elapsed_seconds": round(time.time() - t0, 2),
    }
    manifest_path = metrics_dir / "download_manifest.json"
    with manifest_path.open("w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[done] Wrote manifest to {manifest_path} in {manifest['elapsed_seconds']}s")


if __name__ == "__main__":
    main()
