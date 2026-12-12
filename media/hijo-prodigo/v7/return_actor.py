"""Return shot blocking: articulated actor over original parallax layers.
Uses only Python stdlib. Export SVG keyframes before committing to video render.
"""
import math
import xml.etree.ElementTree as E
from return_environment import environment, insert_actor, layer, tag

def frame(t):
    scene = environment(t)
    actor = layer('son-returning-study.svg', 'son_')
    actor.set('width','480')
    actor.set('height','720')
    groups = {e.get('id'):e for e in actor.iter() if e.get('id')}
    phase = 2*math.pi*t/1.45
    swing = math.sin(phase)
    # Split the existing paired leg paths into independent limbs.
    legs = groups['son_legs']
    originals = list(legs)
    for p in originals: legs.remove(p)
    for i in range(2):
        g = E.SubElement(legs,tag('g'),transform=f'rotate({(1-2*i)*9*swing:.3f} {207+51*i} 493)')
        for p in originals:
            d = p.get('d').split(' M')
            q = E.SubElement(g,tag('path'),dict(p.attrib))
            q.set('d',d[0] if i==0 else 'M'+d[1])
    groups['son_near-arm'].set('transform',f'rotate({-10+8*swing:.3f} 181 270)')
    groups['son_far-arm'].set('transform',f'rotate({-8*swing:.3f} 270 270)')
    groups['son_head'].set('transform',f'rotate({2*math.sin(phase+.5):.3f} 220 230)')
    scale = .70 + .025*t
    x = 355-22*t
    y = 970-678*scale-5*abs(math.sin(phase))
    wrapper = E.Element(tag('g'),transform=f'translate({x-220*scale:.3f} {y:.3f}) scale({scale:.4f})')
    wrapper.append(actor)
    insert_actor(scene,wrapper)
    return scene

if __name__ == '__main__':
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for i in range(13):
        E.ElementTree(frame(i/2)).write(args.output/f'return-{i:02}.svg',encoding='utf-8')
