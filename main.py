#!/usr/bin/env python3
"""Submission entry for make.fun bounty news-image-20261128 — CYBERPUNK v3.
Stdlib only. No network, no time, no randomness.
Writes the bundled, pre-rendered front page to the output path.

The image was built offline by render_cyber.py (PIL, local build tool)
from stories_cyber.json — the 36 dated 28 Nov 2026 stories copied verbatim
from ../stories.json, plus the same card picks / WHY lines / region counts /
stat cells as the winner variant. This file deliberately does NOT
re-render: it copies the bundled bytes, so runs are byte-identical.

Output: /output/entry.png  (or $MAKEFUN_OUTPUT_DIR/entry.png, or out/entry.png)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "assets", "entry.png")


def out_dir():
    env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env:
        return env
    if os.path.isdir("/output"):
        return "/output"
    return os.path.join(HERE, "out")


def main():
    dest_dir = out_dir()
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, "entry.png")
    with open(SRC, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "bundled asset is not a PNG"
    assert len(data) <= 1024 * 1024, f"entry.png too large: {len(data)} bytes"
    with open(dest, "wb") as f:
        f.write(data)
    print(dest, len(data), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
