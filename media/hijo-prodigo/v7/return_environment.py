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
    # Distant settlement stays behind the actor and foreground, anchored to terrain.
    # Lower the base onto the hillside and share the far camera transform.
    village = E.SubElement(far, tag('g'), id='distant_settlement',
                           transform='translate(0 22)')
    village.append(layer('return-distant-village.svg', 'village_'))
    # Original dry-brush marks: deterministic, fixed to the painted landscape.
    # Short translucent strokes break the flat road surface without flicker.
    import random
    rng = random.Random(713)
    texture = E.SubElement(far, tag('g'), id='road_dry_brush')
    for i in range(340):
        yy = rng.uniform(1000, 1250)
        xx = rng.uniform(12, 708)
        length = rng.uniform(3, 18)
        E.SubElement(texture, tag('path'), {
            'd': f'M{xx:.2f} {yy:.2f} q{length*.45:.2f} {-rng.uniform(.3,2):.2f} {length:.2f} {rng.uniform(-1,1):.2f}',
            'fill':'none', 'stroke':rng.choice(('#a17d53','#e7cba0','#8c785a')),
            'stroke-width':f'{rng.uniform(.4,1.5):.2f}',
            'stroke-linecap':'round','opacity':f'{rng.uniform(.05,.17):.3f}'})

    # Hand-shaped dry-stone terrace walls, following the hillside perspective.
    # Each stone is individually shaded; fixed seed prevents temporal flicker.
    walls = E.SubElement(far, tag('g'), id='terrace_walls')
    import random
    stone_rng = random.Random(418)
    for x0, y0, width, slope, size in ((-12, 691, 275, -.19, 13), (480, 665, 255, .13, 10), (-8, 824, 205, -.24, 20)):
        for row in range(2):
            x = x0 - row*size*.4
            while x < x0+width:
                w = stone_rng.uniform(size*.7, size*1.5)
                y = y0 + (x-x0)*slope + row*size*.48
                h = size*.55
                E.SubElement(walls, tag('path'), {
                    'd': f'M{x:.2f} {y:.2f} l{w*.18:.2f} {-h*.18:.2f} {w*.65:.2f} {h*.12:.2f} {w*.17:.2f} {h*.28:.2f} {-w*.08:.2f} {h*.65:.2f} {-w*.82:.2f} {-h*.08:.2f} Z',
                    'fill': stone_rng.choice(('#b2a17b','#a39370','#c2ad83','#918569')),
                    'stroke':'#786b50','stroke-width':'.65','opacity':'.78'})
                x += w*.94

    # Painted olive scrub: irregular silhouettes and layered leaf strokes.
    # Fixed world-space placement keeps the foliage attached to the terraces.
    scrub = E.SubElement(far, tag('g'), id='terrace_olive_scrub')
    foliage_rng = random.Random(912)
    for x, y, s in ((42,675,.55),(123,659,.45),(215,640,.38),(530,670,.42),(650,684,.65),(37,809,.8),(145,782,.62)):
        g = E.SubElement(scrub, tag('g'), transform=f'translate({x} {y}) scale({s})')
        E.SubElement(g, tag('path'), {'d':'M0 0 Q-5 -17 3 -36 M0 -12 Q-17 -23 -25 -34 M1 -18 Q16 -29 24 -39','fill':'none','stroke':'#71674c','stroke-width':'2.8','stroke-linecap':'round'})
        for j in range(55):
            lx = foliage_rng.gauss(0,16)
            ly = foliage_rng.gauss(-34,9)
            if abs(lx)>37 or ly>-12 or ly<-58:
                continue
            angle = foliage_rng.uniform(-65,65)
            E.SubElement(g, tag('ellipse'), {'cx':f'{lx:.2f}','cy':f'{ly:.2f}','rx':f'{foliage_rng.uniform(3,8):.2f}','ry':f'{foliage_rng.uniform(1.4,3.1):.2f}','transform':f'rotate({angle:.1f} {lx:.2f} {ly:.2f})','fill':foliage_rng.choice(('#777b50','#92956a','#a9a77a','#59674d','#c1b78a')),'opacity':'.85'})

    # Two distant swallows: original three-pose wing artwork, staggered
    # flight cycles and curved world-space trajectories above the settlement.
    birds = E.SubElement(far, tag('g'), id='distant_swallow_flight', opacity='.62')
    for i in range(2):
        bird = layer('distant-swallow.svg', f'flight_{i}_')
        bird.set('width', '34')
        bird.set('height', '17')
        bird.set('x', f'{145 + 49*t - 46*i:.3f}')
        bird.set('y', f'{365 - 11*t + 19*i + 7*math.sin(t*1.4-i):.3f}')
        phase = int((t*7 + i*1.7) % 4)
        pose = ('up', 'level', 'down', 'level')[phase]
        wing = next(bird.iter(tag('use')))
        href = '{http://www.w3.org/1999/xlink}href'
        wing.set(href, f'#flight_{i}_{pose}')
        wing.attrib.pop('href', None)
        birds.append(bird)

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
    # Independent near-camera grass bank. Keep its roots below the frame
    # and use a small wind shear around the ground line, not a sliding root.
    grass = E.SubElement(near, tag('g'), id='wild_grass_bank',
        transform=f'translate({-10*u:.3f} 0) translate(0 1280) skewX({1.3*math.sin(1.7*t):.3f}) translate(0 -1280)',
        opacity='.86')
    grass.append(layer('foreground-wild-grass.svg','wildgrass_'))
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
