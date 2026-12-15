"""Original return-road environment compositor; no paid dependencies.
Import environment(t) to obtain a 720x1280 SVG scene, then insert the actor
before the foreground group. This is not an approved character shot.
"""
from pathlib import Path
import math
import xml.etree.ElementTree as E

ROOT = Path(__file__).resolve().parent / 'assets'
NS = 'http://www.w3.org/2000/svg'
E.register_namespace('', NS)
def tag(name): return '{'+NS+'}'+name

def layer(name, prefix):
    node = E.parse(ROOT / name).getroot()
    ids = {e.get('id'): prefix+e.get('id') for e in node.iter() if e.get('id')}
    for e in node.iter():
        for k,v in list(e.attrib.items()):
            if k == 'id':
                e.set(k, ids[v])
            else:
                for old,new in ids.items():
                    v = v.replace('url(#'+old+')', 'url(#'+new+')')
                    if v == '#'+old and k.endswith('href'):
                        v = '#'+new
                e.set(k,v)
    node.set('width','720')
    node.set('height','1280')
    # CairoSVG expects SVG 1.1 xlink references for reusable drawings.
    for e in node.iter(tag('use')):
        if 'href' in e.attrib:
            e.set('{http://www.w3.org/1999/xlink}href', e.attrib.pop('href'))
    return node

def environment(t):
    t = max(0., min(6., float(t)))
    u = t/6
    scene = E.Element(tag('svg'), width='720', height='1280', viewBox='0 0 720 1280')
    far = E.SubElement(scene,tag('g'), transform=f'translate({-8*u:.3f} {-5*u:.3f}) scale(1.025)')
    painted = layer('return_gouache_study.svg','paint_')
    # CairoSVG does not implement turbulence; omit unsupported paper filter.
    for parent in painted.iter():
        for child in list(parent):
            if child.tag == tag('filter'):
                parent.remove(child)
        if parent.get('filter'):
            del parent.attrib['filter']
    far.append(painted)
    dust = layer('return-dust-overlay.svg','dust_')
    for i,e in enumerate(dust.iter(tag('ellipse'))):
        x=float(e.get('cx','0')); y=float(e.get('cy','0'))
        e.set('cx',f'{x+12*t+4*math.sin(t+i):.3f}')
        e.set('cy',f'{y-3*t+2*math.sin(t*1.2+i):.3f}')
    scene.append(dust)
    near = E.SubElement(scene,tag('g'),id='foreground',
        transform=f'translate({-24*u:.3f} 0) scale(1.06)')
    near.append(layer('return-road-foreground.svg','fg_'))
    wheat = layer('foreground-wheat.svg','wheat_')
    for i,e in enumerate(wheat.iter(tag('use'))):
        original = e.get('transform','')
        e.set('transform', original + f' rotate({2.8*math.sin(2.1*t+i*.37):.3f})')
    near.append(wheat)
    return scene

def insert_actor(scene, actor):
    foreground = next(e for e in scene if e.get('id') == 'foreground')
    scene.insert(list(scene).index(foreground), actor)

if __name__ == '__main__':
    # Export three distinct keyframes for visual inspection, not a duplicate render.
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for t in (0,3,6):
        E.ElementTree(environment(t)).write(args.output/f'return-environment-{t}.svg',encoding='utf-8')
