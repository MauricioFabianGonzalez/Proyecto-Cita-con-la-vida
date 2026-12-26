"""Departure acting pass: clean tunic, purposeful stride, farewell glance.
Original V7 artwork only; SVG keyframes, no paid dependencies.
"""
import math
import xml.etree.ElementTree as E
from departure_environment import frame as environment
from return_environment import layer, tag

def smooth(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)

def frame(t):
    t=max(0.,min(6.,float(t)))
    scene=environment(t)
    actor=layer('son-returning-study.svg','depart_')
    actor.set('width','480')
    actor.set('height','720')
    groups={e.get('id'):e for e in actor.iter() if e.get('id')}
    torso=groups['depart_torso']
    # Restore intact hem and remove travel-worn patches for chronology.
    hem=list(torso)[0]
    hem.set('d', 'M185 247 Q224 230 263 252 Q290 280 282 350 L294 526 Q225 540 155 526 L169 359 Q149 294 185 247Z')
    for parent in torso.iter():
        for child in list(parent):
            if child.get('fill') in ('#786b55','#a68d70'):
                parent.remove(child)
    walk=smooth((t-.9)/.65)
    phase=2*math.pi*(t-.9)/1.2
    swing=math.sin(phase)*walk
    glance=smooth((t-.15)/.5)*(1-smooth((t-1.1)/.7))
    groups['depart_head'].set('transform',f'rotate({-7*glance+1.5*swing:.3f} 220 230)')
    groups['depart_near-arm'].set('transform',f'rotate({-37+12*swing+18*glance:.3f} 181 270)')
    groups['depart_far-arm'].set('transform',f'rotate({-10*swing:.3f} 270 270)')
    legs=groups['depart_legs']
    for child in list(legs): legs.remove(child)
    for i,hx in enumerate((207,258)):
        p=phase+i*math.pi
        ax=hx+28*math.cos(p)*walk
        ay=651-19*max(0,math.sin(p))*walk
        kx=(hx+ax)/2+9*max(0,math.sin(p))*walk
        E.SubElement(legs,tag('path'),{'d':f'M{hx-22} 490 L{hx+22} 490 Q{kx+19} 574 {ax+16} {ay} L{ax-17} {ay} Q{kx-20} 574 {hx-22} 490Z','fill':'#88745c'})
        E.SubElement(legs,tag('path'),{'d':f'M{ax-16} {ay-5} Q{ax-29} {ay+10} {ax-40} {ay+16} Q{ax-43} {ay+23} {ax+18} {ay+22} L{ax+17} {ay-5}Z','fill':'#74513c'})
    # Mirror the established left-facing drawing for departure to screen right.
    x=195+48*max(0,t-.9)
    s=.64
    y=1000-673*s-2*walk*(1-math.cos(2*phase))
    shadow=E.Element(tag('ellipse'),cx=f'{x:.3f}',cy='1001',rx='42',ry='8',fill='#594738',opacity='.22')
    wrapper=E.Element(tag('g'),transform=f'translate({x+220*s:.3f} {y:.3f}) scale({-s} {s})')
    wrapper.append(actor)
    scene.insert(1,shadow)
    scene.insert(2,wrapper)
    return scene

if __name__=='__main__':
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for i in range(13):
        E.ElementTree(frame(i/2)).write(args.output/f'departure-acting-{i:02}.svg',encoding='utf-8')
