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
    # Continuous head, neck and shoulder drawings replace the separate
    # neck and profile layers. Keep torso silhouettes and arm depth order.
    study=load('reunion-neck-study.svg')
    defs=next(e for e in scene if e.tag==tag('defs'))
    for ident in ('skin','cloth','hairFather','hairSon','blueCloth'):
        paint=copy.deepcopy(group(study,ident))
        paint.set('id','neck_'+ident)
        defs.append(paint)
    for ident,old,placement in (
        ('son',paths[1:7],'translate(-16 294) scale(.94)'),
        ('father',paths[8:16],'translate(112 333) scale(.96)'),
    ):
        profile=copy.deepcopy(group(study,ident))
        for e in profile.iter():
            for paint in ('skin','cloth','hairFather','hairSon','blueCloth'):
                if e.get('fill')=='url(#'+paint+')':
                    e.set('fill','url(#neck_'+paint+')')
        # Close-shot acting: the eyelid and mouth settle independently.
        # Keep the original contour and neck fixed to avoid a sliding head.
        line=next(e for e in profile if e.get('fill')=='none' and e.get('stroke-linecap')=='round')
        d=line.get('d')
        if ident=='father':
            d=d.replace('M206 194 Q215 199 222 194',f'M206 194 Q215 {197+3*settle:.2f} 222 194')
            d=d.replace('M221 225 Q230 227 237 223',f'M221 225 Q230 {227+2*settle:.2f} 237 {223-2*settle:.2f}')
            E.SubElement(profile,tag('path'),d='M192 185 Q198 187 201 191 M195 202 Q201 205 204 204 M218 229 Q224 232 229 230',fill='none',stroke='#956c53',opacity='.55',**{'stroke-width':'1.2','stroke-linecap':'round'})
        else:
            d=d.replace('M399 199 Q409 204 417 199',f'M399 199 Q409 {201+4*settle:.2f} 417 199')
            d=d.replace('M389 240 Q401 245 410 238',f'M389 240 Q401 {243+3*settle:.2f} 410 {238-2*settle:.2f}')
            E.SubElement(profile,tag('path'),d='M403 205 Q398 213 400 220 Q404 223 406 218 Q407 213 403 205Z',fill='#e8d6b6',stroke='none',opacity=f'{.48*(1-.65*settle):.3f}')
        line.set('d',d)
        profile.set('transform',placement)
        index=list(figures).index(old[0])
        for element in old: figures.remove(element)
        figures.insert(index,profile)
    # The last four paths are sleeve/hand pairs, in depth order.
    for pair,pivot,angle in [(paths[-4:-2],(510,700),-5*(1-settle)+.5*breath),(paths[-2:],(180,785),7*(1-settle)-.6*breath)]:
        for p in pair:
            p.set('transform',f'rotate({angle:.3f} {pivot[0]} {pivot[1]})')
    # Both hands use the new original pose sheet. Extract only the selected
    # group and its paint server; anchor each wrist to its rotating sleeve.
    def posed_hand(old, ident, placement, prefix):
        study=load('reunion-hand-study.svg')
        paint=copy.deepcopy(group(study,'skin'))
        paint.set('id',prefix+'skin')
        defs.append(paint)
        source=copy.deepcopy(group(study,ident))
        source.attrib.pop('transform',None)
        wrist=E.Element(tag('g'),transform=old.get('transform',''))
        art=E.SubElement(wrist,tag('g'),transform=placement,
            fill='url(#'+prefix+'skin)',stroke='#80563e',
            **{'stroke-width':'1.6','stroke-linejoin':'round','stroke-linecap':'round'})
        art.append(source)
        index=list(figures).index(old)
        figures.remove(old)
        figures.insert(index,wrist)
        return wrist
    # Local wrist midpoints: father (15,138), son (160,122).
    rear_wrist=posed_hand(paths[-3],'son-gripping-hand',
        'translate(224 716) rotate(12) scale(.38) translate(-160 -122)','rear_hand_')
    wrist=posed_hand(paths[-1],'father-resting-hand',
        'translate(511 788) rotate(-24) scale(.43) translate(-15 -138)','front_hand_')
    # Replace the front hand with the detailed shoulder-contact drawing.
    # Extract only skin and knuckle details: the existing animated sleeve
    # already supplies the cuff. Anchor the new wrist at the old wrist pivot.
    contact=load('reunion-hand-shoulder.svg')
    paint=copy.deepcopy(group(contact,'skin'))
    paint.set('id','shoulder_contact_skin')
    defs.append(paint)
    art=E.SubElement(wrist,tag('g'),
        transform='translate(511 788) rotate(-24) scale(.23) translate(-171 -241)')
    for element in list(contact)[2:4]:
        part=copy.deepcopy(element)
        for e in part.iter():
            if e.get('fill')=='url(#skin)':
                e.set('fill','url(#shoulder_contact_skin)')
        art.append(part)
    # Remove the previous hand only after the replacement is assembled.
    wrist.remove(list(wrist)[0])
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
                figures.insert(list(figures).index(rear_wrist),p)
    # Integrate the original foreground arm study as painted sleeve detail.
    # Map its shoulder-to-cuff axis onto the existing animated sleeve.
    # Clip to the rig silhouette so the new art cannot create a second arm.
    sleeve=paths[-2]
    clip=E.SubElement(defs,tag('clipPath'),id='father_sleeve_clip')
    E.SubElement(clip,tag('path'),d=sleeve.get('d'))
    study=load('father-embrace-foreground.svg')
    paint=copy.deepcopy(group(study,'cloth'))
    paint.set('id','foreground_arm_cloth')
    defs.append(paint)
    moving=E.Element(tag('g'),transform=sleeve.get('transform',''))
    clipped=E.SubElement(moving,tag('g'),**{'clip-path':'url(#father_sleeve_clip)'})
    # Affine mapping: study shoulder (72,45) -> (205,785),
    # cuff (265,240) -> (510,788). Preserve the curved elbow.
    detail=E.SubElement(clipped,tag('g'),transform='matrix(1.05 -.52 .524 .53 105.82 798.59)',opacity='.72')
    source=next(e for e in study if e.tag==tag('g'))
    for element in list(source)[:4]:
        part=copy.deepcopy(element)
        if part.get('fill')=='url(#cloth)':
            part.set('fill','url(#foreground_arm_cloth)')
        detail.append(part)
    figures.insert(list(figures).index(sleeve)+1,moving)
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
    # Original upper canopy: separate depth plane, counter-sway to the
    # lower branch. Keep the central faces clear in the close shot.
    canopy=load('foreground-olive.svg')
    canopy.set('width',str(view[2])); canopy.set('height',str(view[3]))
    canopy.set('x',str(view[0])); canopy.set('y',str(view[1]))
    # CairoSVG uses xlink for SVG 1.1 references; namespace paint IDs
    # to avoid collisions with the lower olive layer.
    ids={e.get('id'):'upper_'+e.get('id') for e in canopy.iter() if e.get('id')}
    for e in canopy.iter():
        for k,v in list(e.attrib.items()):
            if k=='id': e.set(k,ids[v])
            elif k=='href':
                del e.attrib[k]
                e.set('{http://www.w3.org/1999/xlink}href','#'+ids[v[1:]])
            else:
                for old,new in ids.items():
                    v=v.replace('url(#'+old+')','url(#'+new+')')
                e.set(k,v)
    upper=E.SubElement(scene,tag('g'),opacity='.88',
        transform=f'translate({-view[2]*.018*settle:.3f} 0) rotate({-.9*math.sin((t-3.65)*1.8+.6):.3f} {view[0]} {view[1]})')
    upper.append(canopy)
    # A small fruit-bearing branch adds a nearer, independently moving
    # silhouette at the extreme left. Scale it down to protect the faces.
    twig=load('foreground-olive-branch.svg')
    ids={e.get('id'):'twig_'+e.get('id') for e in twig.iter() if e.get('id')}
    for e in twig.iter():
        for k,v in list(e.attrib.items()):
            if k=='id': e.set(k,ids[v])
            elif k=='href':
                del e.attrib[k]
                e.set('{http://www.w3.org/1999/xlink}href','#'+ids[v[1:]])
            else:
                for old_id,new_id in ids.items():
                    v=v.replace('url(#'+old_id+')','url(#'+new_id+')')
                e.set(k,v)
    twig.set('width',str(view[2]*.52))
    twig.set('height',str(view[3]*.52))
    twig.set('x',str(view[0]-view[2]*.065))
    twig.set('y',str(view[1]-view[3]*.025))
    twig_plane=E.SubElement(scene,tag('g'),opacity='.78',
        transform=f'translate({-view[2]*.035*settle:.3f} 0) rotate({1.8*math.sin(t*2.2+.9):.3f} {view[0]} {view[1]})')
    twig_plane.append(twig)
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
    # Original painted hillside plane replaces procedural terrace symbols.
    # Its transparent artwork belongs behind the house and near olive tree.
    hills=load('reunion-hills-gouache.svg')
    hills.set('width','540'); hills.set('height','960')
    layer=E.Element(tag('g'),transform=f'translate({-3.5*approach:.3f} 0) scale(1.01)',opacity='.85')
    layer.append(hills)
    bg.insert(list(bg).index(group(bg,'midground')),layer)
    # A distant swallow crosses the upper sky, with independently drawn
    # wing poses. Use the actual groups rather than SVG2 href references.
    bird=load('distant-swallow.svg')
    flight=E.SubElement(scene,tag('g'),opacity='.68',
        transform=f'translate({45+82*t:.2f} {185+9*math.sin(t*2.1):.2f}) scale(.115)')
    phase=int(t*12)%4
    pose=('up','level','down','level')[phase]
    for ident in (pose,'body'):
        flight.append(copy.deepcopy(group(bird,ident)))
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
    # Painted contact layer, anchored to each actor in world coordinates.
    # Keep dust separate from the shadow so it can dissipate after landing.
    for idx,(x,lift) in enumerate(((fx,0),(sx,abs(walk)*2))):
        contact=load('reunion-ground-contact.svg')
        ids={e.get('id'):f'contact{idx}_'+e.get('id') for e in contact.iter() if e.get('id')}
        for e in contact.iter():
            for k,v in list(e.attrib.items()):
                if k=='id': e.set(k,ids[v])
                else:
                    for old,new in ids.items():
                        v=v.replace('url(#'+old+')','url(#'+new+')')
                    e.set(k,v)
        group(contact,ids['dust']).set('opacity',f'{(.12 if idx==0 else .65*(1-embrace)):.3f}')
        contact.set('width','108'); contact.set('height','30')
        contact.set('x',f'{x-54:.3f}'); contact.set('y','791')
        contact.set('opacity',f'{1-lift*.07:.3f}')
        scene.append(contact)
    # Painted footfall dust: each impact stays anchored in world space.
    for step in range(5):
        impact=.35+step/1.5
        age=t-impact
        if 0<=age<.65:
            at=smooth((impact-.35)/2.85)
            foot=385-104*at+(-1 if step%2 else 1)*12
            dust=load('reunion-dust-footfall.svg')
            ident=f'footfall_{step}_dust'
            group(dust,'dust').set('id',ident)
            for e in dust.iter():
                if e.get('fill')=='url(#dust)': e.set('fill','url(#'+ident+')')
            fade=(1-age/.65)**2
            group(dust,'ground').set('opacity',str(.35*fade))
            group(dust,'low').set('opacity',str(.8*fade))
            group(dust,'lift').set('opacity',str(fade*smooth(age/.12)))
            group(dust,'lift').set('transform',f'translate({age*9:.2f} {-age*24:.2f})')
            group(dust,'grains').set('opacity',str(.48*fade))
            group(dust,'grains').set('transform',f'translate({age*15:.2f} {-age*32:.2f})')
            dust.set('width','72'); dust.set('height','30')
            dust.set('x',str(foot-36)); dust.set('y','786')
            scene.append(dust)
    father=load('father-reaching-study.svg')
    son=load('son-returning-study.svg')
    # Sample the original cloth in actor coordinates, behind the reaching arm.
    from mantle_sampler import sample_mantle
    mantle=sample_mantle(t)
    mantle.set('width','360'); mantle.set('height','480')
    for e in mantle.iter():
        if e.get('id'): e.set('id','mantle_'+e.get('id'))
        if e.get('fill')=='url(#cloth)': e.set('fill','url(#mantle_cloth)')
    arm=group(father,'reaching-arm')
    torso=next(e for e in father.iter() if arm in list(e))
    drape=E.Element(tag('g'),transform='translate(75 192) scale(.78)')
    drape.append(mantle)
    torso.insert(list(torso).index(arm),drape)
    rotate(father,'reaching-arm',-18*(1-approach)-12*embrace,275,278)
    # Use the original three-quarter expression study as the articulated
    # head, retaining the existing body, neck and shoulder silhouette.
    study=load('father-expression-study-02.svg')
    art=next(e for e in study if e.tag==tag('g'))
    # First three paths are the bust garments and neck; the rig owns those.
    for p in list(art)[:3]:
        art.remove(p)
    # Animate the father's recognition and relief without changing his silhouette.
    # Indices refer to the original portrait after removing its three bust paths.
    portrait=list(art)
    recognition=smooth((t-.35)/.65)
    joy=smooth((t-1.1)/1.5)
    blink=max(0,1-abs(t-.92)/.12,1-abs(t-2.72)/.13)
    closed=max(blink,smooth((t-3.02)/.55))
    portrait[6].set('d',f'M137 {151-5*recognition:.2f} Q155 {140-8*recognition+5*joy:.2f} 173 149 M207 146 Q224 {138-7*recognition+4*joy:.2f} 237 147')
    portrait[7].set('opacity',f'{1-closed:.3f}')
    portrait[8].set('opacity',f'{1-closed:.3f}')
    E.SubElement(art,tag('path'),d='M138 166 Q155 173 174 166 M207 162 Q223 169 237 162',fill='none',stroke='#60483d',opacity=f'{closed:.3f}')
    portrait[4].set('d',f'M152 240 Q181 {251+4*joy:.2f} 218 {238-4*joy:.2f} Q202 {259+4*joy:.2f} 181 258 Q165 254 152 240Z')
    portrait[5].set('d',f'M165 247 Q185 {252+3*joy:.2f} 205 {246-3*joy:.2f} Q190 258 176 254Z')
    # Match the study's chin and crown to the existing head pivot.
    study.set('width','360'); study.set('height','420')
    head=group(father,'head')
    for p in list(head): head.remove(p)
    # Avoid collisions with the body's skin gradient before character()
    # applies its scene-wide prefix.
    for e in study.iter():
        for k,v in list(e.attrib.items()):
            if k=='id': e.set(k,'portrait_'+v)
            else: e.set(k,v.replace('url(#skin)','url(#portrait_skin)').replace('url(#hair)','url(#portrait_hair)'))
    placement=E.SubElement(head,tag('g'),transform='translate(106 51) scale(.61)')
    placement.append(study)
    rotate(father,'head',5*embrace+1.2*breathe,218,242)
    rotate(son,'near-arm',-23*(1-approach)+12*embrace,176,270)
    rotate(son,'far-arm',8*walk,270,275)
    # World-space foot contacts: draw continuous cloth around the IK chain.
    legs=group(son,'legs')
    for shape in list(legs): legs.remove(shape)
    from foot_contact import knee_position, ankle_path
    scale=.55
    # Body transform is kept upright in the walking shot so planted feet
    # remain fixed in scene coordinates. The head and arms carry the lean.
    body_y=810-abs(walk)*2
    def center_at(time):
        return 385-104*smooth((time-.35)/2.85)-7*smooth((time-2.85)/.75)
    for side,offset in enumerate((-25,25)):
        cycle=max(0,(min(t,3.60)-.35)*1.5)+side*.5
        n=math.floor(cycle); phase=cycle-n
        begin=.35+(n-side*.5)/1.5
        finish=begin+1/1.5
        start=(center_at(begin)+offset*scale,810)
        end=(center_at(finish)+offset*scale,810)
        ankle_world=ankle_path(start,end,phase,lift=9)
        # Settle both feet into the final contact before the close-up cut.
        stop=smooth((t-3.15)/.45)
        ankle_world=(ankle_world[0]*(1-stop)+(center_at(3.60)+offset*scale)*stop, ankle_world[1]*(1-stop)+810*stop)
        ax=240+(ankle_world[0]-sx)/scale
        ay=675+(ankle_world[1]-body_y)/scale-17
        hip=(240+offset,495)
        knee=knee_position(hip,(ax,ay),94,94,bend=1)
        kx,ky=knee
        hx,hy=hip
        # Single continuous silhouette avoids seams at the bent knee.
        E.SubElement(legs,tag('path'),fill='#88745c',
            d=f'M{hx-22} {hy} Q{kx-24} {ky-12} {kx-20} {ky} L{ax-16} {ay} Q{ax} {ay+8} {ax+17} {ay} L{kx+20} {ky} Q{kx+24} {ky-12} {hx+22} {hy} Z')
        E.SubElement(legs,tag('path'),fill='none',stroke='#b09a79',
            d=f'M{hx-9} {hy+25} Q{kx-10} {ky} {ax-7} {ay-8}')
        E.SubElement(legs,tag('path'),fill='#74513c',
            d=f'M{ax-15} {ay-4} Q{ax-23} {ay+8} {ax-40} {ay+12} Q{ax-46} {ay+17} {ax-28} {ay+17} L{ax+15} {ay+17} Q{ax+22} {ay+13} {ax+16} {ay-4} Z')
    # The trailing hem responds to the alternating stride and settles at contact.
    # Keep this detail inside the actor's local coordinate system.
    hem=E.SubElement(legs,tag('g'),opacity='.8')
    flutter=walk*5*(1-embrace)
    E.SubElement(hem,tag('path'),fill='none',stroke='#62594b',
        d=f'M207 510 Q240 {519+flutter:.2f} 273 510',
        **{'stroke-width':'2','stroke-linecap':'round'})
    E.SubElement(hem,tag('path'),fill='none',stroke='#b4a083',
        d=f'M209 514 Q240 {523+flutter:.2f} 271 514',
        **{'stroke-width':'1.3','stroke-linecap':'round'})
    # Original portrait faces right; mirror it toward the father.
    head=group(son,'head')
    study=load('son-expression-study.svg')
    art=next(e for e in study if e.tag==tag('g'))
    parts=list(art)
    # Keep only the head, excluding the bust, neck and collar.
    for i in (0,1,14,15):
        art.remove(parts[i])
    # Preserve the existing three-quarter head silhouette while animating
    # the emotional beats from the expression continuity sheet.
    surprise=smooth((t-.65)/.65)*(1-smooth((t-1.85)/.65))
    relief=smooth((t-2.55)/.85)
    # Interpolate quadratic control points instead of swapping whole heads.
    brow=parts[7]
    brow.set('d',f'M93 {112-3*surprise:.2f} Q107 {102-8*surprise+3*relief:.2f} 122 {108-3*surprise:.2f} M151 {107-4*surprise:.2f} Q163 {101-7*surprise+3*relief:.2f} 173 {109-3*surprise:.2f}')
    mouth=parts[12]
    mouth.set('d',f'M131 {175-3*relief:.2f} Q143 {168-3*surprise+8*relief:.2f} 155 {171+3*relief:.2f} Q163 {170-2*surprise:.2f} 169 {174-4*relief:.2f} Q151 {182+4*surprise+2*relief:.2f} 131 {175-3*relief:.2f}Z')
    # A restrained tear catches the light during the approach, then fades.
    tear=smooth((t-.25)/.8)*(1-smooth((t-2.4)/.8))
    E.SubElement(art,tag('path'),d='M101 135 Q97 144 100 149 Q105 146 101 135Z',fill='#e4d9c3',stroke='none',opacity=f'{.65*tear:.3f}')
    blink=max(0,1-abs(t-1.15)/.105)
    closed=max(blink,smooth((t-3.05)/.48))
    for p in parts[8:11]:
        p.set('opacity',f'{1-closed:.3f}')
    E.SubElement(art,tag('path'),d='M94 126 Q108 131 122 126 M150 124 Q161 129 172 124',fill='none',stroke='#634333',opacity=f'{closed:.3f}')
    for e in study.iter():
        for k,v in list(e.attrib.items()):
            if k=='id': e.set(k,'son_portrait_'+v)
            else: e.set(k,v.replace('url(#skin)','url(#son_portrait_skin)').replace('url(#cloth)','url(#son_portrait_cloth)'))
    study.set('width','240'); study.set('height','300')
    for p in list(head): head.remove(p)
    # Crown y=24 maps to 65; chin y=207 maps to 233.
    placement=E.SubElement(head,tag('g'),transform='translate(322 43) scale(-.92 .92)')
    placement.append(study)
    rotate(son,'head',-10*embrace+1.5*breathe,220,245)
    character(scene,father,fx,810-2*breathe,.58,-3*embrace,'f_')
    character(scene,son,sx,body_y,.55,0,'s_')
    fg.set('transform',f'translate({-5*approach} 0) scale(1.015)')
    scene.append(fg)
    # Near-plane olive, independent of the painted background. Keep the
    # trunk outside the actors' silhouettes and let the canopy frame the sky.
    olive=E.parse(ROOT/'art'/'olive-grove-painted-overlay.svg').getroot()
    olive.set('width','540'); olive.set('height','960')
    near=E.SubElement(scene,tag('g'),transform=f'translate({-14-12*approach:.3f} {-2*approach:.3f}) scale(1.025)')
    near.append(olive)
    # Dry grasses on the nearest depth plane. Their base stays below the
    # frame; the stems bend independently around their own root positions.
    grasses=load('reunion-foreground-grasses.svg')
    grasses.set('width','540'); grasses.set('height','960')
    for i,stem in enumerate(e for e in grasses.iter() if e.tag==tag('g') and e.get('stroke')):
        first=next(iter(stem),None)
        if first is None: continue
        root=first.get('d','').split()
        if len(root)<2 or not root[0].startswith('M'): continue
        x=float(root[0][1:]); y=float(root[1])
        bend=1.8*math.sin(t*2.1+i*.31)+.7*math.sin(t*3.7+i*.17)
        stem.set('transform',f'rotate({bend:.3f} {x} {y})')
    plane=E.SubElement(scene,tag('g'),transform=f'translate({-8*approach:.3f} 0) scale(1.025)')
    plane.append(grasses)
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
