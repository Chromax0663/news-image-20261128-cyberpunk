#!/usr/bin/env python3
# make.fun entry for bounty news-image-20261128.
#
# What this program does, in one sentence: it takes the finished front
# page that ships inside this repository and places a copy of it where
# the competition harness expects the entry image to be.
#
# The picture itself was produced earlier by render_cyber.py and is
# stored here as a data file; this script never draws anything, never
# reaches the network, never reads the clock and never rolls any dice.
# That is deliberate: the same bytes must come out on every run.
import os
import sys

# The PNG file signature: every valid PNG file begins with these 8 bytes.
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

# The competition caps the entry image at one mebibyte.
MAX_IMAGE_BYTES = 1024 * 1024


def pick_output_folder(script_folder):
    """Decide where entry.png should be written.

    Priority order:
      1. $MAKEFUN_OUTPUT_DIR, when it is set;
      2. /output, when that directory already exists on this machine;
      3. an out/ folder next to this script.
    """
    env_folder = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_folder:
        return env_folder
    if os.path.isdir("/output"):
        return "/output"
    return os.path.join(script_folder, "out")


def main():
    script_folder = os.path.dirname(os.path.abspath(__file__))
    bundled_path = os.path.join(script_folder, "assets", "entry.png")

    with open(bundled_path, "rb") as handle:
        picture = handle.read()

    if not picture.startswith(PNG_SIGNATURE):
        print("bundled asset is not a PNG file", file=sys.stderr)
        return 1
    if len(picture) > MAX_IMAGE_BYTES:
        print(
            "bundled image is too large: %d bytes" % len(picture),
            file=sys.stderr,
        )
        return 1

    target_folder = pick_output_folder(script_folder)
    os.makedirs(target_folder, exist_ok=True)
    target_path = os.path.join(target_folder, "entry.png")

    with open(target_path, "wb") as handle:
        handle.write(picture)

    print("%s %d bytes" % (target_path, len(picture)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
