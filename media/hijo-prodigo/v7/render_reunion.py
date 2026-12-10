"""Original V7 motion study. Requires Python 3, cairosvg, ffmpeg.
Run from any directory: python render_reunion.py
No network, paid services or published website changes.
This is a blocking/rig test, not an approved artistic shot.
"""
from pathlib import Path
import copy, math, subprocess, tempfile
import xml.etree.ElementTree as E
import cairosvg

ROOT = Path(__file__).resolve().parent
NS = 'http://www.w3.org/2000/svg'
E.register_namespace('', NS)
def tag(s): return '{'+NS+'}'+s
def load(name): return E.parse(ROOT/'assets'/name).getroot()
def group(root, ident):
    return next(e for e in root.iter() if e.get('id') == ident)
def smooth(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)
def rotate(root, ident, angle, x,y):
    group(root,ident).set('transform',f'rotate({angle} {x} {y})')
def character(scene, original, x,y,scale, tilt, prefix):
    node=copy.deepcopy(original)
    # Avoid duplicate gradient IDs between nested SVGs.
    ids={e.get('id'):prefix+e.get('id') for e in node.iter() if e.get('id')}
    for e in node.iter():
        for k,v in list(e.attrib.items()):
            if k=='id': e.set(k,ids[v])
            else:
                for old,new in ids.items(): v=v.replace('url(#'+old+')','url(#'+new+')')
                e.set(k,v)
    node.set('width','480'); node.set('height','720')
    g=E.SubElement(scene,tag('g'),transform=f'translate({x} {y}) scale({scale}) rotate({tilt} 240 675) translate(-240 -675)')
    g.append(node)

def closeup(t):
    # Editorial cut to a separately drawn embrace; animate the two arms
    # around their shoulder pivots, then settle into a quiet hold.
    scene=E.parse(ROOT/'embrace-pose-study.svg').getroot()
    scene.set('width','720'); scene.set('height','1280')
    settle=smooth((t-3.65)/1.05)
    breath=math.sin((t-3.65)*3.0)
    figures=next(e for e in scene if e.tag==tag('g') and e.get('stroke')=='#634d42')
    paths=list(figures)
    # The last four paths are sleeve/hand pairs, in depth order.
    for pair,pivot,angle in [(paths[-4:-2],(510,700),-5*(1-settle)+.5*breath),(paths[-2:],(180,785),7*(1-settle)-.6*breath)]:
        for p in pair:
            p.set('transform',f'rotate({angle:.3f} {pivot[0]} {pivot[1]})')
    # Replace the schematic foreground hand with the original articulated
    # hand study. Keep the wrist anchored to the sleeve and inherit its
    # shoulder rotation so the hand never slides independently.
    old_hand=paths[-1]
    hand=load('embrace-hand-study.svg')
    hand.set('width','480'); hand.set('height','300')
    # Namespace the study's paint servers before nesting.
    for e in hand.iter():
        for k,v in list(e.attrib.items()):
            if k=='id': e.set(k,'embrace_hand_'+v)
            else: e.set(k,v.replace('url(#skin)','url(#embrace_hand_skin)').replace('url(#cloth)','url(#embrace_hand_cloth)'))
    # The sleeve already exists in the pose; omit the study's extra cuff.
    artwork=next(e for e in hand if e.tag==tag('g'))
    for child in list(artwork)[:2]:
        artwork.remove(child)
    wrist=E.Element(tag('g'),transform=old_hand.get('transform',''))
    placement=E.SubElement(wrist,tag('g'),transform='translate(497 789) rotate(-48) scale(.29) translate(-119 -181)')
    placement.append(hand)
    index=list(figures).index(old_hand)
    figures.remove(old_hand)
    figures.insert(index,wrist)
    # Cloth shading must follow the sleeve, not float over the animated arm.
    # The pose's final two groups contain the painted fold overlays.
    # Move the sleeve-specific paths into the corresponding rotating pair.
    overlays=[e for e in scene if e.tag==tag('g') and e is not figures]
    for overlay in overlays:
        for p in list(overlay):
            d=p.get('d','')
            if d.startswith(('M205 787','M202 778','M206 805','M367 890')):
                overlay.remove(p)
                p.set('transform',paths[-2].get('transform',''))
                figures.insert(list(figures).index(wrist),p)
            elif d.startswith('M257 748'):
                overlay.remove(p)
                p.set('transform',paths[-4].get('transform',''))
                figures.insert(list(figures).index(paths[-3]),p)
    # Composite the atmosphere in output-pixel coordinates, independent of
    # the embrace drawing's native viewBox. CairoSVG does not implement
    # turbulence; use deterministic, translucent paper flecks instead.
    view = [float(v) for v in scene.get('viewBox','0 0 720 1280').split()]
    atmosphere=load('embrace-atmosphere.svg')
    for child in list(atmosphere):
        if child.get('filter') == 'url(#paper)':
            atmosphere.remove(child)
    atmosphere.set('x',str(view[0])); atmosphere.set('y',str(view[1]))
    atmosphere.set('width',str(view[2])); atmosphere.set('height',str(view[3]))
    scene.append(atmosphere)
    # Foreground olive in the close shot: subtle wind-driven sway, with
    # its root outside the frame and leaves confined to the lower left.
    olive=load('olive-foreground.svg')
    olive.set('width',str(view[2])); olive.set('height',str(view[3]))
    olive.set('x',str(view[0])); olive.set('y',str(view[1]))
    pivot_x=view[0]; pivot_y=view[1]+view[3]
    sway=1.4*math.sin((t-3.65)*1.8)
    near=E.SubElement(scene,tag('g'),transform=f'translate({-view[2]*.025*settle:.3f} 0) rotate({sway:.3f} {pivot_x} {pivot_y})')
    near.append(olive)
    import random
    rng=random.Random(27)
    grain=E.SubElement(scene,tag('g'),opacity='.12')
    for _ in range(1100):
        x=view[0]+rng.random()*view[2]
        y=view[1]+rng.random()*view[3]
        E.SubElement(grain,tag('circle'),cx=f'{x:.2f}',cy=f'{y:.2f}',
                     r=f'{rng.uniform(.18,.65)*view[2]/720:.3f}',
                     fill=rng.choice(('#fff1d4','#694b37')))
    return E.tostring(scene,encoding='utf-8')

def frame(t):
    if t>=3.65:
        return closeup(t)
    approach=smooth((t-.35)/2.85)
    # Finish the contact before the editorial cut; otherwise the wide shot
    # jumps from an unfinished reach to a fully closed embrace.
    embrace=smooth((t-2.85)/.75)
    walk=math.sin(t*math.pi*2*1.5)*(1-smooth((t-2.55)/.65))
    breathe=math.sin(t*2.4)
    scene=E.Element(tag('svg'),width='720',height='1280',viewBox='0 0 540 960')
    bg=load('reunion-landscape-textured.svg')
    fg=group(bg,'foreground')
    bg.remove(fg)
    bg.set('width','540'); bg.set('height','960')
    group(bg,'distance').set('transform',f'translate({-2*approach} 0) scale(1.01)')
    scene.append(bg)
    # Soft atmospheric wash: break the flat distant silhouettes with
    # translucent, irregular horizontal strokes, behind the actors.
    haze=E.SubElement(scene,tag('g'),opacity='.22')
    for i in range(36):
        x=(i*73.17)%540
        y=315+(i*31.71)%180
        w=18+(i*13)%64
        E.SubElement(haze,tag('path'),d=f'M{x:.2f} {y:.2f} q{w*.45:.2f} -4 {w:.2f} 1',
                     fill='none',stroke='#e8d4ad',**{'stroke-width':str(1+i%3),'stroke-linecap':'round','opacity':'.35'})
    # Warm airborne dust, individually drifting in world space.
    for i in range(28):
        px=(i*83.71+ t*(2.1+i%4))%540
        py=420+(i*47.3)%430+3*math.sin(t*.8+i)
        alpha=.10+.12*(.5+.5*math.sin(t*1.3+i))
        E.SubElement(scene,tag('circle'),cx=f'{px:.2f}',cy=f'{py:.2f}',r=str(.5+(i%3)*.35),fill='#ffe6b3',opacity=f'{alpha:.3f}')
    fx=155+58*approach; sx=385-104*approach
    # Ease into shoulder contact rather than leaving a gap at the hold.
    fx+=7*embrace; sx-=7*embrace
    # Layered contact shadows soften the hard ellipse and keep the
    # walking figure grounded as its weight transfers between feet.
    for x, lift in ((fx,0),(sx,abs(walk)*2)):
        for j in range(8):
            E.SubElement(scene,tag('ellipse'),cx=f'{x+2*j:.2f}',cy=f'{812+j*.65:.2f}',
                         rx=f'{27+j*3+lift*.5:.2f}',ry=f'{4+j*1.2:.2f}',
                         fill='#493b29',opacity=f'{(.045 if j<4 else .025)*(1-lift*.035):.3f}')
    # Small dust puffs follow the alternating footfalls, not the camera.
    for step in range(5):
        impact=.35+step/1.5
        age=t-impact
        if 0<=age<.55:
            at=smooth((impact-.35)/2.85)
            foot=385-104*at+(-1 if step%2 else 1)*12
            for k in range(6):
                E.SubElement(scene,tag('ellipse'),cx=f'{foot+(k-2.5)*age*17:.2f}',
                             cy=f'{810-age*(8+k*2):.2f}',rx=f'{1+age*5:.2f}',ry=f'{.6+age*2:.2f}',
                             fill='#d9bc8a',opacity=f'{.22*(1-age/.55):.3f}')
    father=load('father-reaching-study.svg')
    son=load('son-returning-study.svg')
    rotate(father,'reaching-arm',-18*(1-approach)-12*embrace,275,278)
    rotate(father,'head',5*embrace+1.2*breathe,218,242)
    rotate(son,'near-arm',-23*(1-approach)+12*embrace,176,270)
    rotate(son,'far-arm',8*walk,270,275)
    # Alternate the independently drawn legs around their hip pivots.
    legs=group(son,'legs')
    for shape in list(legs):
        halves=shape.get('d').split(' M',1)
        if len(halves)!=2:
            raise ValueError('Expected two leg subpaths')
        for side,d in enumerate((halves[0],'M'+halves[1])):
            part=copy.deepcopy(shape)
            part.set('d',d)
            pivot=207 if side==0 else 258
            angle=(1 if side==0 else -1)*9*walk
            # Lift only the swing foot; the opposite leg bears weight.
            # Apply the same transform to trousers and sandal subpaths.
            swing=max(0,(1 if side==0 else -1)*walk)
            lift=14*swing
            part.set('transform',f'translate(0 {-lift:.3f}) rotate({angle:.3f} {pivot} 495)')
            legs.append(part)
        legs.remove(shape)
    # Draw a brief blink and a soft closing of the eyes as contact nears.
    # Preserve the original eye shapes outside the blink interval.
    head=group(son,'head')
    blink=max(0,1-abs(t-1.15)/.105)
    closed=max(blink,smooth((t-3.05)/.48))
    for p in list(head):
        d=p.get('d','')
        if d.startswith(('M172 154','M177 151','M179 151')):
            p.set('opacity',f'{1-closed:.3f}')
    if closed>.001:
        E.SubElement(head,tag('path'),d='M172 154 Q182 158 192 154 M208 154 Q219 158 230 154',fill='none',stroke='#634637',**{'stroke-width':'1.7','opacity':f'{closed:.3f}'})
    rotate(son,'head',-10*embrace+1.5*breathe,220,245)
    character(scene,father,fx,810-2*breathe,.58,-3*embrace,'f_')
    character(scene,son,sx,810-abs(walk)*2,.55,4*embrace,'s_')
    fg.set('transform',f'translate({-5*approach} 0) scale(1.015)')
    scene.append(fg)
    # Near-plane olive, independent of the painted background. Keep the
    # trunk outside the actors' silhouettes and let the canopy frame the sky.
    olive=E.parse(ROOT/'art'/'olive-grove-painted-overlay.svg').getroot()
    olive.set('width','540'); olive.set('height','960')
    near=E.SubElement(scene,tag('g'),transform=f'translate({-14-12*approach:.3f} {-2*approach:.3f}) scale(1.025)')
    near.append(olive)
    return E.tostring(scene,encoding='utf-8')

def main():
    output=ROOT/'reunion-motion-study.mp4'
    if output.exists(): raise SystemExit('Existing render; move it before rerendering.')
    with tempfile.TemporaryDirectory() as d:
        for i in range(144):
            cairosvg.svg2png(bytestring=frame(i/24),write_to=str(Path(d)/f'{i:04d}.png'))
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-framerate','24','-i',str(Path(d)/'%04d.png'),'-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(output)],check=True)
        subprocess.run(['ffprobe','-v','error','-show_entries','stream=width,height,r_frame_rate:format=duration','-of','json',str(output)],check=True)
if __name__=='__main__': main()
