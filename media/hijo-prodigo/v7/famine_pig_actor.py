"""Articulated famine pig, original V7 SVG. Standard library only.
Returns a transparent SVG layer at 720x1280; composite over famine pen.
"""
from pathlib import Path
import math
import xml.etree.ElementTree as E

NS = "http://www.w3.org/2000/svg"
E.register_namespace("", NS)
ASSET = Path(__file__).parent / "assets" / "famine-pig-articulated.svg"

def frame(t):
    root = E.parse(ASSET).getroot()
    nodes = {n.get("id"): n for n in root.iter() if n.get("id")}
    # Slow rooting, brief listening pause, then return to the ground.
    alert = math.exp(-((t-3.1)/.55)**2)
    dip = 12 + 7*math.sin(t*3.6) - 26*alert
    bob = 1.5*math.sin(t*3.6)
    nodes["pig"].set("transform", f"translate(520 835) scale(.85)")
    nodes["rooting-head"].set("transform", f"translate(-70 {-20+bob:.3f}) rotate({dip:.3f})")
    nodes["tail"].set("transform", f"rotate({8*math.sin(t*7):.3f} 77 -44)")
    # Keep hooves planted; only the head and tail articulate.
    for node in root.iter():
        if node.tag == "{"+NS+"}use" and "href" in node.attrib:
            node.set("{http://www.w3.org/1999/xlink}href", node.attrib.pop("href"))
    return root

def composite(t):
    bg = E.parse(ASSET.parent / "background_famine_pen_v1.svg").getroot()
    layer = frame(t)
    for child in list(layer):
        bg.append(child)
    return bg

if __name__ == "__main__":
    import sys
    E.ElementTree(composite(float(sys.argv[1]))).write(sys.stdout.buffer, encoding="utf-8", xml_declaration=True)
