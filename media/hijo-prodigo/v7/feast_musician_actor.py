"""Animate the original feast musician SVG using free CairoSVG.
Returns transparent PNG bytes for compositing; no rendering on import.
"""
import math
import xml.etree.ElementTree as ET
from pathlib import Path

def pose(t):
    phase=2*math.pi*t/0.72
    # Quick downstroke, slower recovery; elbow and wrist move separately.
    strike=(0.5+0.5*math.cos(phase))**3
    return  -18+28*strike, 12-36*strike, 1.5*math.sin(phase/2)

def frame_svg(t, source=None):
    source=Path(source or Path(__file__).parent/'assets/feast-musician-rig.svg')
    root=ET.parse(source).getroot()
    nodes={n.get('id'):n for n in root.iter() if n.get('id')}
    upper,fore,body=pose(t)
    nodes['musician'].set('transform',f'translate(540 750) rotate({body:.3f})')
    nodes['striking-upper'].set('transform',f'translate(40 -30) rotate({upper:.3f})')
    nodes['striking-forearm'].set('transform',f'translate(27 42) rotate({fore:.3f})')
    return ET.tostring(root,encoding='utf-8')

def frame_png(t, source=None):
    import cairosvg
    return cairosvg.svg2png(bytestring=frame_svg(t,source),output_width=720,output_height=1280)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    p.add_argument('--seconds',type=float,default=0)
    a=p.parse_args()
    with a.output.open('xb') as f:
        f.write(frame_png(a.seconds))
