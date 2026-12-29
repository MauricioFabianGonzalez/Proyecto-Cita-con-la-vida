"""Departure courtyard staging, original V7 SVG composition.
Exports a six-second sequence of keyframes; no external dependencies.
Not a final shot: character acting and audio must be added before approval.
"""
import math
import xml.etree.ElementTree as E
from return_environment import layer, tag

def frame(t):
    u=max(0.,min(1.,float(t)/6))
    scene=E.Element(tag('svg'),width='720',height='1280',viewBox='0 0 720 1280')
    courtyard=layer('departure-courtyard-v1.svg','court_')
    courtyard.set('width','540')
    courtyard.set('height','960')
    groups={e.get('id'):e for e in courtyard.iter() if e.get('id')}
    foreground=groups['court_foreground']
    courtyard.remove(foreground)
    camera=E.SubElement(scene,tag('g'),transform=f'translate({-9*u:.3f} {-4*u:.3f}) scale(1.37)')
    camera.append(courtyard)
    # Separate foreground from the architecture; keep the plant rooted.
    front=E.SubElement(scene,tag('g'),transform=f'translate({-19*u:.3f} {-4*u:.3f}) scale(1.40)')
    front.append(foreground)
    foreground.set('transform',f'rotate({1.2*math.sin(2*math.pi*t/3):.3f} 540 960)')
    # A soft, fixed threshold shadow provides a contact plane for actors.
    shadow=E.Element(tag('path'),{'d':'M75 750 L228 700 L344 738 L176 805 Z','fill':'#594738','opacity':'.17'})
    camera.append(shadow)
    # Original household pottery and basket, anchored beside the left wall.
    # Keep the same world transform as the architecture, behind the actor.
    props=layer('departure-courtyard-props.svg','court_props_')
    props.set('x','-12')
    props.set('y','632')
    props.set('width','160')
    props.set('height','116')
    camera.append(props)
    return scene

if __name__=='__main__':
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for i in range(13):
        E.ElementTree(frame(i/2)).write(args.output/f'departure-{i:02}.svg',encoding='utf-8')
