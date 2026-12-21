r"""Sync all 5 local MongoDB collections & indexes straight to MongoDB Atlas (M0 free tier).

Usage (PowerShell):
    $env:MONGODB_URI = "mongodb+srv://<user>:<pass>@<cluster>.mongodb.net/"
    .\.venv\Scripts\python.exe scripts\sync_local_to_atlas.py

Optional flags:
    --atlas-uri "mongodb+srv://..."   Override MONGODB_URI environment variable
    --local-uri "mongodb://..."       Override local source URI (default: mongodb://127.0.0.1:27017)
    --skip-user-profiles              Skip 212k user_profiles collection for ultra-fast dashboard-only sync
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pymongo import ASCENDING, DESCENDING, MongoClient

from src.utils.config_loader import load_config


def copy_collection(src_col, dst_col, batch_size: int = 5000) -> int:
    dst_col.drop()
    total = src_col.count_documents({})
    print(f"[sync] {src_col.name}: copying {total:,} documents...", flush=True)
    batch = []
    copied = 0
    for doc in src_col.find({}, {"_id": 0}).batch_size(batch_size):
        batch.append(doc)
        if len(batch) >= batch_size:
            dst_col.insert_many(batch, ordered=False)
            copied += len(batch)
            print(f"  {copied:,}/{total:,}", flush=True)
            batch.clear()
    if batch:
        dst_col.insert_many(batch, ordered=False)
        copied += len(batch)
    print(f"[sync] {src_col.name}: DONE ({copied:,} docs)", flush=True)
    return copied


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync local MongoDB collections to MongoDB Atlas")
    parser.add_argument("--atlas-uri", default=os.environ.get("MONGODB_URI", ""), help="MongoDB Atlas connection string")
    parser.add_argument("--local-uri", default="mongodb://127.0.0.1:27017", help="Local MongoDB URI")
    parser.add_argument("--db", default="ccs4406_tmall_analytics", help="Database name")
    parser.add_argument("--skip-user-profiles", action="store_true", help="Skip 212k user_profiles docs to save Atlas space/time")
    args = parser.parse_args()

    if not args.atlas_uri:
        print("ERROR: Please pass --atlas-uri or set $env:MONGODB_URI first.", file=sys.stderr)
        sys.exit(1)

    t0 = time.time()
    src_client = MongoClient(args.local_uri, serverSelectionTimeoutMS=5000)
    src_client.admin.command("ping")
    src_db = src_client[args.db]

    dst_client = MongoClient(args.atlas_uri, serverSelectionTimeoutMS=15000)
    dst_client.admin.command("ping")
    dst_db = dst_client[args.db]
    print(f"[connect] Local OK -> Atlas OK (database: {args.db})", flush=True)

    collections = ["pipeline_runs", "model_metrics", "merchant_kpis", "scored_pairs"]
    if not args.skip_user_profiles:
        collections.append("user_profiles")

    for cname in collections:
        copy_collection(src_db[cname], dst_db[cname], batch_size=5000)

    # Recreate exact production indexes on Atlas
    print("[indexes] Creating indexes on MongoDB Atlas...", flush=True)
    dst_db["scored_pairs"].create_index([("gbt_prob", DESCENDING)])
    dst_db["scored_pairs"].create_index([("merchant_id", ASCENDING), ("gbt_prob", DESCENDING)])
    dst_db["scored_pairs"].create_index([("user_id", ASCENDING), ("merchant_id", ASCENDING)], unique=True)
    dst_db["scored_pairs"].create_index([("segment_id", ASCENDING), ("gbt_prob", DESCENDING)])
    dst_db["merchant_kpis"].create_index([("merchant_id", ASCENDING)], unique=True)
    dst_db["model_metrics"].create_index([("metric_key", ASCENDING)], unique=True)
    if not args.skip_user_profiles:
        dst_db["user_profiles"].create_index([("user_id", ASCENDING)], unique=True)
        dst_db["user_profiles"].create_index([("segment_id", ASCENDING)])

    stats = dst_db.command("dbStats")
    data_mb = stats.get("dataSize", 0) / (1024 * 1024)
    storage_mb = stats.get("storageSize", 0) / (1024 * 1024)
    index_mb = stats.get("indexSize", 0) / (1024 * 1024)
    total_mb = storage_mb + index_mb

    print(f"\n=== Atlas Sync Complete in {time.time() - t0:.1f}s ===")
    print(f"  Logical data size : {data_mb:.2f} MiB")
    print(f"  Compressed storage: {storage_mb:.2f} MiB")
    print(f"  Index size        : {index_mb:.2f} MiB")
    print(f"  Total disk vs M0  : {total_mb:.2f} / 512.00 MiB ({total_mb*100/512:.1f}% used)")

    src_client.close()
    dst_client.close()


if __name__ == "__main__":
    main()
