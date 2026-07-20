#!/usr/bin/env python3
"""Reconcile freshly-fetched sheet rows into usecases.json (the deck's data file).

Part of the `update-usecases` skill pipeline:

    Sheet  --(google-workspace MCP, done by Claude)-->  .incoming_usecases.json
    .incoming_usecases.json  --(this script)-->  usecases.json   (merged)
    usecases.json  --(generate_deck.py)-->  deck.html

Merge contract
--------------
* Identity key per use case = `timestamp` + `submittedBy` (a submission never
  changes these). This is how we tell "same use case" across runs.
* Change detection = a `sourceHash` over the RAW sheet cells for that row.
  - New key                       -> ADDED    (append incoming record)
  - Same key, hash changed        -> UPDATED   (replace content from sheet)
  - Same key, hash unchanged      -> UNCHANGED (keep existing record as-is, so
                                                any manual polish survives)
  - Existing record w/o a hash    -> MIGRATED  (first run: keep its content,
                                                just attach the hash so future
                                                edits are detectable)
  - Existing key not in incoming  -> ORPHAN    (kept, never auto-deleted; only
                                                reported so a human can decide)

Incoming record shape (written by Claude from the sheet). Same schema as
usecases.json PLUS a `raw` list of the original, untouched cell values:

    {
      "title": ..., "description": ..., "stage": ..., "tools": [...],
      "inputs": ..., "integration": ..., "timeSaved": ..., "steps": ...,
      "link": ..., "submittedBy": ..., "timestamp": ...,
      "raw": ["<cell A>", "<cell B>", ...]   # order as read from the sheet
    }

`raw` is used only to compute the hash and is stripped before saving.

Usage:
    python3 merge_usecases.py [--incoming .incoming_usecases.json] [--data usecases.json]
"""
import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent
DEFAULT_DATA = HERE / "usecases.json"
DEFAULT_INCOMING = HERE / ".incoming_usecases.json"

# Fields that make up a stored use case (everything except bookkeeping/raw).
CONTENT_FIELDS = [
    "title", "description", "stage", "tools", "inputs",
    "integration", "timeSaved", "steps", "link", "submittedBy", "timestamp",
]


def key_of(rec):
    return f"{(rec.get('timestamp') or '').strip()}||{(rec.get('submittedBy') or '').strip()}"


def source_hash(rec):
    """Stable hash of the raw sheet cells. Falls back to content if raw absent."""
    raw = rec.get("raw")
    if raw is None:
        raw = [rec.get(f) for f in CONTENT_FIELDS]
    blob = json.dumps(raw, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def clean(rec, hash_value):
    """Keep content fields + sourceHash; drop transient `raw`."""
    out = {f: rec.get(f, "" if f != "tools" else []) for f in CONTENT_FIELDS}
    out["sourceHash"] = hash_value
    return out


def load(path, default):
    if not Path(path).exists():
        return default
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--incoming", default=str(DEFAULT_INCOMING))
    ap.add_argument("--data", default=str(DEFAULT_DATA))
    ap.add_argument("--dry-run", action="store_true", help="report only, don't write")
    args = ap.parse_args()

    incoming = load(args.incoming, None)
    if incoming is None:
        raise SystemExit(f"No incoming file at {args.incoming} — fetch the sheet first.")
    if not isinstance(incoming, list):
        raise SystemExit("Incoming JSON must be a list of use-case records.")

    existing = load(args.data, [])
    existing_by_key = {key_of(r): r for r in existing}

    added, updated, unchanged, migrated = [], [], [], []
    merged = list(existing)  # preserve existing order; new ones appended
    merged_by_key = {key_of(r): i for i, r in enumerate(merged)}

    for inc in incoming:
        k = key_of(inc)
        h = source_hash(inc)
        if k not in existing_by_key:
            merged.append(clean(inc, h))
            merged_by_key[k] = len(merged) - 1
            added.append(inc.get("title", k))
            continue

        cur = existing_by_key[k]
        cur_hash = cur.get("sourceHash")
        idx = merged_by_key[k]
        if cur_hash is None:
            # First run against a record predating hashing: keep content, adopt hash.
            cur2 = dict(cur)
            cur2["sourceHash"] = h
            merged[idx] = cur2
            migrated.append(cur.get("title", k))
        elif cur_hash != h:
            merged[idx] = clean(inc, h)
            updated.append(inc.get("title", k))
        else:
            unchanged.append(cur.get("title", k))

    incoming_keys = {key_of(r) for r in incoming}
    orphans = [r.get("title", key_of(r)) for r in existing if key_of(r) not in incoming_keys]

    print("=== merge summary ===")
    print(f"  added     : {len(added)}")
    for t in added:     print(f"    + {t}")
    print(f"  updated   : {len(updated)}")
    for t in updated:   print(f"    ~ {t}")
    print(f"  migrated  : {len(migrated)}  (hash attached, content kept)")
    print(f"  unchanged : {len(unchanged)}")
    print(f"  orphan    : {len(orphans)}  (in deck, not in sheet — kept, review manually)")
    for t in orphans:   print(f"    ? {t}")
    print(f"  total now : {len(merged)}")

    if args.dry_run:
        print("\n(dry run — nothing written)")
        return

    changed = bool(added or updated or migrated)
    if changed and Path(args.data).exists():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = Path(args.data).with_suffix(f".{stamp}.bak.json")
        shutil.copy2(args.data, backup)
        print(f"\nBackup: {backup.name}")

    Path(args.data).write_text(
        json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote {args.data} ({len(merged)} use cases)")
    if not changed:
        print("No content changes — data file rewritten in canonical form only.")


if __name__ == "__main__":
    main()
