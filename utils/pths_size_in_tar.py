#!/usr/bin/env python3
import argparse, os, re, tarfile
from itertools import product

def human_mb(nbytes: int) -> str:
    return f"{nbytes/1024/1024:.2f} MiB"

def expand_braces_one(pattern: str):
    # 递归展开 {a..b}（支持多段）
    m = re.search(r"\{(\d+)\.\.(\d+)\}", pattern)
    if not m:
        return [pattern]
    start, end = int(m.group(1)), int(m.group(2))
    width = max(len(m.group(1)), len(m.group(2)))
    head, tail = pattern[:m.start()], pattern[m.end():]
    expanded = []
    for v in range(start, end + 1):
        seg = f"{v:0{width}d}" if width > 1 else str(v)
        for rest in expand_braces_one(tail):
            expanded.append(head + seg + rest)
    return expanded

def expand_line(line: str):
    line = line.strip()
    if not line or line.startswith("#"):
        return []
    if "{" in line and ".." in line and "}" in line:
        return expand_braces_one(line)
    return [line]

def load_tars(list_file: str | None, args_paths: list[str]) -> list[str]:
    paths = []
    if list_file:
        with open(list_file, "r", encoding="utf-8") as f:
            for raw in f:
                paths.extend(expand_line(raw))
    for p in args_paths:
        paths.extend(expand_line(p))
    # 去重并仅保留存在的文件
    uniq = []
    seen = set()
    for p in paths:
        if p not in seen:
            seen.add(p)
            if os.path.isfile(p):
                uniq.append(p)
            else:
                print(f"[warn] not found: {p}")
    return uniq

def sum_pth_in_tar(tar_path: str) -> tuple[int, int]:
    total, cnt = 0, 0
    with tarfile.open(tar_path, "r") as tf:
        for m in tf.getmembers():
            if m.name.endswith(".pth.gz"):
                total += m.size
                cnt += 1
    return total, cnt

def main():
    ap = argparse.ArgumentParser(description="Sum .pth.gz size per tar")
    ap.add_argument("--list", help="清单文件（可含 {0..N} 模式）")
    ap.add_argument("paths", nargs="*", help="额外的tar或模式（可含 {0..N}）")
    args = ap.parse_args()

    tars = load_tars(args.list, args.paths)
    if not tars:
        print("no tar files")
        return

    grand = 0
    for tp in sorted(tars):
        total, cnt = sum_pth_in_tar(tp)
        grand += total
        print(f"{tp}\tpth_files={cnt}\ttotal={human_mb(total)}")
    print(f"ALL\t{human_mb(grand)}")

if __name__ == "__main__":
    main()