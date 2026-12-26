"""V7 inheritance shot: original character layers and continuous purse handoff.
Export SVG keyframes for inspection; no paid dependencies or automatic render.
"""
import math
import xml.etree.ElementTree as E
from return_environment import layer, tag

def ease(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)

def frame(t):
    t=max(0.,min(6.,float(t)))
    reach=ease((t-.7)/1.8)
    release=ease((t-3.1)/1.3)
    scene=E.Element(tag('svg'),width='720',height='1280',viewBox='0 0 720 1280')
    scene.append(layer('background_interior_inheritance_v1.svg','room_'))
    # Warm window light is behind the actors; dust drifts without flicker.
    light=layer('inheritance-window-light.svg','light_')
    for i,e in enumerate(light.iter(tag('circle'))):
        x=float(e.get('cx')); y=float(e.get('cy'))
        e.set('cx',f'{x+3*t+2*math.sin(t+i):.3f}')
        e.set('cy',f'{y-1.8*t+2*math.cos(t*.8+i):.3f}')
    scene.append(light)
    actors=[]
    for name,prefix,x,s in [('father-reaching-study.svg','dad_',28,.79),('son-returning-study.svg','son_',340,.76)]:
        a=layer(name,prefix)
        a.set('width','480'); a.set('height','720')
        y=1000-680*s
        E.SubElement(scene,tag('ellipse'),cx=str(x+220*s),cy='1001',rx='65',ry='9',fill='#4c352b',opacity='.24')
        g=E.Element(tag('g'),transform=f'translate({x} {y}) scale({s})')
        g.append(a); actors.append(g)
        ids={e.get('id'):e for e in a.iter() if e.get('id')}
        if prefix=='dad_':
            ids['dad_head'].set('transform',f'rotate({5*reach-2*release} 218 230)')
            ids['dad_reaching-arm'].set('transform',f'rotate({-18+18*reach+24*release} 263 271)')
        else:
            torso=ids['son_torso']
            list(torso)[0].set('d','M185 247 Q224 230 263 252 Q290 280 282 350 L294 526 Q225 540 155 526 L169 359 Q149 294 185 247Z')
            for parent in torso.iter():
                for child in list(parent):
                    if child.get('fill') in ('#786b55','#a68d70'):
                        parent.remove(child)
            ids['son_head'].set('transform',f'rotate({-3+8*reach-9*release} 220 230)')
            ids['son_near-arm'].set('transform',f'rotate({-23+23*reach-25*release} 181 260)')
            ids['son_far-arm'].set('transform',f'rotate({-5*reach} 270 270)')
    for g in actors: scene.append(g)
    # The purse follows the father's palm until contact, then the son's.
    def hand(x,s,px,py,hx,hy,angle):
        a=math.radians(angle)
        dx=hx-px; dy=hy-py
        return (x+s*(px+dx*math.cos(a)-dy*math.sin(a)),1000-680*s+s*(py+dx*math.sin(a)+dy*math.cos(a)))
    f=hand(28,.79,263,271,420,315,-18+18*reach+24*release)
    h=hand(340,.76,181,260,43,310,-23+23*reach-25*release)
    blend=ease((t-2.5)/.6)
    x=f[0]*(1-blend)+h[0]*blend
    y=f[1]*(1-blend)+h[1]*blend
    prop=layer('inheritance-purse-prop-v1.svg','gift_')
    for child in list(prop):
        if child.tag!=tag('defs') and child.get('id')!='gift_purse':
            prop.remove(child)
    prop.set('width','720'); prop.set('height','1280')
    g=E.SubElement(scene,tag('g'),transform=f'translate({x} {y+22}) scale(.23) translate(-350 -722)')
    g.append(prop)
    # Foreground fingers from the original contact study: retain the existing
    # sleeves and arm silhouettes, but paint the grip above the leather.
    # The study's palm paths are in 600x360 coordinates.
    study=layer('inheritance-hand-contact-study.svg','grip_')
    group=next(e for e in study if e.tag==tag('g'))
    paths=list(group)
    for defs in study.findall(tag('defs')):
        scene.append(defs)
    for who,indices,anchor,alpha in (
        ('father',(4,5),(296,213),1-release),
        ('son',(7,8),(326,141),blend)):
        if alpha<=0: continue
        import copy
        # Keep the father's palm under the bag and the son's fingers at its tie.
        offset=34 if who=='father' else 3
        grip=E.SubElement(scene,tag('g'),transform=f'translate({x} {y+offset}) scale(.23) translate({-anchor[0]} {-anchor[1]})',opacity=f'{alpha:.4f}',stroke='#674735', **{'stroke-width':'2.5','stroke-linejoin':'round','stroke-linecap':'round'})
        # Copy only skin and finger lines, not the study's bag or sleeves.
        for index in indices:
            grip.append(copy.deepcopy(paths[index]))
    return scene

if __name__=='__main__':
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for i in range(13):
        E.ElementTree(frame(i/2)).write(args.output/f'inheritance-{i:02}.svg',encoding='utf-8')
