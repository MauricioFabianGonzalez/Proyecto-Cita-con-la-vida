"""Articulated celebration guest, original V7 SVG; free CairoSVG.
Coordinates are in the original 720x1280 rig. No render on import.
"""
import math
import xml.etree.ElementTree as ET
from pathlib import Path

def frame_svg(t, source=None):
    root=ET.parse(source or Path(__file__).parent/'assets/feast-dancing-guest-rig.svg').getroot()
    n={e.get('id'):e for e in root.iter() if e.get('id')}
    p=2*math.pi*t/1.2
    sway=math.sin(p)
    lift=max(0,math.cos(p))
    def rot(key, angle, x, y):
        n[key].set('transform',f'rotate({angle:.3f} {x} {y})')
    n['guest'].set('transform',f'translate({8*sway:.3f} {-5*lift:.3f})')
    rot('left-arm',-13-18*sway,455,658)
    rot('right-arm',13-18*sway,500,658)
    rot('left-leg',7*math.cos(p),469,805)
    rot('right-leg',-7*math.cos(p),488,805)
    rot('torso',3*sway,480,800)
    rot('head',-4*sway,478,650)
    return ET.tostring(root,encoding='utf-8')

def frame_png(t, source=None):
    import cairosvg
    return cairosvg.svg2png(bytestring=frame_svg(t,source),output_width=720,output_height=1280)
