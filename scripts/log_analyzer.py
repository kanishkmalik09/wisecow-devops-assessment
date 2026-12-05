"""Summarize Apache/Nginx common or combined access logs."""
import argparse
import re
from collections import Counter
from pathlib import Path

LINE = re.compile(
    r'^(\S+) \S+ \S+ \[[^\]]+\] "[A-Z]+ (\S+) HTTP/[\d.]+" ([1-5]\d{2})(?:\s|$)'
)


def summarize(lines):
    statuses, paths, clients = Counter(), Counter(), Counter()
    skipped = 0
    for line in lines:
        match = LINE.match(line)
        if not match:
            skipped += 1
            continue
        ip, target, status = match.groups()
        statuses[int(status)] += 1
        paths[target.partition("?")[0]] += 1
        clients[ip] += 1
    return statuses, paths, clients, skipped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logfile", type=Path)
    parser.add_argument("--top", type=int, default=5)
    args = parser.parse_args()
    if args.top < 1:
        parser.error("--top must be positive")
    try:
        with args.logfile.open(encoding="utf-8", errors="replace") as file:
            statuses, paths, clients, skipped = summarize(file)
    except OSError as error:
        parser.exit(2, f"Cannot read log: {error}\n")
    print(f"Parsed requests: {sum(statuses.values())}\n404 errors: {statuses[404]}\nSkipped lines: {skipped}")
    for title, counts in (("Top paths", paths), ("Top client IPs", clients)):
        print(f"{title}:")
        for key, count in sorted(counts.items(), key=lambda entry: (-entry[1], entry[0]))[:args.top]:
            print(f"  {count:>6}  {key}")


if __name__ == "__main__":
    main()
