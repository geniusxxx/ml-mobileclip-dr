#!/usr/bin/env python3
import argparse, os, re, tarfile

ENCODINGS = ["utf-8", "utf-8-sig", "gb18030", "gbk", "big5", "latin1"]

def decode_bytes(b: bytes) -> str:
    for enc in ENCODINGS:
        try:
            return b.decode(enc)
        except Exception:
            continue
    # 最后兜底：忽略非法字节
    return b.decode("utf-8", errors="ignore")

def expand_braces(pattern: str):
    m = re.search(r"\{(\d+)\.\.(\d+)\}", pattern)
    if not m:
        return [pattern]
    start, end = int(m.group(1)), int(m.group(2))
    width = max(len(m.group(1)), len(m.group(2)))
    head, tail = pattern[:m.start()], pattern[m.end():]
    out = []
    for v in range(start, end + 1):
        seg = f"{v:0{width}d}" if width > 1 else str(v)
        for rest in expand_braces(tail):
            out.append(head + seg + rest)
    return out

def expand_line(line: str):
    line = line.strip()
    if not line or line.startswith("#"):
        return []
    if "{" in line and ".." in line and "}" in line:
        return expand_braces(line)
    return [line]

def load_tars(list_file: str | None, args_paths: list[str]) -> list[str]:
    paths = []
    if list_file:
        with open(list_file, "r", encoding="utf-8") as f:
            for raw in f:
                paths.extend(expand_line(raw))
    for p in args_paths:
        paths.extend(expand_line(p))
    # 去重并存在性检查
    uniq, seen = [], set()
    for p in paths:
        if p in seen:
            continue
        seen.add(p)
        if os.path.isfile(p):
            uniq.append(p)
        else:
            print(f"[warn] not found: {p}")
    return uniq

def count_txt_lines_in_tar(tar_path: str, detail: bool=False) -> tuple[int, int]:
    total_lines, txt_files = 0, 0
    with tarfile.open(tar_path, "r") as tf:
        for m in tf.getmembers():
            if not m.name.lower().endswith(".txt"):
                continue
            fh = tf.extractfile(m)
            if fh is None:
                continue
            content = fh.read()
            text = decode_bytes(content)
            lines = text.splitlines()
            total_lines += len(lines)
            txt_files += 1
            if detail:
                print(f"  - {m.name}: {len(lines)}")
    return total_lines, txt_files

def main():
    ap = argparse.ArgumentParser(description="Count total .txt lines per tar")
    ap.add_argument("--list", help="清单文件（可含 {0..N}）")
    ap.add_argument("--detail", action="store_true", help="显示每个txt文件的行数")
    ap.add_argument("paths", nargs="*", help="额外tar或模式（可含 {0..N}）")
    args = ap.parse_args()

    tars = load_tars(args.list, args.paths)
    if not tars:
        print("no tar files")
        return

    grand_lines, grand_txt = 0, 0
    for tp in sorted(tars):
        total, cnt = count_txt_lines_in_tar(tp, detail=args.detail)
        grand_lines += total
        grand_txt += cnt
        print(f"{tp}\ttxt_files={cnt}\ttotal_lines={total}")
    print(f"ALL\ttxt_files={grand_txt}\ttotal_lines={grand_lines}")

if __name__ == "__main__":
    main()