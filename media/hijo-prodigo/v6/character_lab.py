"""V6 character lab. Real CC0 MakeHuman topology; no primitive cheeks or face.
Produces clothed busts from a continuous anatomical surface. Preview only,
not a rigged animation. Assets verified by workflow before this script runs.
"""
import bpy, math, gzip, json, sys, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
from math import exp, sin, cos, pi
args=sys.argv[sys.argv.index("--")+1:]
assets=Path(args[0]).resolve(); output=Path(args[1]).resolve(); output.mkdir(parents=True,exist_ok=True)
raw=[]; faces={}; group=None
for line in (assets/'base.obj').read_text().splitlines():
 if line.startswith('v '):raw.append(Vector(tuple(map(float,line.split()[1:4]))))
 elif line.startswith('g '):group=line.split()[1];faces.setdefault(group,[])
 elif line.startswith('f ') and group:
  faces[group].append(tuple(int(a.split('/')[0])-1 for a in line.split()[1:]))
assert len(raw)==19158 and len(faces['body'])>10000
def blend_shape(old):
 coords=[v.copy() for v in raw]
 # Use the original age and adult male anatomical shape offsets, blended
 # across the available generic macro templates for distinct fictional faces.
 for name,w in [('caucasian-male-'+('old' if old else 'young'),.72),('asian-male-'+('old' if old else 'young'),.28)]:
  with gzip.open(assets/(name+'.target.gz'),'rt') as f:
   for line in f:
    a=line.split()
    if len(a)!=4 or a[0].startswith('#'):continue
    i=int(a[0]);coords[i]+=Vector(tuple(float(x)*w for x in a[1:]))
 # Art-directed proportions only, deliberately modest. Preserve topology.
 # Head enlargement is gradual through the neck, never a separate sphere.
 floor=min(v.y for v in coords[:13380]);factor=1.82/(max(v.y for v in coords[:13380])-floor)
 def transform(v):
  w=max(0,min(1,(v.y-5.75)/.9));w=w*w*(3-2*w)
  v=v.copy()
  v.x*=1+.10*w
  # Enlarge the eye region smoothly, retaining the original eyelid topology.
  ex=abs(v.x)-.31; ey=v.y-7.29
  e=exp(-((ex/.34)**2+(ey/.27)**2))*max(0,min(1,(v.z-.65)/.45))
  v.x+=math.copysign(ex*.13*e,v.x) if ex>=0 else -math.copysign(abs(ex)*.13*e,v.x)
  v.y+=ey*.65*e
  v.z=.25+(v.z-.25)*(1+.04*w)
  v.y=5.75+(v.y-5.75)*(1+.045*w) if v.y>5.75 else v.y
  return Vector((v.x*factor,-v.z*factor,(v.y-floor)*factor))
 return [transform(v) for v in coords],factor
def setup():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 s=bpy.context.scene;s.render.engine='BLENDER_EEVEE'
 if hasattr(s,'eevee') and hasattr(s.eevee,'taa_render_samples'):s.eevee.taa_render_samples=32
 s.render.resolution_x=720;s.render.resolution_y=900;s.render.resolution_percentage=100
 s.render.image_settings.file_format='PNG';s.world=bpy.data.worlds.new('warm studio');s.world.use_nodes=True
 s.world.node_tree.nodes['Background'].inputs[0].default_value=(.23,.31,.37,1)
 s.world.node_tree.nodes['Background'].inputs[1].default_value=.6
 s.view_settings.view_transform='Standard'
 return s
def toon(name,col,attribute=None):
 m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
 t=m.node_tree;t.nodes.clear();n=t.nodes;l=t.links
 d=n.new('ShaderNodeBsdfDiffuse');d.inputs['Color'].default_value=(.72,.72,.72,1)
 r=n.new('ShaderNodeShaderToRGB');l.new(d.outputs[0],r.inputs[0])
 ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='EASE'
 ramp.color_ramp.elements[0].position=.08;ramp.color_ramp.elements[0].color=(.30,.32,.43,1)
 ramp.color_ramp.elements[1].position=.85;ramp.color_ramp.elements[1].color=(1,1,.94,1)
 ramp.color_ramp.elements.new(.48).color=(.66,.69,.77,1)
 l.new(r.outputs['Color'],ramp.inputs['Fac'])
 mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
 mix.inputs[1].default_value=(*col,1)
 if attribute:
  vc=n.new('ShaderNodeVertexColor');vc.layer_name=attribute;l.new(vc.outputs['Color'],mix.inputs[1])
 l.new(ramp.outputs['Color'],mix.inputs[2])
 em=n.new('ShaderNodeEmission');l.new(mix.outputs[0],em.inputs[0])
 out=n.new('ShaderNodeOutputMaterial');l.new(em.outputs[0],out.inputs['Surface'])
 return m
def mesh_from(name,coords,polys,material,levels=1):
 ids=sorted(set(i for f in polys for i in f));mapping={i:k for k,i in enumerate(ids)}
 me=bpy.data.meshes.new(name);me.from_pydata([coords[i] for i in ids],[],[tuple(mapping[i] for i in f) for f in polys]);me.update()
 o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);me.materials.append(material)
 for p in me.polygons:p.use_smooth=True
 if levels:
  sub=o.modifiers.new('continuous smooth surface','SUBSURF');sub.levels=levels;sub.render_levels=levels
 return o,ids
def surface_curve(name,points,radius,mat):
 cr=bpy.data.curves.new(name,'CURVE');cr.dimensions='3D';cr.resolution_u=16;cr.bevel_depth=radius;cr.bevel_resolution=3
 sp=cr.splines.new('BEZIER');sp.bezier_points.add(len(points)-1)
 for p,co in zip(sp.bezier_points,points):
  p.co=co;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
 o=bpy.data.objects.new(name,cr);bpy.context.scene.collection.objects.link(o);cr.materials.append(mat)
 return o
def ell(name,loc,scale,mat):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,location=loc)
 o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(mat)
 for p in o.data.polygons:p.use_smooth=True
 return o
def area(name,loc,target,power,color,size):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.color=color;o.data.shape='DISK';o.data.size=size
 o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def create_character(old):
 coords,k=blend_shape(old)
 sk=(.58,.32,.19) if old else (.68,.40,.25)
 hair_col=(.24,.23,.20) if old else (.055,.030,.022)
 skin=toon('Skin - continuous anatomical surface',sk,'face_color')
 robe=toon('Woven linen',(.49,.22,.085) if old else (.105,.31,.32))
 mantle=toon('Mantle',(.64,.52,.32) if old else (.26,.41,.40))
 hair=toon('Hair',hair_col)
 brow=toon('Brows',tuple(v*.70 for v in hair_col))
 ivory=toon('Eye ivory',(.78,.74,.63));iris=toon('Iris',(.15,.071,.025));pupil=toon('Pupil',(.013,.009,.007))
 catch=toon('Catchlight',(.95,.95,.91))
 # Full original anatomical geometry is read; display a dressed upper torso
 # for close-up evaluation. No unconnected pieces for cheeks, nose or jaw.
 upper=[f for f in faces['body'] if min(raw[i].y for i in f)>3.45]
 body,ids=mesh_from('MakeHuman continuous head and shoulders',coords,upper,skin,2)
 body.data.materials.append(robe);body.data.materials.append(mantle)
 col=body.data.color_attributes.new(name='face_color',type='FLOAT_COLOR',domain='POINT')
 for j,i in enumerate(ids):
  x,y,z=raw[i]
  # Soft, painted lip tint only; this follows actual lip anatomy.
  lip=exp(-((x/.30)**4+((y-6.71)/.095)**2))*max(0,min(1,(z-1.30)/.18))
  beard=0
  if old:
   # Integrated pigment on the same mesh, no added cheek or chin spheres.
   chin=max(0,min(1,(6.88-y)/.24))*max(0,min(1,(z-.27)/.58))*max(0,min(1,(y-6.08)/.20))
   side=max(0,min(1,(abs(x)-.47)/.16))*max(0,min(1,(7.18-y)/.3))*max(0,min(1,(y-6.35)/.22))*max(0,min(1,(z-.05)/.4))
   beard=max(chin,side)*.48
  tint=tuple(sk[q]*(1-beard)+hair_col[q]*beard for q in range(3))
  lipcol=(.35,.13,.095)
  tint=tuple(tint[q]*(1-lip*.45)+lipcol[q]*lip*.45 for q in range(3))
  col.data[j].color=(*tint,1)
 for poly in body.data.polygons:
  rr=[raw[ids[v]] for v in poly.vertices];x=sum(v.x for v in rr)/len(rr);y=sum(v.y for v in rr)/len(rr);z=sum(v.z for v in rr)/len(rr)
  # V-neck robe around anatomical shoulders. Leave neck skin visible.
  cutoff=5.70-.42*max(0,1-abs(x)/.68) if z>0 else 5.73
  if y<cutoff+.16:poly.material_index=1
 # Replace material-only neckline with a fitted cloth shell sampled from the torso.
 bpy.context.view_layer.update()
 torso=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
 collar=toon('Collar linen',(.33,.12,.045) if old else (.055,.19,.20))
 verts=[];fs=[];N=96
 for j in range(5):
  u=j/4
  for i in range(N):
   a=2*pi*i/N;front=max(0,-sin(a))
   z=1.52-.055*front-.042*u
   direction=Vector((cos(a),sin(a),0))
   origin=Vector((0,-.025,z))+direction*.35
   hit,normal,_,_=torso.ray_cast(origin,-direction,.35)
   if hit is None:hit=Vector((0,-.025,z))+direction*.075
   verts.append(hit+direction*(.003+.002*sin(pi*u)))
 for j in range(4):
  for i in range(N):
   n=(i+1)%N;fs.append((j*N+i,j*N+n,(j+1)*N+n,(j+1)*N+i))
 mesh_from('Fitted cloth neckline',verts,fs,collar,1)
 # Scalp cap made from a continuous subset of the same head surface.
 scalp=[]
 for f in faces['body']:
  avg=sum((raw[i] for i in f),Vector())/len(f)
  threshold=7.80 if avg.z>.72 else (7.20 if avg.z<.20 else 7.48)
  if avg.y>threshold and all(raw[i].y>6.95 for i in f):scalp.append(f)
 scalp_coords=[v.copy() for v in coords]
 center=sum((coords[i] for i in range(13380) if raw[i].y>7.1),Vector())/sum(1 for i in range(13380) if raw[i].y>7.1)
 for i in set(j for f in scalp for j in f):
  n=(coords[i]-center).normalized()
  # One coherent surface with subdued volume.
  scalp_coords[i]=coords[i]+n*(.008+(.027 if not old else .015)*max(0,n.z)*(1+.25*sin(coords[i].x*48)))
 cap,ci=mesh_from('Continuous scalp hair',scalp_coords,scalp,hair,2)
 solid=cap.modifiers.new('hair thickness','SOLIDIFY');solid.thickness=.003
 # Replace floating tubular strands with a single sculpted, swept hair shell.
 # Parametric shell is fitted to the actual evaluated head using radial rays.
 bpy.context.view_layer.update()
 headtree=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
 bpy.data.objects.remove(cap,do_unlink=True)
 verts=[]; fs=[]; N=96; R=24
 for j in range(R+1):
  u=j/R
  for i in range(N):
   a=2*pi*i/N
   front=max(0,cos(a))
   edge=1.68-.64*front+.10*sin(3*a+.8)*front
   theta=.025+(edge-.025)*u
   direction=Vector((sin(a)*sin(theta),-cos(a)*sin(theta),cos(theta)))
   hit,normal,_,_=headtree.ray_cast(center+direction*.35,-direction,.35)
   if hit is None:hit=center+direction*.095
   wave=(.5+.5*cos(9*a-2.5*u+.5*sin(3*a)))**3
   volume=(.008 if old else .013)+(.010 if old else .019)*sin(pi*u*.85)*wave
   taper=min(1,(1-u)*12+.20)
   verts.append(hit+direction*volume*taper)
 for j in range(R):
  for i in range(N):
   n=(i+1)%N;fs.append((j*N+i,j*N+n,(j+1)*N+n,(j+1)*N+i))
 shell,_=mesh_from('Sculpted continuous swept hair',verts,fs,hair,2)
 solid=shell.modifiers.new('Closed hair edge','SOLIDIFY');solid.thickness=.002
 # Anatomically placed eyes use the upstream eye helper geometry.
 for side in ('l','r'):
  ef=faces['helper-'+side+'-eye'];eye,ei=mesh_from('Eye '+side,coords,ef,ivory,2)
  pts=[coords[i] for i in ei];c=sum(pts,Vector())/len(pts);front=min(v.y for v in pts);rx=(max(v.x for v in pts)-min(v.x for v in pts))/2
  # Flat curved iris and pupil sit within the exposed eyeball.
  ell('Iris '+side,(c.x,front-.0006,c.z), (rx*.60,.0015,rx*.65),iris)
  ell('Pupil '+side,(c.x,front-.0020,c.z),(rx*.27,.0008,rx*.30),pupil)
  ell('Eye highlight '+side,(c.x-rx*.13,front-.0028,c.z+rx*.19),(rx*.075,.0005,rx*.085),catch)
 # Eyebrows follow the actual surface by ray casting. No floating blocks.
 bpy.context.view_layer.update();tree=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
 for side in (-1,1):
  eyeids=set(i for f in faces['helper-'+('l' if side>0 else 'r')+'-eye'] for i in f)
  ec=sum((coords[i] for i in eyeids),Vector())/len(eyeids)
  points=[]
  for j in range(7):
   t=j/6;xx=ec.x+side*(t-.5)*.046;zz=ec.z+.023+.004*sin(pi*t)-.003*t
   loc,normal,_,_=tree.ray_cast(Vector((xx,-1,zz)),Vector((0,1,0)),2)
   if loc is not None:points.append(loc+normal*.0016)
  if len(points)>=3:surface_curve('Natural brow',points,.0014,brow)
 # Add ink accents only along the real facial surface, not floating geometry.
 for name,pts,rad,mat in [
  ('mouth seam',[(x,6.67-.025*(1-(x/.26)**2)) for x in [-.26,-.19,-.10,0,.10,.19,.26]],.0011, toon('Lip seam',(.25,.085,.065))),
  ('upper eyelid L',[(.308+x,7.29+.045*sin(pi*j/6)) for j,x in enumerate([-.15,-.10,-.05,0,.05,.10,.15])],.0012,brow),
  ('upper eyelid R',[(-.308+x,7.29+.045*sin(pi*j/6)) for j,x in enumerate([-.15,-.10,-.05,0,.05,.10,.15])],.0012,brow)]:
  points=[]
  for x,y in pts:
   # Transform using local anatomical proportions, then project onto the subdivided face.
   nearest=min(range(13380),key=lambda i:(raw[i].x-x)**2+(raw[i].y-y)**2+max(0,1.0-raw[i].z)**2)
   v=coords[nearest];loc,normal,_,_=tree.ray_cast(Vector((v.x,-1,v.z)),Vector((0,1,0)),2)
   if loc is not None:points.append(loc+normal*.0009)
  if len(points)>=3:surface_curve(name,points,rad,mat)
 return body
for old,label in [(True,'padre'),(False,'hijo')]:
 s=setup();body=create_character(old)
 # Show anatomy in true close-ups; neutral setting deliberately not the film.
 target=(0,-.055,1.68)
 area('large warm key',(-.8,-1.2,2.7),target,42,(1,.85,.69),.75)
 area('sky fill',(.9,-.6,2.1),target,12,(.73,.85,1),1.2)
 area('edge light',(.2,.6,2.6),target,30,(1,.75,.46),.65)
 bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.lens=65
 for view,angle in [('frente',0),('tres_cuartos',.48)]:
  cam.location=(sin(angle)*.98,-cos(angle)*.98-.04,1.75)
  cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
  s.render.filepath=str(output/(label+'_'+view+'.png'));bpy.ops.render.render(write_still=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(output/(label+'.blend')))
 (output/(label+'_mesh.json')).write_text(json.dumps({'source_vertices':len(raw),'preview_surface_vertices':len(body.data.vertices),'preview_surface_faces':len(body.data.polygons),'subdivision':2,'rigged':False,'scope':'clothed bust / close-up only'}))
print('V6_PREVIEW_COMPLETE',flush=True)
