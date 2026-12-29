"""V7 famine blocking: reuse the established illustrated son, not V6.
Exports composited SVG frames using only the Python standard library.
"""
import math
import xml.etree.ElementTree as E
from famine_pig_actor import composite
from return_environment import layer, tag

def frame(t):
    scene = composite(t)
    actor = layer('son-returning-study.svg', 'hungry_')
    actor.set('width', '480')
    actor.set('height', '720')
    groups = {n.get('id'): n for n in actor.iter() if n.get('id')}
    u = max(0., min(1., (t-2.4)/2.4))
    u = u*u*(3-2*u)
    breath = math.sin(t*2.1)
    groups['hungry_head'].set('transform', f'rotate({-12+15*u+1.2*breath:.3f} 220 230)')
    groups['hungry_near-arm'].set('transform', f'rotate({-48+18*u+2*breath:.3f} 181 270)')
    groups['hungry_far-arm'].set('transform', f'rotate({8+3*breath:.3f} 270 270)')
    groups['hungry_torso'].set('transform', f'rotate({-2+2*u+.6*breath:.3f} 220 490)')
    # Keep feet fixed throughout the realization beat.
    s = .78
    x, ground = 235, 980
    for rx, ry, opacity in ((65,13,.08),(45,8,.13)):
        E.SubElement(scene, tag('ellipse'), {'cx':str(x),'cy':str(ground),
            'rx':str(rx),'ry':str(ry),'fill':'#48372f','opacity':str(opacity)})
    wrapper = E.SubElement(scene, tag('g'), {'transform':
        f'translate({x-220*s:.3f} {ground-678*s:.3f}) scale({s})'})
    wrapper.append(actor)
    return scene

if __name__ == '__main__':
    from pathlib import Path
    import sys
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for i in range(13):
        E.ElementTree(frame(i/2)).write(out/f'famine-{i:02}.svg', encoding='utf-8')
