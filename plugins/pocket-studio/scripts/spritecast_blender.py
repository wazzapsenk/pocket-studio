"""Blender steps of the free character route (Tripo website model -> Mixamo rig -> SpriteCast rig_glb). Run headless:

    blender -b -P spritecast_blender.py -- prep  MODEL.glb OUT_DIR [TRIS]
        Tripo's GLB (millions of faces, split at every UV seam) -> welded, decimated to TRIS (40000), smoothed:
        OUT_DIR/model.glb, OUT_DIR/preview.png (front, orthographic) and OUT_DIR/mixamo.zip (OBJ + MTL + colour map,
        scaled x100: Mixamo reads OBJ units as centimetres and fails "Unknown error while generating motion" on a 1 m model)
    blender -b -P spritecast_blender.py -- merge WALK.fbx IDLE.fbx TEXTURE.png OUT.glb
        Mixamo's two downloads (FBX, with skin) -> one GLB with clips "walk" and "idle" and the colour map put back
        (Mixamo drops it); then: spritecast_adapter.py tripo-rig CHAR.json OUT.glb
"""
import math, os, sys, zipfile
import bpy, bmesh


def mesh_from_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for o in list(bpy.context.scene.objects):
        if o is not ob: bpy.data.objects.remove(o)
    return ob


def prep(src, out, target=40000):
    os.makedirs(out, exist_ok=True)
    ob = mesh_from_glb(src)
    bm = bmesh.new(); bm.from_mesh(ob.data)   # weld first (UVs live on loops, so they survive) or the collapse stalls at seams
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()
    count = lambda: sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris = after = count()
    for _ in range(6):
        if after <= target * 1.1: break
        m = ob.modifiers.new('dec', 'DECIMATE'); m.ratio = max(0.05, target / after)
        bpy.ops.object.modifier_apply(modifier='dec'); after = count()
    bpy.ops.object.shade_smooth()
    print(f'prep: {tris} -> {after} triangles, size {tuple(round(d, 3) for d in ob.dimensions)} m')
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'model.glb'), export_format='GLB')
    zs = [v.co.z for v in ob.data.vertices]   # preview: look at it before Mixamo
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(ob.dimensions) * 1.15
    cam.location = (0, -10, (min(zs) + max(zs)) / 2); cam.rotation_euler = (math.radians(90), 0, 0)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); bpy.context.scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), 0, math.radians(20))
    sc = bpy.context.scene; sc.camera = cam; sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x = sc.render.resolution_y = 768
    sc.render.filepath = os.path.join(out, 'preview.png'); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam); bpy.data.objects.remove(sun)
    ob.scale = (100, 100, 100); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    base = next((i for i in bpy.data.images if 'basecolor' in i.name.lower()), None) or next(i for i in bpy.data.images if i.size[0])
    obj_dir = os.path.join(out, 'mixamo'); os.makedirs(obj_dir, exist_ok=True)
    base.filepath_raw = os.path.join(obj_dir, 'texture.png'); base.file_format = 'PNG'; base.save()
    bpy.ops.wm.obj_export(filepath=os.path.join(obj_dir, 'model.obj'), export_selected_objects=False, export_materials=True,
                          forward_axis='NEGATIVE_Z', up_axis='Y')
    mtl = os.path.join(obj_dir, 'model.mtl')   # only the colour map, by a relative name (the exporter writes absolute paths)
    lines = [l for l in open(mtl).read().splitlines() if not l.startswith(('map_', 'norm'))]
    open(mtl, 'w').write('\n'.join(lines + ['map_Kd texture.png']) + '\n')
    with zipfile.ZipFile(os.path.join(out, 'mixamo.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for f in ('model.obj', 'model.mtl', 'texture.png'): z.write(os.path.join(obj_dir, f), f)
    print(f'prep: {os.path.join(out, "mixamo.zip")} ({round((max(zs) - min(zs)) * 100)} cm tall)')


def merge(walk, idle, tex, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)

    def load(path):
        before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path)
        new = [o for o in bpy.data.objects if o not in before]
        arm = next(o for o in new if o.type == 'ARMATURE')
        return new, arm, arm.animation_data.action

    objs, arm, a_walk = load(walk)
    others, _, a_idle = load(idle)
    for o in others: bpy.data.objects.remove(o)   # only its action is kept
    a_walk.name, a_idle.name = 'walk', 'idle'
    arm.animation_data.action = None
    for a in (a_walk, a_idle):
        a.use_fake_user = True
        tr = arm.animation_data.nla_tracks.new(); tr.name = a.name; tr.strips.new(a.name, int(a.frame_range[0]), a)
    img = bpy.data.images.load(tex)
    for o in objs:
        for slot in (o.material_slots if o.type == 'MESH' else []):
            nt = slot.material.node_tree if slot.material.use_nodes else None
            if nt is None: slot.material.use_nodes = True; nt = slot.material.node_tree
            bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    fps = bpy.context.scene.render.fps
    print('merge: clips', {a.name: round((a.frame_range[1] - a.frame_range[0]) / fps, 4) for a in (a_walk, a_idle)}, 's at', fps, 'fps')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_animation_mode='NLA_TRACKS', export_force_sampling=True)
    print('merge:', out)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if a[:1] == ['prep']: prep(os.path.abspath(a[1]), os.path.abspath(a[2]), int(a[3]) if len(a) > 3 else 40000)
    elif a[:1] == ['merge']: merge(*[os.path.abspath(p) for p in a[1:5]])
    else: sys.exit(__doc__)
