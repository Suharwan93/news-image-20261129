#!/usr/bin/env python3
"""Hand the finished picture to the grader.

This is the file the grader runs, so it must work on a bare Python:
standard library only, no Pillow, no fonts, nothing to install. The
picture itself was painted in advance by draw.py and is checked into
this repository as entry.png, so all this file does is put those exact
bytes where the grader expects them: $MAKEFUN_OUTPUT_DIR/entry.png
(or /output/entry.png when the variable is unset).
"""

import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PICTURE = os.path.join(HERE, "entry.png")
LIMIT = 1024 * 1024


def main():
    if not os.path.isfile(PICTURE):
        print(f"entry.png not found next to {__file__} "
              f"(run draw.py first)", file=sys.stderr)
        return 1
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    target = os.path.join(out_dir, "entry.png")
    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(PICTURE, target)
    size = os.path.getsize(target)
    if size > LIMIT:
        print(f"entry.png is {size} bytes, over the 1 MiB limit",
              file=sys.stderr)
        return 1
    print(f"wrote {target} {size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
