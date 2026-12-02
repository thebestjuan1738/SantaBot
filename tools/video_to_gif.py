"""Convert a recorded trial video into a small, sped-up GIF (for slides or the video log).

  python tools/video_to_gif.py runs/<dir>/trial.mp4 out.gif [--speed 8] [--width 400]

Videos are recorded at 30 fps of sim time; the GIF plays `speed` times faster than real time.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from santabot.videos import video_to_gif  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--speed", type=float, default=8.0)
    ap.add_argument("--width", type=int, default=400)
    ap.add_argument("--fps", type=int, default=20)
    a = ap.parse_args(argv)
    out = video_to_gif(Path(a.src), Path(a.dst), a.speed, a.width, a.fps)
    print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
