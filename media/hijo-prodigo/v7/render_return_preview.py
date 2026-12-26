"""Render the new return shot once, using free CairoSVG and FFmpeg.
Run: python render_return_preview.py output.mp4
Requires cairosvg and ffmpeg/ffprobe. No network or paid service.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as E
import cairosvg
from return_actor import frame
from return_motion_validation import validate

FPS = 24
COUNT = 144

def render(output):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError("Refusing duplicate render: " + str(output))
    validate()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        root = Path(directory)
        hashes = set()
        raster_hashes = set()
        for i in range(COUNT):
            svg = E.tostring(frame(i / FPS), encoding="utf-8")
            hashes.add(hashlib.sha256(svg).hexdigest())
            cairosvg.svg2png(bytestring=svg, write_to=str(root / f"{i:04d}.png"),
                             output_width=720, output_height=1280)
            raster_hashes.add(hashlib.sha256((root / f"{i:04d}.png").read_bytes()).hexdigest())
        if len(raster_hashes) != COUNT:
            raise RuntimeError("Repeated raster frames")
        if len(hashes) != COUNT:
            raise RuntimeError("Repeated SVG frames")
        candidate = root / "preview.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-framerate", str(FPS),
                        "-i", str(root / "%04d.png"), "-c:v", "libx264",
                        "-crf", "19", "-pix_fmt", "yuv420p", "-movflags",
                        "+faststart", str(candidate)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(candidate),
                        "-f", "null", "-"], check=True)
        probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error",
            "-count_frames", "-select_streams", "v:0", "-show_streams",
            "-of", "json", str(candidate)]))["streams"][0]
        assert (probe["width"], probe["height"], int(probe["nb_read_frames"])) == (720, 1280, COUNT)
        candidate.replace(output)
        for i in (0, 36, 72, 108, 143):
            (output.parent / f"{output.stem}-{i:04d}.png").write_bytes(
                (root / f"{i:04d}.png").read_bytes())
        output.with_suffix(".json").write_text(json.dumps({
            "frames": COUNT, "fps": FPS, "duration": COUNT/FPS,
            "distinct_svg_frames": len(hashes),
            "distinct_raster_frames": len(raster_hashes),
            "geometry_preflight": "passed", "decode": "passed",
            "artistic_approval": False,
            "sha256": hashlib.sha256(output.read_bytes()).hexdigest()
        }, indent=2))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    render(p.parse_args().output)
