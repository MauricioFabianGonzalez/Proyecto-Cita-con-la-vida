# Fake-light toon (cel) shader builder for MMD/PMX models in Blender.
# Runs inside Blender (bpy). Self-contained: reads a node spec JSON bundled in this
# folder, builds the vertex node group, wires MMD materials, and renders — no third
# party toon/cartoon addon is required at runtime.
#
# The fake-light approach keeps the 2-tone shadow coupled to the model normal instead
# of the moving scene light, which is what gives a stable anime/cel look. MIT License.

import bpy
import json
import os
import math
import mathutils

# Default location of the bundled spec. Override via build_from_file(spec_path=...).
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
DEFAULT_SPEC = os.path.join(HERE, "cel_toon_spec.json")

# Default group name (neutral generic name for the reconstructed shader group).
DEFAULT_GROUP_NAME = "AK_Toon"

# Default per-interface values. These reproduce a warm (普通偏暖) cel look.
DEFAULT_VALUES = {
    "叠加颜色": (1.0, 1.0, 1.0, 1.0),
    "Alpha": 1.0,
    "Base Alpha": 1.0,
    "贴图亮度": 1.10,
    "对比增强": 0.39,
    "阴影颜色": (1.0, 1.0, 1.0, 1.0),
    "阴影强度": 0.6,
    "阴影黄边": 1.0,
    "虚假阴影": 1.0,
    "阴影旋转": 0.0,
    "高光通道": 0.0,
    "高光亮度": 0.0,
    "高光旋转": 0.0,
    "边缘颜色": (1.0, 1.0, 1.0, 1.0),
    "边缘大小": 0.0,
    "边缘强度": 1.0,
    "边缘方向": 4.5,
}

# blid -> (type, extra_props) handling. Some blids need extra attribute writes.
# type maps the spec 'type' field to a script type marker.
_SPEC_TYPE_TO_BLID = {}  # built dynamically from each node's own blid actually


def _as_float(v):
    if isinstance(v, (list, tuple)) and len(v) >= 1:
        return float(v[0])
    return float(v)


def _as_vec(v):
    if isinstance(v, (list, tuple)):
        return tuple(float(x) for x in v)
    return (float(v), float(v), float(v), 1.0)


def build_group(spec, group_name=DEFAULT_GROUP_NAME):
    """Create/rebuild the toon nodegroup from a spec dict with keys 'nodes','links'.

    The spec nodes carry: type, blid, name, loc, type-specific props (op, blend, interp,
    els, grad_type, vecspace, conv, mode, color, ior, etc.), inputs[[idx,name,type,val,linked]],
    outputs[[idx,name,type]]. Links are [[from_node_name, from_out_idx, to_node_name, to_in_idx]]
    (index-based, so duplicate A/B socket names on ShaderNodeMix are unambiguous).
    """
    # Rebuild cleanly so a re-run always matches the spec exactly.
    if group_name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[group_name])
    ng = bpy.data.node_groups.new(group_name, 'ShaderNodeTree')

    # --- Build interface sockets (INPUT sockets order matters: spec outputs[0..19] of GROUP_INPUT).
    gi = next(n for n in spec["nodes"] if n["type"] == "GROUP_INPUT")
    # The interface order is defined by the GROUP_INPUT node's output list order.
    for out in gi["outputs"]:
        name = out[1]
        if not name or out[2] == "CUSTOM":
            continue
        stype = _socket_type_from_spec(out[2])
        if stype is None:
            continue
        s = ng.interface.new_socket(name=name, in_out='INPUT', socket_type=stype)
        if name in DEFAULT_VALUES:
            s.default_value = DEFAULT_VALUES[name]

    # --- Output socket.
    go = next(n for n in spec["nodes"] if n["type"] == "GROUP_OUTPUT")
    for out in go["inputs"]:
        name = out[1]
        if not name or out[2] == "CUSTOM":
            continue
        stype = _socket_type_from_spec(out[2])
        if stype is None:
            continue
        ng.interface.new_socket(name=name, in_out='OUTPUT', socket_type=stype)

    # --- Create nodes.
    objs = {}
    for nd in spec["nodes"]:
        btype = nd["type"]
        blid = nd.get("blid", "ShaderNodeTexImage")
        if btype == "GROUP_INPUT":
            n = ng.nodes.new("NodeGroupInput")
        elif btype == "GROUP_OUTPUT":
            n = ng.nodes.new("NodeGroupOutput")
        else:
            n = ng.nodes.new(blid)
        n.name = nd["name"]
        n.label = nd.get("name", "")
        if "loc" in nd:
            n.location = (nd["loc"][0], nd["loc"][1])
        _apply_type_props(n, nd)
        objs[nd["name"]] = n

    # --- Set input defaults (only unlinked sockets).
    for nd in spec["nodes"]:
        n = objs[nd["name"]]
        if not hasattr(n, "inputs"):
            continue
        for inp in nd.get("inputs", []):
            idx = inp[0]
            if inp[4]:  # linked -> skip
                continue
            val = inp[3]
            if val is None:
                continue
            if inp[2] == "float":
                dv = _as_float(val)
            elif inp[2] == "color/vector":
                dv = _as_vec(val) if isinstance(val, (list, tuple)) else (float(val),) * 4
            else:
                dv = val
            try:
                n.inputs[idx].default_value = dv
            except Exception as e:
                print("  set default fail", nd["name"], idx, e)

    # --- Create links (index-based).
    err = 0
    for ln in spec["links"]:
        fn, fi, tn, ti = ln[0], ln[1], ln[2], ln[3]
        try:
            ng.links.new(objs[fn].outputs[fi], objs[tn].inputs[ti])
        except Exception as e:
            err += 1
            print("  link fail", fn, fi, tn, ti, e)
    print("BUILD group", group_name, "nodes", len(ng.nodes), "links", len(ng.links), "err", err)
    return ng


def _socket_type_from_spec(stype):
    mapping = {
        "float": "NodeSocketFloat",
        "color/vector": "NodeSocketColor",
        "shader": "NodeSocketShader",
        "Vector": "NodeSocketVector",
    }
    return mapping.get(stype)


def _apply_type_props(n, nd):
    """Write type-specific node properties present in the spec."""
    try:
        # Math
        if nd.get("op") is not None and hasattr(n, "operation"):
            n.operation = nd["op"]
        # Mix / Color mix blend mode + data type + clamp
        if nd.get("blend") is not None and hasattr(n, "blend_type"):
            n.blend_type = nd["blend"]
        if nd.get("dt") is not None and hasattr(n, "data_type"):
            n.data_type = nd["dt"]
        if nd.get("clamp") is not None and hasattr(n, "clamp_factor"):
            n.clamp_factor = nd["clamp"] and nd.get("clamp").lower() != "false" if isinstance(nd.get("clamp"), str) else bool(nd.get("clamp"))
            if not isinstance(nd.get("clamp"), str):
                n.clamp_factor = bool(nd["clamp"])
        # Color ramp
        if "interp" in nd and hasattr(n, "color_ramp"):
            n.color_ramp.interpolation = nd["interp"]
            if "els" in nd and nd["els"]:
                cr = n.color_ramp
                cr.elements.remove(cr.elements[0])
                cr.elements.remove(cr.elements[0]) if len(cr.elements) > 1 else None
                for ex, col in nd["els"]:
                    e = cr.elements.new(ex)
                    e.color = list(_as_vec(col))
        # Gradient texture type
        if nd.get("grad_type") is not None and hasattr(n, "gradient_type"):
            n.gradient_type = nd["grad_type"]
        # Vector transform
        if nd.get("vecspace") is not None and hasattr(n, "vector_type"):
            n.vector_type = nd["vecspace"]
        if nd.get("conv") is not None and hasattr(n, "convert_from"):
            n.convert_from = nd["conv"]
            n.convert_to = nd["conv"]
        # Mapping
        if nd.get("vec") is not None and hasattr(n, "vector_type"):
            n.vector_type = nd["vec"]
        # Separate color mode
        if nd.get("mode") is not None and hasattr(n, "mode"):
            n.mode = nd["mode"]
        # Diffuse BSDF color
        if nd.get("color") is not None and hasattr(n, "inputs") and n.inputs.get("Color"):
            try:
                n.inputs["Color"].default_value = _as_vec(nd["color"])
            except Exception:
                pass
        # Normal map strength
        if nd.get("strength") is not None and hasattr(n, "inputs") and n.inputs.get("Strength"):
            try:
                n.inputs["Strength"].default_value = nd["strength"]
            except Exception:
                pass
        # Fresnel ior
        if nd.get("ior") is not None and hasattr(n, "inputs") and n.inputs.get("IOR"):
            try:
                n.inputs["IOR"].default_value = nd["ior"]
            except Exception:
                pass
    except Exception as e:
        print("  prop fail", nd.get("name"), e)


def load_spec(spec_path=DEFAULT_SPEC):
    with open(spec_path, "r", encoding="utf-8") as f:
        return json.load(f)


def import_mmd(pmx_path):
    """Enable mmd_tools (if needed) and import a PMX. Returns the armature name.

    mmd_tools is installed as an extension but may not be enabled in a fresh Blender;
    enabling it registers the operators. The real import operator is
    bpy.ops.mmd_tools.import_model (NOT import_scene.mmd_tools).
    """
    import bpy
    # mmd_tools 在 Blender 5.2 是扩展，module key 是 bl_ext.blender_org.mmd_tools；
    # 旧版本才是 'mmd_tools'。逐个尝试。
    for k in ("bl_ext.blender_org.mmd_tools", "mmd_tools"):
        if k not in bpy.context.preferences.addons:
            try:
                bpy.ops.preferences.addon_enable(module=k)
                print("enabled mmd_tools:", k)
            except Exception as e:
                print("mmd_tools enable failed", k, ":", e)
    try:
        bpy.ops.mmd_tools.import_model(filepath=pmx_path)
        print("imported via mmd_tools.import_model:", pmx_path)
    except Exception as e:
        print("mmd_tools.import_model fail, fallback:", e)
        bpy.ops.import_scene.mmd_tools(filepath=pmx_path)
    arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    return arms[-1].name if arms else None


def wire_model(mesh_objs=None, group_name=DEFAULT_GROUP_NAME):
    """Wire every render mesh's materials to the toon group. With no args, wires all
    MESH objects in the scene (an MMD import is many small part meshes, each 1 material)."""
    import bpy
    if mesh_objs is None:
        mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
    total = 0
    for o in mesh_objs:
        if o.data.materials:
            total += wire_materials(o, group_name=group_name)
    print("WIRED total material ops:", total)
    return total


def find_base_texture(nt):
    """Find the base diffuse texture node in an MMD material node tree.

    Preference: the TEX_IMAGE fed by the MMDTexUV group's 'Base UV'. Fallback: first
    TEX_IMAGE whose Color output is unlinked.
    """
    uv_node = None
    for n in nt.nodes:
        if n.type == 'GROUP' and n.node_tree and n.node_tree.name == "MMDTexUV":
            uv_node = n
            break
    for n in nt.nodes:
        if n.type == 'GROUP' and n.node_tree and "MMDTexUV" in n.node_tree.name:
            uv_node = n
            break
    if uv_node is not None:
        for n in nt.nodes:
            if n.type == 'TEX_IMAGE':
                vec = n.inputs.get("Vector")
                if vec and any(l.from_node == uv_node for l in nt.links if l.to_socket == vec):
                    return n
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE':
            out = n.outputs.get("Color")
            if out and not any(l.from_socket == out for l in nt.links):
                return n
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE':
            return n
    return None


def wire_materials(mesh_obj, group_name=DEFAULT_GROUP_NAME):
    """Wire every used material of mesh_obj to the toon group.

    Recipe (matches the reference wiring): texture.Color -> group.MColor,
    texture.Alpha -> group.Alpha, group.MOutput -> active MaterialOutput.Surface.
    Keeps the MMDTexUV -> texture.Vector link so UV mapping stays correct.
    Removes dangling empty GROUP nodes first.
    """
    ng = bpy.data.node_groups.get(group_name)
    if ng is None:
        raise RuntimeError("toon group %s not found; call build_group first" % group_name)
    replaced = 0
    mats = [m for m in mesh_obj.data.materials if m]
    for m in mats:
        nt = m.node_tree
        if not nt:
            continue
        # Drop dangling empty group nodes (group node with no node_tree).
        for n in list(nt.nodes):
            if n.type == 'GROUP' and n.node_tree is None:
                nt.nodes.remove(n)
        tex = find_base_texture(nt)
        out = None
        for n in nt.nodes:
            if n.type == 'OUTPUT_MATERIAL' and n.is_active_output:
                out = n
                break
        if out is None:
            for n in nt.nodes:
                if n.type == 'OUTPUT_MATERIAL':
                    out = n
                    break
        grp = None
        for n in nt.nodes:
            if n.type == 'GROUP' and n.node_tree is not None and n.node_tree.name == group_name:
                grp = n
                break
        if grp is None:
            grp = nt.nodes.new('ShaderNodeGroup')
            grp.node_tree = ng
            grp.name = group_name
        if tex and grp:
            c = tex.outputs.get("Color")
            a = tex.outputs.get("Alpha")
            if c and grp.inputs.get("MColor"):
                nt.links.new(c, grp.inputs["MColor"])
            if a and grp.inputs.get("Alpha"):
                nt.links.new(a, grp.inputs["Alpha"])
        if out and grp:
            mo = grp.outputs.get("MOutput")
            if mo:
                nt.links.new(mo, out.inputs["Surface"])
        replaced += 1
    print("WIRED materials:", replaced)
    return replaced


def setup_render(camera, out_path, rot_deg=0.0, res=(1000, 1400), transparent=True,
                 view_transform="Standard", engine="BLENDER_EEVEE"):
    """Configure render settings and optionally orbit the camera about Z by rot_deg.
    Returns the camera."""
    sc = bpy.context.scene
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    sc.render.resolution_x = res[0]
    sc.render.resolution_y = res[1]
    sc.render.resolution_percentage = 100
    try:
        sc.view_settings.view_transform = view_transform
    except Exception as e:
        print("view_transform:", e)
    try:
        sc.render.engine = engine
    except Exception as e:
        print("engine:", e)
    sc.camera = camera
    sc.render.filepath = out_path
    if rot_deg:
        _orbit_camera(camera, rot_deg)
    return camera


def _orbit_camera(camera, deg):
    sc = bpy.context.scene
    center = mathutils.Vector((0.0, 0.0, 1.05))
    cam_loc = camera.location.copy()
    off = cam_loc - center
    ang = math.radians(deg)
    rot = mathutils.Matrix.Rotation(ang, 4, 'Z') @ off
    camera.location = center + rot
    direction = center - camera.location
    camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return camera


def mesh_bbox_center(mesh_objs=None):
    """World-space center of all (evaluated) mesh objects, for camera framing."""
    import bpy
    from mathutils import Vector
    if mesh_objs is None:
        mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
    minc = Vector((1e9, 1e9, 1e9)); maxc = Vector((-1e9, -1e9, -1e9))
    deps = bpy.context.evaluated_depsgraph_get()
    for o in mesh_objs:
        oe = o.evaluated_get(deps)
        for c in oe.bound_box:
            wc = oe.matrix_world @ Vector(c)
            for i in range(3):
                minc[i] = min(minc[i], wc[i]); maxc[i] = max(maxc[i], wc[i])
    return (minc + maxc) / 2, (maxc - minc)


def aim_camera(camera, target=(0.0, 0.0, 1.05), location=None):
    if location is not None:
        camera.location = location
    center = mathutils.Vector(target)
    direction = center - camera.location
    camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return camera


def render(camera, out_path):
    sc = bpy.context.scene
    sc.camera = camera
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out_path)


# ---- Convenience: run the whole pipeline on an already-imported PMX mesh. ----
def build_and_render(mesh_obj, camera, out_path, spec_path=DEFAULT_SPEC,
                     group_name=DEFAULT_GROUP_NAME, rot_deg=0.0, frame=True, **kw):
    """Build the group, wire the given mesh (or all meshes), frame the camera on the
    model center, and render. Pass frame=False to keep camera as-is."""
    ng = build_group(load_spec(spec_path), group_name=group_name)
    wire_model(mesh_obj if mesh_obj is not None else None, group_name=group_name)
    if frame:
        center, size = mesh_bbox_center()
        cam_loc = camera.location.copy()
        cam_loc.x = center.x
        cam_loc.y = center.y - max(2.4, (size.z) * 1.5)
        cam_loc.z = center.z + 0.15
        aim_camera(camera, target=(center.x, center.y, center.z), location=cam_loc)
    setup_render(camera, out_path, rot_deg=rot_deg, **kw)
    render(camera, out_path)
    return ng


# ---- Geometry stroke (outline) reconstruction — no addon dependency. ----
# Geometry-stroke (outline) nodegroup: a flipped, backface-culled shell peeking out
# around the silhouette as a black line. original mesh JOINED with
# (MergeByDistance -> SetPosition(normal*thickness*0.001*vgroup)
# -> FlipFaces -> StoreNamedAttribute("Outline_Color") -> SetMaterial(edge)).
_DEFAULT_EDGE_GROUP = "AK_Toon_Edge"
_DEFAULT_EDGE_MAT = "AK_Toon_Edge_Col"
_DEFAULT_EDGE_VGROUP = "Outline_Weight"
_DEFAULT_EDGE_THICKNESS = 0.3        # default: 0.3 -> offset 0.003 units (thin visible rim)
_DEFAULT_EDGE_COLOR = (0.0, 0.0, 0.0, 1.0)  # plain black outline
_EDGE_OFFSET_SCALE = 0.01            # unit scale on 描边粗细 (0.3 -> 0.003 units)


def _sock(node, name):
    for s in node.inputs:
        if s.name == name or s.identifier == name:
            return s
    return None


def build_edge_material(name=_DEFAULT_EDGE_MAT):
    """Backface-culled emission that reads the outline color attribute."""
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    m.blend_method = 'HASHED'
    if hasattr(m, 'surface_render_method'):
        m.surface_render_method = 'DITHERED'
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 1.0
    attr = nt.nodes.new('ShaderNodeAttribute')
    attr.attribute_name = 'Outline_Color'
    attr.attribute_type = 'GEOMETRY'
    nt.links.new(attr.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return m


def build_edge_group(name=_DEFAULT_EDGE_GROUP, material=None,
                     thickness=_DEFAULT_EDGE_THICKNESS,
                     vgroup=_DEFAULT_EDGE_VGROUP,
                     color=_DEFAULT_EDGE_COLOR):
    """Rebuild the geometry-stroke nodegroup. Blender 5.2 quirks handled:
    - JoinGeometry has ONE implicit multi-input socket: connect both streams to
      inputs[0] (inputs.new() throws "cannot add interface to builtin node").
    - MergeByDistance 'Distance' socket is not inputs[1] anymore (Bool there), set by name.
    - StoreNamedAttribute data_type must be set BEFORE linking its Value socket so it
      becomes a color socket."""
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    it = ng.interface
    it.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    s_thick = it.new_socket('描边粗细', in_out='INPUT', socket_type='NodeSocketFloat')
    s_grp = it.new_socket('描边群组', in_out='INPUT', socket_type='NodeSocketString')
    s_col = it.new_socket('描边颜色', in_out='INPUT', socket_type='NodeSocketColor')
    it.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    s_thick.default_value = thickness
    s_grp.default_value = vgroup
    s_col.default_value = color

    L = ng.links.new
    gin = ng.nodes.new('NodeGroupInput')
    gout = ng.nodes.new('NodeGroupOutput')
    merge = ng.nodes.new('GeometryNodeMergeByDistance')
    _sock(merge, 'Distance').default_value = 0.0001
    setpos = ng.nodes.new('GeometryNodeSetPosition')
    flip = ng.nodes.new('GeometryNodeFlipFaces')
    store = ng.nodes.new('GeometryNodeStoreNamedAttribute')
    store.data_type = 'FLOAT_COLOR'
    store.domain = 'POINT'
    _sock(store, 'Name').default_value = 'Outline_Color'
    setmat = ng.nodes.new('GeometryNodeSetMaterial')
    setmat.inputs['Material'].default_value = material
    join = ng.nodes.new('GeometryNodeJoinGeometry')
    norm = ng.nodes.new('GeometryNodeInputNormal')
    vm = ng.nodes.new('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY'
    mth = ng.nodes.new('ShaderNodeMath'); mth.operation = 'MULTIPLY'
    mth1 = ng.nodes.new('ShaderNodeMath'); mth1.operation = 'MULTIPLY'
    mth1.inputs[1].default_value = _EDGE_OFFSET_SCALE
    named = ng.nodes.new('GeometryNodeInputNamedAttribute'); named.data_type = 'FLOAT'

    L(gin.outputs[0], _sock(merge, 'Geometry'))        # original mesh in
    L(merge.outputs[0], _sock(setpos, 'Geometry'))
    L(setpos.outputs[0], flip.inputs['Mesh'])
    L(flip.outputs[0], _sock(store, 'Geometry'))
    L(gin.outputs[3], _sock(store, 'Value'))           # 描边颜色 -> Outline_Color
    L(store.outputs[0], _sock(setmat, 'Geometry'))
    L(setmat.outputs[0], join.inputs[0])               # shell -> join (stream 1)
    L(gin.outputs[0], join.inputs[0])                  # original -> join (stream 2)
    L(join.outputs[0], gout.inputs[0])
    L(norm.outputs['Normal'], vm.inputs[0])            # world Normal
    L(mth.outputs[0], vm.inputs[1])                    # Normal * scalar -> offset
    L(vm.outputs[0], _sock(setpos, 'Offset'))          # ● offset drives displacement
    L(gin.outputs[1], mth1.inputs[0])                  # 描边粗细
    L(mth1.outputs[0], mth.inputs[0])
    L(gin.outputs[2], _sock(named, 'Name'))            # 描边群组 -> vgroup name
    L(named.outputs['Attribute'], mth.inputs[1])       # vgroup weight
    print("BUILD edge group", name, "nodes", len(ng.nodes), "links", len(ng.links), "thickness", thickness)
    return ng


def _ensure_vertex_group(obj, vgroup):
    if vgroup in [g.name for g in obj.vertex_groups]:
        return obj.vertex_groups[vgroup]
    vg = obj.vertex_groups.new(name=vgroup)
    idxs = [v.index for v in obj.data.vertices]
    if idxs:
        vg.add(idxs, 1.0, 'ADD')
    return vg


def add_geom_stroke(mesh_objs=None, group_name=_DEFAULT_EDGE_GROUP,
                    thickness=_DEFAULT_EDGE_THICKNESS, color=_DEFAULT_EDGE_COLOR,
                    vgroup=_DEFAULT_EDGE_VGROUP):
    """Add the geometry-stroke outline modifier to mesh object(s). Idempotent.

    With no args, applies to every render-visible MESH object that has materials.
    The NODES modifier is appended (after any armature), so the shell follows the pose.
    """
    import bpy
    if mesh_objs is None:
        mesh_objs = [o for o in bpy.data.objects
                     if o.type == 'MESH' and not o.hide_render and o.data.materials]
    material = build_edge_material(_DEFAULT_EDGE_MAT)
    group = build_edge_group(group_name, material, thickness=thickness,
                             vgroup=vgroup, color=color)
    count = 0
    for o in mesh_objs:
        _ensure_vertex_group(o, vgroup)
        if material.name not in [s.material.name for s in o.material_slots if s.material]:
            o.data.materials.append(material)
        # 清掉旧的同组名 NODES modifier，以及重建组后悬空(node_group 为空)的 NODES
        for m in list(o.modifiers):
            if m.type != 'NODES':
                continue
            cur = m.node_group.name if m.node_group else ""
            if cur == group_name or m.name.startswith(group_name):
                o.modifiers.remove(m)
        mod = o.modifiers.new(group_name, 'NODES')
        mod.node_group = group
        count += 1
    print("ADDED geom stroke to", count, "mesh(es); thickness", thickness, "color", color)
    return count


def remove_geom_stroke(mesh_objs=None, group_name=_DEFAULT_EDGE_GROUP,
                       remove_group=True, remove_material=True, remove_vgroup=True):
    import bpy
    if mesh_objs is None:
        mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in mesh_objs:
        for m in list(o.modifiers):
            if m.type != 'NODES':
                continue
            cur = m.node_group.name if m.node_group else ""
            if cur == group_name or m.name.startswith(group_name):
                o.modifiers.remove(m)
        if remove_vgroup and _DEFAULT_EDGE_VGROUP in [g.name for g in o.vertex_groups]:
            o.vertex_groups.remove(o.vertex_groups[_DEFAULT_EDGE_VGROUP])
        if remove_material:
            slot = next((i for i, s in enumerate(o.material_slots)
                         if s.material and s.material.name == _DEFAULT_EDGE_MAT), None)
            if slot is not None:
                o.data.materials.pop(index=slot)
    if remove_group and group_name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[group_name])
    if remove_material and _DEFAULT_EDGE_MAT in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[_DEFAULT_EDGE_MAT])
    print("REMOVED geom stroke")


# ============================================================================
# Full MMD pipeline (verified end-to-end inside Blender MCP). Wraps the toon
# render + VMD motion import + frame-stretch + rigid-body physics into one call.
# ============================================================================


def _find_armature(arm_name=None):
    import bpy
    if arm_name:
        return bpy.data.objects[arm_name]
    arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    return arms[0] if arms else None


def _select_only(arm):
    """Deselect everything, unhide + activate + select the armature.

    mmd_tools imports the ARMATURE viewport-hidden by default, so select_set alone
    never registers and bpy.ops.mmd_tools.import_vmd's poll() (needs selected_objects)
    fails. Unhiding first is the fix. Iterate directly instead of select_all op to
    avoid a missing-context error in MCP."""
    import bpy
    arm.hide_set(False)
    arm.hide_viewport = False
    for o in bpy.data.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.context.view_layer.update()


def _view3d_override():
    """temp_override with a real VIEW_3D area/region (MCP has no context.area).

    CRITICAL: do NOT pass object/active_object here. mmd_tools physics ops resolve
    their own active root; passing a MESH active makes mode_set('EDIT') (invoked by
    build_rig) try to edit a mesh/empty and blow up with enum "EDIT" not in ('OBJECT')."""
    import bpy
    win = bpy.context.window
    area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), win.screen.areas[0])
    region = next((r for r in area.regions if r.type == 'WINDOW'), area.regions[0])
    return bpy.context.temp_override(window=win, area=area, scene=bpy.context.scene,
                                     view_layer=bpy.context.view_layer, region=region)


def remove_default_cube(keep_prefix=()):
    """Delete the Blender startup default Cube (and default Camera/Light) so the render
    only shows the imported MMD model. Objects whose name starts with any keep_prefix
    survive (e.g. ("AK_Cam",)). Call BEFORE importing the model (or after, to scrub)."""
    import bpy
    for o in list(bpy.data.objects):
        if keep_prefix and o.name.startswith(keep_prefix):
            continue
        if o.name in ("Cube", "Camera", "Light") or o.name.startswith(("Cube",)):
            bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.cameras, bpy.data.lights):
        for d in list(coll):
            if d.name in ("Cube", "Camera", "Light") and d.users == 0:
                coll.remove(d)
    print("REMOVED default cube/camera/light")


def ensure_camera(name="AK_Cam"):
    """Ensure a camera object named `name` exists and is the scene camera."""
    import bpy
    cam = bpy.data.objects.get(name)
    if cam is None:
        camdata = bpy.data.cameras.new(name)
        cam = bpy.data.objects.new(name, camdata)
        bpy.context.scene.collection.objects.link(cam)
        cam.location = (0.0, -2.6, 1.2)
    if bpy.context.scene.camera != cam:
        bpy.context.scene.camera = cam
    return cam


def import_vmd_action(vmd_path, arm_name=None, bone_mapper='PMX', scale=0.08):
    """Import a VMD motion onto the MMD armature; returns the resulting action.

    Must unhide + select the armature first (see _select_only), else
    bpy.ops.mmd_tools.import_vmd poll() returns False (context is incorrect) and the
    import silently no-ops.

    IMPORTANT: bone_mapper/scale here mirror the mmd_tools operator's own defaults
    ('PMX' / 0.08). Do NOT change these — passing bone_mapper='BLENDER' or scale=1.0
    silently alters the import and the resulting motion drifts / is mis-scaled."""
    import bpy
    arm = _find_armature(arm_name)
    _select_only(arm)
    bpy.ops.mmd_tools.import_vmd(filepath=vmd_path, scale=scale, bone_mapper=bone_mapper)
    ad = arm.animation_data
    act = ad.action if ad else None
    print("IMPORTED VMD", vmd_path, "-> action", act.name if act else None)
    return act


def stretch_action_frames(factor=2.0, action=None):
    """Double the frame count while keeping the SAME real-time speed (smoother, NOT slower).

    Stretches every keyframe co.x (and handles) by `factor`, then raises the scene FPS by the
    same factor so the motion still completes in the same wall-clock duration. Net result:
    2x frames per real second at unchanged speed = a fluid, higher-resolution clip.

    Returns the new ending frame."""
    import bpy
    arm = _find_armature()
    act = action or (arm.animation_data.action if arm and arm.animation_data else None)
    if act is None:
        raise RuntimeError("no action to stretch; import_vmd_action first")
    old_fps = bpy.context.scene.render.fps
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.co.x *= factor
            kp.handle_left.x *= factor
            kp.handle_right.x *= factor
        fc.update()
    end = int(max((fc.range()[1] for fc in act.fcurves), default=0) + 0.5)
    sc = bpy.context.scene
    sc.frame_start = 0
    sc.frame_end = end
    sc.render.fps = int(round(old_fps * factor))   # keep same speed, x2 temporal resolution
    _sync_point_cache_range(sc, end)
    print("DOUBLED frames", act.name, "x", factor, "-> frame_end", end,
          "| fps", old_fps, "->", sc.render.fps)
    return end


def _sync_point_cache_range(scene, end):
    """Keep the rigid-body point cache frame range in step with the (stretched) action."""
    rw = getattr(scene, 'rigidbody_world', None)
    if rw is None:
        return
    pc = getattr(rw, 'point_cache', None)
    if pc is None:
        return
    pc.frame_start = int(scene.frame_start)
    pc.frame_end = int(end)


def _find_mmd_root(obj):
    """Return the MMD root object (the top-level model empty) for any object in the
    model, mirroring FnModel.find_root_object. The armature also carries an mmd_root
    attr group, but reading is_built from it is unreliable — always read the root."""
    import bpy
    while obj is not None:
        root = getattr(obj, 'mmd_root', None)
        if root is not None and root.is_built is not None and obj.parent is None:
            return obj
        obj = obj.parent
    for o in bpy.data.objects:
        if o.type == 'EMPTY' and getattr(o, 'mmd_root', None):
            return o
    return None


def setup_mmd_physics(arm_name=None):
    """Build the MMD rigid-body physics (build_rig). Returns the model root's
    mmd_root.is_built (the armature's own mmd_root.is_built is NOT reliable).

    Run AFTER stretching the action. Uses the window+area override (no object passed)."""
    import bpy
    arm = _find_armature(arm_name)
    if arm is None:
        raise RuntimeError("no armature to build physics on")
    _select_only(arm)
    with _view3d_override():
        bpy.ops.mmd_tools.build_rig()
    root = _find_mmd_root(arm)
    built = getattr(root.mmd_root, 'is_built', None) if root else None
    print("build_rig done; is_built:", built, "(root:", root.name if root else None, ")")
    return built


def update_mmd_physics_world(arm_name=None):
    """Recompute the rigid-body world so baked physics reflect the current armature state."""
    import bpy
    arm = _find_armature(arm_name)
    _select_only(arm)
    with _view3d_override():
        bpy.ops.mmd_tools.rigid_body_world_update()
    print("rigid_body_world_update done")


def bake_mmd_physics(arm_name=None):
    """Bake the rigid-body simulation into the point cache.

    mmd_tools wraps the bake as ptcache_rigid_body_bake which calls
    ptcache.bake("INVOKE_DEFAULT", ...). Under MCP / background the INVOKE mode
    returns FINISHED but never actually bakes (is_baked stays False). The reliable
    call is ptcache.bake("EXEC_DEFAULT", bake=True) with the rigidbody point_cache
    overridden. Frame range is synced first so the bake spans the stretched action."""
    import bpy
    arm = _find_armature(arm_name)
    sc = bpy.context.scene
    rw = getattr(sc, 'rigidbody_world', None)
    if rw is None:
        raise RuntimeError("no rigidbody_world; run setup_mmd_physics (build_rig) first")
    _sync_point_cache_range(sc, sc.frame_end)
    with _view3d_override():
        # EXEC_DEFAULT, not the INVOKE-style wrapper the mmd addon uses (see docstring)
        with bpy.context.temp_override(scene=sc, point_cache=rw.point_cache):
            bpy.ops.ptcache.bake("EXEC_DEFAULT", bake=True)
    print("ptcache.bake done; is_baked:", getattr(rw.point_cache, 'is_baked', None))


def full_pipeline(pmx_path, vmd_path, out_path, spec_path=DEFAULT_SPEC,
                  group_name=DEFAULT_GROUP_NAME, rot_deg=0.0,
                  stretch=2.0, bone_mapper='PMX',
                  outline_thickness=None, outline_color=(0.0, 0.0, 0.0, 1.0),
                  res=(1000, 1400), **render_kw):
    """Run the complete verified MMD pipeline end-to-end:

      1. remove_default_cube()       -> clean the default startup scene
      2. import_mmd(pmx)             -> model (mmd_tools)
      3. build_toon + wire + render  -> cel-shaded frame (outline optional)
      4. import_vmd_action(vmd)      -> VMD motion (unhides armature first)
      5. stretch_action_frames(2x)   -> slower / smoother
      6. setup_mmd_physics()         -> build_rig
      7. update + bake physics       -> rigid_body_world_update + ptcache_rigid_body_bake

    Returns the armature object. Order: render the still FIRST (an MMD import is many
    small meshes; get a clean frame), then bring the action in and slow it, then let
    physics drive the cloth/body."""
    remove_default_cube()
    import_mmd(pmx_path)
    cam = ensure_camera()
    if outline_thickness is not None:
        add_geom_stroke(None, thickness=outline_thickness, color=outline_color)
    build_and_render(None, cam, out_path, spec_path=spec_path,
                     group_name=group_name, rot_deg=rot_deg, res=res, **render_kw)
    import_vmd_action(vmd_path, bone_mapper=bone_mapper)
    stretch_action_frames(stretch)
    arm = _find_armature()
    setup_mmd_physics(arm.name if arm else None)
    update_mmd_physics_world(arm.name if arm else None)
    bake_mmd_physics(arm.name if arm else None)
    print("FULL PIPELINE complete:", out_path)
    return arm


if __name__ == "__main__":
    import sys
    # CLI: blender --background --python build_toon.py -- <pmx> <out.png> [rot_deg]
    argv = sys.argv[sys.argv.index("--") + 1:]
    pmx = argv[0]
    out = argv[1] if len(argv) > 1 else os.path.join(os.path.expanduser("~"), "toon_render.png")
    rot = float(argv[2]) if len(argv) > 2 else 0.0
    remove_default_cube()
    import_mmd(pmx)
    cam = ensure_camera()
    build_and_render(None, cam, out, rot_deg=rot)
