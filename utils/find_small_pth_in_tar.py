#!/usr/bin/env python3
"""
Scan .tar shards and list all .pth.gz members whose size is smaller than a
threshold (default 10 KB). Results are written to a txt file with lines:

<tar_path>\t<member_path_inside_tar>\t<size_kb>

Supports reading paths from a manifest (one per line, supports {0..N}).
"""

import argparse
import os
import re
import tarfile
from typing import List


def expand_braces(pattern: str) -> List[str]:
    """Recursively expand numeric brace ranges like {0..19}.

    Note: Do NOT zero-pad by default because shards are usually named
    0.tar, 1.tar, ... not 000.tar. If a user wants zero-padding, they
    should explicitly write it in filenames rather than brace pattern.
    """
    m = re.search(r"\{(\d+)\.\.(\d+)\}", pattern)
    if not m:
        return [pattern]
    start, end = int(m.group(1)), int(m.group(2))
    head, tail = pattern[: m.start()], pattern[m.end() :]
    out: List[str] = []
    for v in range(start, end + 1):
        seg = str(v)
        for rest in expand_braces(tail):
            out.append(head + seg + rest)
    return out


def expand_line(line: str) -> List[str]:
    line = line.strip()
    if not line or line.startswith("#"):
        return []
    if "{" in line and ".." in line and "}" in line:
        return expand_braces(line)
    return [line]


def load_tars(list_file: str | None, args_paths: List[str]) -> List[str]:
    paths: List[str] = []
    if list_file:
        with open(list_file, "r", encoding="utf-8") as f:
            for raw in f:
                paths.extend(expand_line(raw))
    for p in args_paths:
        paths.extend(expand_line(p))
    # Deduplicate and ensure existence
    uniq: List[str] = []
    seen = set()
    for p in paths:
        if p in seen:
            continue
        seen.add(p)
        if os.path.isfile(p):
            uniq.append(p)
        else:
            print(f"[warn] not found: {p}")
    return uniq


def find_small_pths_in_tar(tar_path: str, threshold_bytes: int) -> List[tuple[str, int]]:
    """Return list of (member_path, size_bytes) for small .pth.gz members."""
    results: List[tuple[str, int]] = []
    with tarfile.open(tar_path, "r") as tf:
        for m in tf.getmembers():
            if not m.name.endswith(".pth.gz"):
                continue
            if m.size < threshold_bytes:
                results.append((m.name, int(m.size)))
    return results


def main() -> None:
    ap = argparse.ArgumentParser(description="List small .pth.gz entries inside tar shards")
    ap.add_argument("paths", nargs="*", help="tar paths or brace patterns (e.g., /x/{0..19}.tar)")
    ap.add_argument("--list", help="manifest file with one path/pattern per line")
    ap.add_argument("--out", default="small_pths.txt", help="output txt file path")
    ap.add_argument("--threshold-kb", type=int, default=10, help="size threshold in KB (default: 10)")
    args = ap.parse_args()

    tars = load_tars(args.list, args.paths)
    if not tars:
        print("no tar files to scan")
        return

    threshold_bytes = args.threshold_kb * 1024
    total_hits = 0

    with open(args.out, "w", encoding="utf-8") as wf:
        for tp in sorted(tars):
            small = find_small_pths_in_tar(tp, threshold_bytes)
            for member, size_bytes in small:
                size_kb = (size_bytes + 1023) // 1024  # ceil to KB
                wf.write(f"{tp}\t{member}\t{size_kb}\n")
                total_hits += 1

    print(f"done. wrote {total_hits} entries to: {args.out}")


if __name__ == "__main__":
    main()


