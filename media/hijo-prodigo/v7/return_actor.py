"""Return shot blocking: articulated actor over original parallax layers.
Uses only Python stdlib. Export SVG keyframes before committing to video render.
"""
import math
from foot_contact import ankle_path, knee_position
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
    # Separate pelvis motion from the upper body: subtle counter-rotation
    # and delayed cloth follow-through give weight to the walking cycle.
    torso = groups['son_torso']
    torso.set('transform', f'rotate({-1.8*swing:.3f} 225 378)')
    cloth = list(torso)[0]
    cloth.set('d', cloth.get('d').replace('302 526 278 520 266 534 239 525 220 538 194 528 170 534 151 520', f'{302+3*swing:.2f} 526 {278+4*swing:.2f} 520 {266+5*swing:.2f} 534 {239+5*swing:.2f} 525 {220+4*swing:.2f} 538 {194+3*swing:.2f} 528 {170+2*swing:.2f} 534 151 520'))
    # Solve legs against planted screen-space contacts, compensating actor scale.
    legs = groups['son_legs']
    for p in list(legs): legs.remove(p)
    scale = .70 + .025*t
    x = 355-22*t+1.8*math.sin(phase-.35)
    y = 970-678*scale-3*(1-math.cos(2*phase))
    for i, hx in enumerate((207,258)):
        cycle = t/1.45+i*.5
        step = math.floor(cycle)
        p = cycle-step
        def contact(k):
            time = (k-i*.5)*1.45
            return (355-22*time+(hx-220)*(.70+.025*time)+12, 970)
        wx, wy = ankle_path(contact(step),contact(step+1),p,lift=12)
        ax = (wx-x)/scale+220
        ay = (wy-y)/scale-15
        hip = (hx,493)
        kx, ky = knee_position(hip,(ax,ay),91,91,bend=1)
        E.SubElement(legs,tag('path'),{
            'd':f'M{hx-23} 490 L{hx+23} 490 Q{kx+20} {ky} {ax+17} {ay} L{ax-18} {ay} Q{kx-20} {ky} {hx-23} 490Z',
            'fill':'#88745c'})
        # Detailed sandal: map the sole to the existing ground-contact
        # height (+15), preserving the ankle target and left-facing pose.
        sandal = layer('son-sandal-detail.svg', f'sandal{i}_')
        sandal.set('width','90')
        sandal.set('height','45')
        shoe = E.SubElement(legs,tag('g'),{
            'transform':f'translate({ax-62.5:.3f} {ay-24:.3f})'})
        shoe.append(sandal)
        # Soft fabric folds follow the solved knee rather than the root.
        E.SubElement(legs,tag('path'),{
            'd':f'M{hx-12} 505 Q{kx-12} {ky-12} {ax-8} {ay-10} M{kx+7} {ky-8} Q{kx+15} {ky+10} {ax+8} {ay-8}',
            'fill':'none','stroke':'#b29a78','stroke-width':'2',
            'stroke-linecap':'round','opacity':'.55'})
    # Acting beat: the exhausted traveller lowers his extended hand, then
    # reaches toward home as recognition grows. Smoothstep avoids a pose pop.
    reach = max(0., min(1., (t-3.6)/1.8))
    reach = reach*reach*(3-2*reach)
    groups['son_near-arm'].set('transform',f'rotate({-30+24*reach+5*swing*(1-.65*reach):.3f} 181 270)')
    # The belt knot and loose ends follow the torso with delayed inertia.
    belt = E.SubElement(torso,tag('g'),{
        'transform':f'rotate({4*math.sin(phase-.7):.3f} 203 389)'})
    E.SubElement(belt,tag('path'),{
        'd':'M199 385 Q207 380 214 389 L209 397 199 395Z M204 394 Q197 420 185 437 L195 441 Q208 420 210 395Z M210 394 Q220 416 218 430 L226 428 Q227 407 215 391Z',
        'fill':'#9d8564','stroke':'#62513e','stroke-width':'1.4'})
    E.SubElement(belt,tag('path'),{
        'd':'M204 399 Q200 419 191 433 M216 399 Q222 413 222 425',
        'fill':'none','stroke':'#c2a77d','stroke-width':'1.1'})
    groups['son_far-arm'].set('transform',f'rotate({-8*swing:.3f} 270 270)')
    # Brief, asymmetrical blinks; replace eye whites, pupils and glints
    # together, keeping eyebrows and facial contours intact.
    head = groups['son_head']
    blink = max(math.exp(-((t-c)/.065)**2) for c in (1.18, 3.84, 5.42))
    if blink > .08:
        for eye in list(head):
            d = eye.get('d','')
            if d.startswith(('M172 154','M177 151','M179 151')):
                eye.set('opacity',f'{1-blink:.4f}')
        E.SubElement(head,tag('path'),{
            'd':'M172 154 Q182 158 192 154 M208 154 Q219 158 230 154',
            'fill':'none','stroke':'#634637','stroke-width':'1.8',
            'opacity':f'{blink:.4f}'})
    # The returning son gradually raises his gaze rather than looping
    # an identical head pose throughout the shot.
    gaze = max(0., min(1., (t-3.1)/2.1))
    gaze = gaze*gaze*(3-2*gaze)
    head.set('transform',f'rotate({2*math.sin(phase+.5)-5*gaze:.3f} 220 230)')
    # Warm reflected light on the travel-worn tunic, with irregular
    # brush-like strokes anchored to the articulated torso.
    reflected = E.SubElement(torso,tag('g'),{'stroke-linecap':'round','fill':'none'})
    for d, color, width, opacity in (
        ('M176 300 Q170 322 174 343','#b6ad83',2.1,.45),
        ('M178 396 Q174 420 173 436','#b9a17a',1.7,.48),
        ('M170 453 Q166 479 160 493','#c4a77d',2.4,.40),
        ('M193 503 Q198 488 199 476','#c2b394',1.2,.34),
        ('M274 409 Q280 442 281 460','#182f35',2.2,.42),
        ('M233 425 Q237 448 233 467','#91a39a',1.4,.40),
    ):
        E.SubElement(reflected,tag('path'),{'d':d,'stroke':color,
            'stroke-width':str(width),'opacity':str(opacity)})
    # Recognition changes the mouth from a tense line to a slightly
    # relaxed expression, preserving the established facial landmarks.
    for feature in list(head):
        d = feature.get('d','')
        if d.startswith('M198 153 Q195 165'):
            feature.set('d',d.replace('M186 194 Q200 187 215 192',
                f'M186 194 Q200 {187+7*gaze:.3f} 215 {192-2*gaze:.3f}'))
    scale = .70 + .025*t
    x = 355-22*t
    y = 970-678*scale-3*(1-math.cos(2*phase))
    x += 1.8*math.sin(phase-.35)
    wrapper = E.Element(tag('g'),transform=f'translate({x-220*scale:.3f} {y:.3f}) scale({scale:.4f})')
    wrapper.append(actor)
    # Soft contact shadow follows the actor, beneath both feet, not the camera.
    shadow = E.Element(tag('g'), {'id':'son_contact_shadow'})
    for rx, ry, opacity in ((58,12,.09),(43,8,.12),(29,5,.15)):
        E.SubElement(shadow,tag('ellipse'),{
            'cx':f'{x+8*scale:.3f}', 'cy':f'{970+2*scale:.3f}',
            'rx':f'{rx*scale:.3f}', 'ry':f'{ry*scale:.3f}',
            'fill':'#594638','opacity':str(opacity)})
    insert_actor(scene,shadow)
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
