import bpy, math, sys, os
from mathutils import Vector
from math import sin, pi
from random import Random
# Original stylized 3D animation, Luke 15. Each shot is timed by its narration.
args=sys.argv[sys.argv.index("--")+1:]
idx=int(args[0]); seconds=float(args[1]); out=args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='BLENDER_EEVEE'
if hasattr(s, 'eevee') and hasattr(s.eevee, 'taa_render_samples'): s.eevee.taa_render_samples=12
s.render.resolution_x=720; s.render.resolution_y=1280; s.render.resolution_percentage=100
s.render.fps=24; s.frame_start=1; s.frame_end=max(2,round(seconds*24))
s.render.image_settings.file_format='PNG'; s.render.filepath=out+'/frame_'
s.world=bpy.data.worlds.new('Desert sky'); s.world.color=(.3,.25,.2)
s.view_settings.view_transform='Standard'
# Use the vendored MIT normal-based cel shader when compatible. The fallback
# implements a small, original Eevee toon shader for older Blender runners.
import importlib.util
toon_group=None
try:
 vendor=os.path.join(os.path.dirname(os.path.abspath(__file__)),'vendor','anime-cel-render')
 spec=importlib.util.spec_from_file_location('vendored_cel',os.path.join(vendor,'build_toon.py'))
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 toon_group=mod.build_group(mod.load_spec(os.path.join(vendor,'cel_toon_spec.json')))
 if not isinstance(toon_group,bpy.types.NodeTree):
  toon_group=bpy.data.node_groups.get(mod.DEFAULT_GROUP_NAME)
 if toon_group is None:raise RuntimeError('missing toon group')
 print('V5_VENDOR_GROUP_READY',flush=True)
except Exception as err:
 print('V5_VENDOR_INCOMPATIBLE:',repr(err),flush=True);toon_group=None
s.world.use_nodes=True
wn=s.world.node_tree.nodes.get('Background')
wn.inputs['Color'].default_value=((.52,.69,.78,1) if idx in (2,3) else (.48,.72,.87,1))
wn.inputs['Strength'].default_value=0.8

def mat(name,c,rough=.8):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
 nt=m.node_tree;nt.nodes.clear();n=nt.nodes;l=nt.links
 out=n.new('ShaderNodeOutputMaterial')
 # Art-directed palette: cool shadows, warm paper-like highlights.
 if toon_group is not None and name in ('skin','teal wool','ochre wool','dusty linen','linen','wood','hair','gray beard'):
  try:
   g=n.new('ShaderNodeGroup');g.node_tree=toon_group
   g.inputs['MColor'].default_value=(*c,1)
   if g.inputs.get('Alpha'):g.inputs['Alpha'].default_value=1
   if g.inputs.get('Base Alpha'):g.inputs['Base Alpha'].default_value=1
   l.new(g.outputs['MOutput'],out.inputs['Surface'])
   return m
  except Exception as err:
   print('V5_MATERIAL_FALLBACK',name,repr(err));nt.nodes.clear();out=n.new('ShaderNodeOutputMaterial')
 dif=n.new('ShaderNodeBsdfDiffuse');dif.inputs['Color'].default_value=(.8,.8,.8,1)
 rgb=n.new('ShaderNodeShaderToRGB');l.new(dif.outputs[0],rgb.inputs[0])
 ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='CONSTANT'
 # Three painted color bands. Keep faces luminous enough for small-screen viewing.
 dark=tuple(max(.0,min(1,v*k+off)) for v,k,off in zip(c,(.60,.70,.88),(.018,.028,.055)))
 mid=tuple(max(.0,min(1,v*.95+.018)) for v in c)
 high=tuple(min(1,v*1.20+.08) for v in c)
 r=ramp.color_ramp;r.elements[0].position=0.0;r.elements[0].color=(*dark,1)
 r.elements[1].position=.57;r.elements[1].color=(*high,1)
 r.elements.new(.29).color=(*mid,1)
 l.new(rgb.outputs['Color'],ramp.inputs['Fac'])
 em=n.new('ShaderNodeEmission');l.new(ramp.outputs['Color'],em.inputs['Color']);l.new(em.outputs[0],out.inputs['Surface'])
 return m
sand=mat('sand',(.34,.40,.16) if idx!=3 else (.29,.26,.18)); road=mat('path',(.78,.59,.37)); stone=mat('limestone',(.87,.70,.47)); wood=mat('wood',(.25,.13,.075)); leaf=mat('olive',(.18,.35,.12)); skin=mat('skin',(.73,.43,.25)); hair=mat('hair',(.10,.055,.038)); grey=mat('gray beard',(.69,.66,.58)); eye=mat('eyes',(.025,.018,.014)); white=mat('linen',(.86,.79,.62)); teal=mat('teal wool',(.11,.34,.39)); rust=mat('ochre wool',(.60,.28,.12)); rag=mat('dusty linen',(.35,.33,.23)); gold=mat('gold',(.86,.54,.14),.3); pigmat=mat('pig',(.65,.38,.32))
hill_far=mat('distant blue hills',(.24,.40,.45));hill_near=mat('sage hills',(.27,.40,.25))
grass_a=mat('grass olive',(.30,.46,.16));grass_b=mat('grass golden',(.58,.58,.22))
roofmat=mat('terracotta roof',(.54,.24,.13));cloudmat=mat('clouds',(.88,.91,.88))

sclera=mat('warm ivory eyes',(.92,.87,.75),.5)
iris=mat('warm brown iris',(.19,.085,.036),.4)
cheek=mat('inner ear',(.38,.14,.09))
lip=mat('natural lips',(.39,.15,.105))
shadow=mat('mouth and nostrils',(.075,.028,.018))
def objmat(o,m):
 o.data.materials.append(m);return o
def ell(name,loc,scale,m,parent=None):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=loc);o=bpy.context.object;o.name=name;o.scale=scale
 for p in o.data.polygons:p.use_smooth=True
 objmat(o,m)
 if parent:o.parent=parent;o.location=loc
 return o
def cube(name,loc,scale,m,bevel=.06):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);objmat(o,m)
 if bevel:
  mod=o.modifiers.new('soft edges','BEVEL');mod.width=bevel;mod.segments=3
 return o
def empty(name,loc,parent=None):
 o=bpy.data.objects.new(name,None);s.collection.objects.link(o);o.parent=parent;o.location=loc;return o
def tunic(parent,material):
 # Single tapered garment, rather than two stacked ellipsoids.
 rings=[(.43,.33,.22),(.51,.34,.22),(.83,.28,.18),(1.08,.23,.16),(1.36,.29,.18),(1.52,.32,.17),(1.59,.16,.12)]
 verts=[];faces=[];N=40
 for z,rx,ry in rings:
  for k in range(N):
   a=2*pi*k/N;fold=1+.045*sin(7*a)+.025*sin(11*a)
   verts.append((rx*fold*math.cos(a),ry*fold*math.sin(a),z))
 for j in range(len(rings)-1):
  for k in range(N):faces.append((j*N+k,j*N+(k+1)%N,(j+1)*N+(k+1)%N,(j+1)*N+k))
 faces.extend([tuple(range(N-1,-1,-1)),tuple((len(rings)-1)*N+k for k in range(N))])
 me=bpy.data.meshes.new('woven robe');me.from_pydata(verts,[],faces);me.update()
 o=bpy.data.objects.new('tunic with folds',me);s.collection.objects.link(o);o.parent=parent;objmat(o,material)
 for p in me.polygons:p.use_smooth=True
 sub=o.modifiers.new('soft textile folds','SUBSURF');sub.levels=1;sub.render_levels=1
 return o
def person(name,x,y,robe,old=False):
 root=empty(name,(x,y,0))
 body=tunic(root,robe)
 ell('belt',(0,0,1.08),(.255,.184,.045),wood,root)
 # Layered mantle creates a more recognizable period silhouette.
 for side in [-1,1]:
  sh=ell('mantle fold',(side*.20,-.066,1.43),(.15,.14,.22),white if old else robe,root)
  sh.rotation_euler.y=side*.28
 ell('neck',(0,0,1.67),(.105,.1,.13),skin,root)
 head=empty('head',(0,0,1.89),root)
 # Faces face the camera along local -Y. Features sit outside the skin mesh.
 complexion=skin
 ell('face',(0,-.014,0),(.225,.19,.28),complexion,head)
 ell('hair',(0,.055,.12),(.232,.18,.20),grey if old else hair,head)
 # Sculpted swept locks, avoiding the helmet-like silhouette.
 for k in range(7):
  a=(k-3)*.055
  lock=ell('swept hair lock',(a,-.105,.185-.19*abs(a)),(.065,.085,.10),grey if old else hair,head)
  lock.rotation_euler.y=-.38+.16*k

 ell('forehead',(0,-.065,.055),(.195,.135,.195),complexion,head)
 ell('jaw',(0,-.018,-.115),(.175,.163,.145),complexion,head)
 for side in [-1,1]:
  ell('ear',(side*.22,-.004,-.018),(.046,.042,.075),complexion,head)
  ell('inner ear',(side*.242,-.025,-.018),(.017,.018,.039),cheek,head)
  ell('cheek',(side*.127,-.166,-.071),(.083,.052,.063),complexion,head)
  # White sclera, dark iris, pupil and catchlight are separate geometry.
  ell('eye socket',(side*.082,-.201,.029),(.055,.028,.039),complexion,head)
  ell('eye white',(side*.082,-.222,.027),(.052,.024,.034),sclera,head)
  ell('iris',(side*.082,-.245,.027),(.026,.008,.028),iris,head)
  ell('pupil',(side*.082,-.252,.027),(.012,.004,.014),eye,head)
  ell('catchlight',(side*.082-.007,-.256,.035),(.006,.002,.006),sclera,head)
  ell('upper lid',(side*.082,-.221,.052),(.048,.014,.009),complexion,head)
  b=ell('brow',(side*.082,-.218,.083),(.053,.016,.013),grey if old else hair,head)
  b.rotation_euler.y=side*.08
  if old:
   ell('temple hair',(side*.181,.006,.087),(.048,.095,.13),grey,head)
 ell('nose bridge',(0,-.195,.005),(.034,.046,.077),complexion,head)
 ell('nose tip',(0,-.232,-.050),(.047,.043,.035),complexion,head)
 for side in [-1,1]:
  ell('nostril',(side*.023,-.253,-.067),(.013,.005,.007),shadow,head)
 if old:
  ell('beard',(0,-.064,-.181),(.171,.150,.153),grey,head)
  for side in [-1,1]:ell('moustache',(side*.047,-.195,-.092),(.060,.027,.026),grey,head)
 else:
  ell('short beard',(0,-.040,-.195),(.145,.133,.089),hair,head)
 # A visible lip line in front of the beard and skin.
 ell('lower lip',(0,-.220,-.137),(.060,.018,.014),lip,head)
 ell('mouth',(0,-.237,-.124),(.055,.009,.009),shadow,head)
 for side in [-1,1]:
  ell('mouth corner',(side*.053,-.228,-.124),(.012,.009,.012),lip,head)
 arms=[];legs=[]
 for side in [-1,1]:
  a=empty('shoulder',(side*.34,0,1.52),root);ell('sleeve',(0,0,-.20),(.125,.13,.25),robe,a)
  e=empty('elbow',(0,0,-.39),a);ell('forearm',(0,0,-.15),(.077,.077,.18),skin,e);ell('hand',(0,0,-.32),(.09,.07,.10),skin,e)
  arms.append((a,e))
  l=empty('hip',(side*.15,0,.61),root);ell('leg',(0,0,-.22),(.105,.105,.28),rag,l);ell('sandal',(0,-.07,-.47),(.13,.18,.07),wood,l);legs.append(l)
 return root,head,arms,legs
def pose(p,frame,loc,yaw=0,walk=0,phase=0,reach=0,bow=0):
 root,head,arms,legs=p;root.location=loc;root.rotation_euler.z=yaw;head.rotation_euler.x=bow
 # Eyebrows and mouth tell the emotional arc without exaggerated faces.
 sorrow=0.75 if idx in (2,3,4) and root.name=='son' else 0.0
 relief=0.65 if idx in (5,6,7) else 0.0
 for feature in head.children:
  if feature.name.startswith('brow'):
   side=1 if feature.location.x>0 else -1
   feature.rotation_euler.y=side*(.08+.26*sorrow-.12*relief)
   feature.location.z=.083+.012*sorrow+.006*sin(phase)
   feature.keyframe_insert('rotation_euler',frame=frame)
   feature.keyframe_insert('location',frame=frame)
  elif feature.name.startswith('mouth') and not feature.name.startswith('mouth corner'):
   feature.scale.z=.009*(1+.7*relief)
   feature.keyframe_insert('scale',frame=frame)
 for j,(a,e) in enumerate(arms):
  side=(-1,1)[j];a.rotation_euler=(walk*.5*sin(phase+pi*j)-reach*.95,side*(-.12-reach*.55),0);e.rotation_euler.x=-.12-reach*.38
  for o in (a,e):o.keyframe_insert('rotation_euler',frame=frame)
 for j,l in enumerate(legs):
  l.rotation_euler.x=walk*.68*sin(phase+pi*j);l.keyframe_insert('rotation_euler',frame=frame)
 root.keyframe_insert('location',frame=frame);root.keyframe_insert('rotation_euler',frame=frame);head.keyframe_insert('rotation_euler',frame=frame)
def house():
 cube('house',(0,4,1.1),(5,2.2,2.2),stone)
 cube('roof',(0,4,2.3),(5.4,2.5,.22),roofmat)
 for k in range(13):
  cube('roof tile',(k*.40-2.4,2.80,2.36),(.35,.27,.10),roofmat,.035)
 for j in range(4):
  for k in range(10):
   x=k*.49-2.2+(j%2)*.12
   if abs(x)>.66 and abs(x-1.7)>.39 and abs(x+1.7)>.39:
    cube('stone course',(x,2.886,.25+j*.43),(.44,.075,.37),stone,.025)
 cube('door',(0,2.84,.88),(.94,.14,1.76),wood)
 for x in [-1.7,1.7]:cube('window',(x,2.83,1.48),(.65,.1,.65),wood)
 for x in [-2.5,2.5]:
  cube('column',(x,2.5,1.2),(.26,.26,2.4),stone)
def tree(x,y):
 cube('trunk',(x,y,.95),(.22,.24,1.9),wood)
 for i in range(5):ell('olive crown',(x+.35*sin(i*1.4),y+.38*math.cos(i*1.4),2.05+.25*sin(i)),(.65,.52,.55),leaf)
def pig(x,y):
 p=empty('pig',(x,y,0));ell('body',(0,0,.35),(.34,.23,.23),pigmat,p);ell('head',(0,-.28,.33),(.19,.17,.17),pigmat,p);ell('snout',(0,-.42,.30),(.11,.09,.075),pigmat,p)
 for a in [-.18,.18]:
  for b in [-.13,.13]:ell('leg',(a,b,.14),(.06,.06,.15),pigmat,p)
 return p
cube('ground',(0,0,-.16),(100,100,.3),sand);cube('road',(0,0,.003),(2.3,30,.018),road,.005)
rng=Random(15)
for i in range(18):
 x=rng.uniform(-21,21);y=rng.uniform(12,24)
 ell('distant hill',(x,y,-.9),(rng.uniform(3,7),4,rng.uniform(2.0,4.7)),hill_far if i%2 else hill_near)
# Batched hand-painted grass clumps: one mesh, no per-blade objects.
verts=[];faces=[]
for i in range(650 if idx!=3 else 150):
 x=rng.choice([-1,1])*rng.uniform(1.22,9);y=rng.uniform(-3,12)
 for j in range(3):
  dx=rng.uniform(-.10,.10);z=rng.uniform(.08,.29);k=len(verts)
  verts.extend([(x+dx-.022,y,0),(x+dx+.022,y,0),(x+dx+rng.uniform(-.08,.08),y+.015,z)])
  faces.append((k,k+1,k+2))
me=bpy.data.meshes.new('brush grass');me.from_pydata(verts,[],faces);me.update()
o=bpy.data.objects.new('meadow brush strokes',me);s.collection.objects.link(o);objmat(o,grass_a);o.data.materials.append(grass_b)
for p in me.polygons:p.material_index=int(rng.random()>.79)
# Layered shrubs frame the path and give foreground/midground depth.
for i in range(32):
 x=rng.choice([-1,1])*rng.uniform(1.7,7);y=rng.uniform(-1.0,9)
 ell('wild shrub',(x,y,.14),(rng.uniform(.16,.42),.25,rng.uniform(.15,.35)),leaf if i%3 else grass_b)
for i in range(9):
 x=rng.uniform(-14,14);y=25;z=rng.uniform(5,8)
 ell('painted cloud',(x,y,z),(rng.uniform(1.4,2.8),.5,rng.uniform(.22,.55)),cloudmat)

for i in range(28):
 x=rng.choice([-1,1])*rng.uniform(1.4,7);y=rng.uniform(-4,8);ell('pebble',(x,y,.045),(.13,.10,.055),stone)
if idx in (0,1,5,6,7):house();tree(-3,3);tree(3.4,4)
if idx in (2,4):tree(-2.5,3.3);tree(3,4.4)
if idx==3:
 for x in [-2,-1,0,1,2]:cube('fence post',(x,2,.5),(.13,.13,1),wood)
 for z in [.35,.75]:cube('fence rail',(0,2,z),(4.4,.1,.12),wood)
 pigs=[pig(-1.3,.65),pig(1.15,.8),pig(.8,1.6)]
if idx==0:
 father=person('father',-.9,.5,rust,True);son=person('son',0,-.15,teal);brother=person('brother',.95,.5,white)
elif idx==1:
 father=person('father',-.9,.35,rust,True);son=person('son',.6,-.1,teal);bag=ell('purse',(.28,-.34,1.15),(.17,.11,.20),gold)
elif idx in (2,3,4):
 son=person('son',0,0,teal if idx==2 else rag)
 if idx==2:
  coins=[ell('coin',(-.5+i*.22,-.8,.06),(.09,.09,.026),gold) for i in range(5)]
else:
 father=person('father',-1.3,.2,rust,True);son=person('son',1.3,-.12,rag)
def light(name,loc,energy,color,size):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=energy;o.data.color=color;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
light('warm key',(-4,-5,7),1700,(1,.72,.46),5);light('sky fill',(5,-1,6),950,(.65,.78,1),6);light('sun rim',(0,5,6),1800,(1,.68,.38),4)
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.lens=44
for frame in range(1,s.frame_end+2,3):
 u=min(1,(frame-1)/max(1,s.frame_end-1));t=(frame-1)/24;e=u*u*(3-2*u)
 if idx==0:
  pose(father,frame,(-.9,.5,0),.20,reach=.14);pose(son,frame,(0,-.15,0),-.1,bow=.05*sin(t));pose(brother,frame,(.95,.5,0),-.15)
 elif idx==1:
  v=max(0,(u-.36)/.64);v=v*v*(3-2*v);pose(father,frame,(-.9,.35,0),.5,reach=.4*(1-v));pose(son,frame,(.6+.35*v,-.1-1.4*v,.04*abs(sin(t*8))*v),-.15,walk=min(1,v*5),phase=t*8);bag.location=(.28+.5*v,-.34-1.4*v,1.15);bag.keyframe_insert('location',frame=frame)
 elif idx==2:
  pose(son,frame,(0,0,0),-.15,bow=.25*e,reach=.25*(1-e))
  for i,c in enumerate(coins):
   c.scale.z=max(.001,.026*(1-min(1,max(0,e*5-i))));c.keyframe_insert('scale',frame=frame)
 elif idx==3:
  pose(son,frame,(0,-.2,0),-.1,bow=.35,reach=.1)
  for k,p in enumerate(pigs):p.rotation_euler.z=.2*sin(t+k);p.keyframe_insert('rotation_euler',frame=frame)
 elif idx==4:
  v=max(0,(u-.25)/.75);pose(son,frame,(-.45+.6*v,.6-1.3*v,.035*abs(sin(t*8))*v),-.1,walk=min(1,v*6),phase=t*8,bow=.35*(1-v))
 elif idx==5:
  pose(father,frame,(-1.3+.95*e,.2,.05*abs(sin(t*9))*(1-e)),1.25,walk=1-e,phase=t*9,reach=e)
  pose(son,frame,(1.3-.95*e,-.12,0),-1.25,reach=.7*e)
 else:
  pose(father,frame,(-.34,.12,0),1.05,reach=.9,bow=.08)
  pose(son,frame,(.34,-.08,0),-1.05,reach=.9,bow=.12)
 distance=(6.25-.48*e) if idx in (2,4) else ((7.2-.65*e) if idx not in (6,7) else (5.25+.25*e if idx==7 else 5.8-.6*e))
 cam.location=(1.0-.75*e,-distance,2.7+.18*e);cam.rotation_euler=(Vector((0,.2,1.15))-cam.location).to_track_quat('-Z','Y').to_euler();cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
# Fine contours distinguish faces and garments without outlining each grass blade.
try:
 s.render.use_freestyle=True
 s.render.line_thickness=.75
 vl=bpy.context.view_layer
 ls=vl.freestyle_settings.linesets[0]
 ls.linestyle.color=(.15,.095,.075);ls.linestyle.thickness=.8
 ls.select_by_collection=True
 coll=bpy.data.collections.new('V5 ink characters');s.collection.children.link(coll)
 for o in list(bpy.data.objects):
  if o.type!='MESH':continue
  parent=o.parent
  while parent and parent.parent:parent=parent.parent
  if parent and parent.name in ('father','son','brother','pig'):
   if o.name.startswith(('iris','pupil','catchlight','nostril','upper lid','brow','mouth','lower lip','inner ear')):continue
   coll.objects.link(o)
 ls.collection=coll
except Exception as err:
 print('V5_CONTOUR_OPTIONAL:',repr(err));s.render.use_freestyle=False
os.makedirs(out,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out+'/scene.blend'))
bpy.ops.render.render(animation=True)
