"""Render the figures and the outlined labels to transparent 300 dpi PNGs, for the Canva PDF.

Canva's PDF import keeps simple vector shapes, but flattens detailed vector art (figures, outlined text) into
low-resolution images on its own. Images we render at print resolution stay sharp.

    python render.py layout.json work/        (run by build.sh; writes work/png/ and work/png/index.json)
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from outline import label_svgs  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
DPI = 300
SCALE = DPI / 96  # device pixels per CSS pixel


def shoot(job):
    svg, png, w, h = job
    page = png.with_suffix(".html")
    page.write_text(f'<!DOCTYPE html><html><body style="margin:0;background:transparent">'
                    f'<img src="{svg.resolve().as_uri()}" style="display:block;width:{w}px;height:{h}px"></body></html>')
    subprocess.run([CHROME, "--headless", "--hide-scrollbars", f"--force-device-scale-factor={SCALE}",
                    "--default-background-color=00000000", f"--window-size={int(w) + 2},{int(h) + 2}",
                    "--virtual-time-budget=5000", f"--screenshot={png}", page.resolve().as_uri()],
                   check=True, capture_output=True)
    page.unlink()


def main(layout_path, work):
    layout, work = json.loads(Path(layout_path).read_text()), Path(work)
    out = work / "png"
    out.mkdir(exist_ok=True)
    jobs, index = [], {"figures": {}, "labels": []}
    for im in layout["images"]:
        if im["src"].endswith(".svg"):
            name = Path(im["src"]).stem
            jobs.append((work / im["src"], out / f"{name}.png", im["w"], im["h"]))
            index["figures"][im["src"]] = str(out / f"{name}.png")
    for i, (x, y, w, h, svg) in enumerate(label_svgs(layout["blocks"])):
        src = out / f"label-{i}.svg"
        src.write_text(svg)
        jobs.append((src, out / f"label-{i}.png", w, h))
        index["labels"].append({"x": x, "y": y, "png": str(out / f"label-{i}.png")})
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(shoot, jobs))
    (out / "index.json").write_text(json.dumps(index))
    print(f"rendered {len(jobs)} images at {DPI} dpi")


if __name__ == "__main__":
    main(*sys.argv[1:])
