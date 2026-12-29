"""Bake the original mantle's SMIL path into a static SVG for CairoSVG.
CairoSVG does not evaluate SMIL. Sample in seconds before rasterizing.
Usage: python mantle_sampler.py 2.1 /tmp/mantle.svg
"""
import re
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
TAG = lambda name: "{"+NS+"}"+name
TOKEN = re.compile(r"[A-Za-z]|[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?")

def interpolate(a, b, weight):
    aa, bb = TOKEN.findall(a), TOKEN.findall(b)
    if len(aa) != len(bb):
        raise ValueError("Incompatible mantle path topology")
    out = []
    for x, y in zip(aa, bb):
        if x.isalpha() or y.isalpha():
            if x != y:
                raise ValueError("Incompatible path commands")
            out.append(x)
        else:
            out.append(f"{float(x)+(float(y)-float(x))*weight:.3f}")
    return " ".join(out)

def sample_mantle(seconds):
    root = ET.parse(Path(__file__).resolve().parent / "assets" / "reunion-cloth-motion.svg").getroot()
    for path in root.iter(TAG("path")):
        for anim in list(path):
            if anim.tag != TAG("animate") or anim.get("attributeName") != "d":
                continue
            duration = float(anim.get("dur").removesuffix("s"))
            phase = max(0., min(1., seconds/duration))
            keys = list(map(float, anim.get("keyTimes").split(";")))
            values = anim.get("values").split(";")
            if len(keys) != len(values):
                raise ValueError("Mismatched mantle keyframes")
            i = next((i for i in range(len(keys)-1) if phase <= keys[i+1]), len(keys)-2)
            weight = (phase-keys[i])/(keys[i+1]-keys[i])
            path.set("d", interpolate(values[i], values[i+1], weight))
            path.remove(anim)
    return root

if __name__ == "__main__":
    # Verify motion, endpoint continuity and absence of unsupported SMIL.
    def silhouette(t):
        return next(sample_mantle(t).iter(TAG("path"))).get("d")
    assert silhouette(0) == silhouette(6)
    assert silhouette(0) != silhouette(2.28)
    assert not list(sample_mantle(2).iter(TAG("animate")))
    ET.ElementTree(sample_mantle(float(sys.argv[1]))).write(sys.argv[2], encoding="utf-8", xml_declaration=True)
