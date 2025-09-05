#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Clean WebDataset JSON metadata inside .tar shards:
 - remove "__url__" key from <uid>.json
 - ensure "uid" key equals file basename (uid)

Usage examples:
 1) From a list file (one .tar per line):
    python tools/clean_wds_json_uid_url.py --list /path/to/shards.txt

 2) With simple brace/glob expansion:
    python tools/clean_wds_json_uid_url.py --inputs \
      /data/ds/part1/{0..19}.tar /data/ds/part2/*.tar

Notes:
 - The script rewrites each .tar to a temporary file and atomically replaces the original.
 - Only files named exactly "<uid>.json" are modified; files like "<uid>.syn.json" or
   "<uid>.paug.json" are left untouched.
"""

import argparse
import io
import json
import os
import re
import shutil
import sys
import tarfile
import tempfile
from glob import glob
from typing import Iterable, List


_RANGE_RE = re.compile(r"^(?P<prefix>.*)\{(?P<start>\d+)\.\.(?P<end>\d+)\}(?P<suffix>.*)$")


def expand_one_pattern(p: str) -> List[str]:
    # Numeric brace expansion like /path/{0..19}.tar
    m = _RANGE_RE.match(p)
    if m:
        start_str = m.group("start")
        end_str = m.group("end")
        start = int(start_str)
        end = int(end_str)
        prefix = m.group("prefix")
        suffix = m.group("suffix")
        step = 1 if end >= start else -1

        # Only zero-pad when there are explicit leading zeros (e.g., {00..19})
        def has_leading_zeros(s: str) -> bool:
            return len(s) > 1 and s.startswith("0")

        if has_leading_zeros(start_str) or has_leading_zeros(end_str):
            width = max(len(start_str), len(end_str))
            return [f"{prefix}{i:0{width}d}{suffix}" for i in range(start, end + step, step)]
        else:
            return [f"{prefix}{i}{suffix}" for i in range(start, end + step, step)]
    # Glob expansion as fallback (*.tar)
    if any(ch in p for ch in "*?[]"):
        return sorted(glob(p))
    return [p]


def load_inputs(args) -> List[str]:
    paths: List[str] = []
    if args.list:
        list_path = args.list
        if list_path.startswith("@"):
            list_path = list_path[1:]
        with open(list_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if (line[0] in "\"'" and line[-1] == line[0]) and len(line) >= 2:
                    line = line[1:-1]
                paths.extend(expand_one_pattern(line))
    if args.inputs:
        for p in args.inputs:
            paths.extend(expand_one_pattern(p))
    # De-dup, keep existing only
    uniq = []
    seen = set()
    for p in paths:
        if p in seen:
            continue
        seen.add(p)
        if os.path.isfile(p) and p.endswith(".tar"):
            uniq.append(p)
    return uniq


def is_plain_uid_json(member_name: str) -> bool:
    # Accept only names like "<uid>.json" (no extra dots after uid)
    base = os.path.basename(member_name)
    if not base.endswith(".json"):
        return False
    stem = base[:-5]
    # Reject names containing extra dots in stem (e.g., "abc.syn")
    return "." not in stem and len(stem) > 0


def process_tar(src_tar: str) -> bool:
    changed = False
    tmp_dir = os.path.dirname(src_tar) or "."
    fd, tmp_path = tempfile.mkstemp(prefix=os.path.basename(src_tar) + ".", suffix=".tmp", dir=tmp_dir)
    os.close(fd)
    try:
        with tarfile.open(src_tar, "r") as tin, tarfile.open(tmp_path, "w") as tout:
            for member in tin.getmembers():
                f = tin.extractfile(member) if member.isreg() else None
                data = f.read() if f is not None else None

                if member.isreg() and data is not None and is_plain_uid_json(member.name):
                    try:
                        obj = json.loads(data.decode("utf-8"))
                    except UnicodeDecodeError:
                        # Try latin1 as a last resort
                        obj = json.loads(data.decode("latin1"))
                    except Exception:
                        # If it's not valid JSON, keep as-is
                        obj = None

                    if isinstance(obj, dict):
                        base = os.path.basename(member.name)
                        uid = base[:-5]  # strip .json
                        # mutate
                        if "__url__" in obj:
                            obj.pop("__url__", None)
                            changed = True
                        if "uid" not in obj:
                            obj["uid"] = uid
                            changed = True
                        # re-encode
                        data = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

                # write member (possibly modified)
                info = tarfile.TarInfo(name=member.name)
                info.size = 0 if data is None else len(data)
                info.mode = member.mode
                info.uid = member.uid
                info.gid = member.gid
                info.uname = member.uname
                info.gname = member.gname
                info.mtime = member.mtime
                info.type = member.type
                info.linkname = member.linkname

                if data is None:
                    tout.addfile(info)
                else:
                    tout.addfile(info, io.BytesIO(data))

        # Atomic replace
        shutil.move(tmp_path, src_tar)
        return changed
    except Exception:
        # Clean up tmp on error
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        raise


def main():
    parser = argparse.ArgumentParser(description="Remove __url__ and ensure uid in <uid>.json inside WebDataset .tar shards.")
    parser.add_argument("--list", type=str, default=None, help="List file of .tar paths (supports @file and simple {start..end} range)")
    parser.add_argument("--inputs", nargs="*", help="Direct .tar paths or simple patterns (glob/* and {start..end})")
    args = parser.parse_args()

    shards = load_inputs(args)
    if not shards:
        print("No .tar shards found. Provide --list or --inputs.")
        sys.exit(1)

    total = len(shards)
    modified = 0
    for idx, tar_path in enumerate(shards, 1):
        try:
            changed = process_tar(tar_path)
            modified += int(changed)
            print(f"[{idx}/{total}] processed: {tar_path} (modified={changed})")
        except Exception as e:
            print(f"[{idx}/{total}] ERROR processing {tar_path}: {e}")

    print(f"Done. Shards: {total}, Modified: {modified}")


if __name__ == "__main__":
    main()


