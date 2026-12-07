# SPDX-License-Identifier: GPL-3.0-or-later
"""Integration tests, run only via run_tests.py inside a disposable profile."""
import bpy, sys, traceback, json, math, subprocess
from pathlib import Path

archive, output, profile, render, smoke, baseline_run = sys.argv[sys.argv.index("--")+1:]
out = Path(output)
baseline = bool(int(baseline_run))
assert Path(bpy.utils.user_resource('SCRIPTS')).resolve().is_relative_to(Path(profile))
ops = bpy.ops
assert ops.preferences.addon_install(filepath=archive, overwrite=False) == {'FINISHED'}
assert ops.preferences.addon_enable(module='neverblender') == {'FINISHED'}
import neverblender as n
assert Path(n.__file__).resolve().is_relative_to(Path(profile))
print(bpy.app.version_string, n.bl_info['version'], flush=True)
results = {}
def check(name, fn):
    try:
        fn()
    except Exception:
        results[name] = traceback.format_exc()
        print(name, results[name], flush=True)
    else:
        results[name] = 'PASS'
        print('PASS', name, flush=True)

def reset():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.scene.frame_set(0)

def select(ob):
    ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob

def load(path):
    reset()
    assert ops.scene.nvb_mdlimport(filepath=str(path), import_normals=True, anim_restpose=False) == {'FINISHED'}
    bpy.context.view_layer.update()
    select(bpy.data.objects[next(line.split()[1] for line in path.read_text().splitlines() if line.startswith('newmodel '))])

def export(path, **kw):
    assert ops.scene.nvb_mdlexport(filepath=str(path), **kw) == {'FINISHED'}
    return path.read_text()

def model(name, nodes, anim='', kind='item'):
    return f"""newmodel {name}
setsupermodel {name} NULL
classification {kind}
setanimationscale 1
beginmodelgeom {name}
node dummy {name}
  parent NULL
endnode
{nodes}
endmodelgeom {name}
{anim}
donemodel {name}
"""

def mesh(parent, name='plane', tex='nvtest', typ='trimesh', extra=''):
    return f"""node {typ} {name}
  parent {parent}
  position 0.25 0.5 0.75
  orientation 0 0 1 0.5
  bitmap {tex}
  shininess 13
  ambient 1 1 1
  diffuse 1 1 1
  specular 0 0 0
  verts 4
    0 0 0
    1 0 0
    1 1 0
    0 1 0
  tverts 4
    0 0 0
    1 0 0
    1 1 0
    0 1 0
  normals 4
    0 0 1
    0 0 1
    0 0 1
    0 0 1
  faces 2
    0 1 2 1 0 1 2 0
    0 2 3 1 0 2 3 0
{extra}
endnode"""

def animation(name):
    return f"""newanim wave {name}
  length 1.0
  transtime 0.25
  animroot {name}
  event 0.5 hit
  node dummy {name}
    parent NULL
  endnode
  node dummy joint
    parent {name}
    positionkey 3
      0 0 0 0
      0.5 0 0 1
      1 0 0 0
    orientationkey 2
      0 0 0 1 0
      1 0 0 1 1
  endnode
doneanim wave {name}"""

src = out / 'input'
src.mkdir(exist_ok=True)
for name, color in [('nvtest',(0.8,0.1,0.02,1)),('nvblue',(0.02,0.1,0.8,1))]:
    im = bpy.data.images.new(name, width=8, height=8)
    im.generated_color = color
    im.filepath_raw = str(src/(name+'.png'))
    im.file_format='PNG'
    im.save()
    bpy.data.images.remove(im)

def roundtrip(name, nodes, verify, anim='', kind='item', **kwargs):
    path = src / (name+'.mdl')
    path.write_text(model(name,nodes,anim,kind))
    load(path)
    verify()
    dest = out/path.name
    data = export(dest, **kwargs)
    assert 'donemodel ' + name in data
    for img in src.glob('*.png'):
        (out/img.name).write_bytes(img.read_bytes())
    load(dest)
    verify()
    return data

def geometry():
    o = bpy.data.objects['plane']
    m = o.data
    assert len(m.vertices)==4 and [tuple(p.vertices) for p in m.polygons]==[(0,1,2),(0,2,3)]
    assert o.parent.name=='nvstatic' and tuple(o.location)==(.25,.5,.75)
    assert abs(o.matrix_local[0][0]-math.cos(.5))<1e-4
    assert o.nvb.shininess==13 and m.has_custom_normals
    if hasattr(m,'calc_normals_split'):
        m.calc_normals_split()
    assert all(l.normal.z > .999 for l in m.loops)
    assert [tuple(d.uv) for d in m.uv_layers.active.data]==[(0,0),(1,0),(1,1),(0,0),(1,1),(0,1)]
    for obj, tex in [(o,'nvtest'),(bpy.data.objects['other'],'nvblue')]:
        images = [nd.image for nd in obj.active_material.node_tree.nodes if nd.type=='TEX_IMAGE']
        assert any(i and tuple(i.size)==(8,8) and Path(i.filepath).stem==tex for i in images), images

def static():
    data = roundtrip('nvstatic',mesh('nvstatic')+'\n'+mesh('plane','other','nvblue'),geometry,
                     export_normals=True,export_tangents=True)
    assert data.count('tangents 4')==2
    if not int(smoke):
        ops.wm.save_as_mainfile(filepath=str(Path(profile)/'check.blend'))
        ops.wm.open_mainfile(filepath=str(Path(profile)/'check.blend'))
        geometry()

def animated():
    def verify():
        root = bpy.data.objects['nvactor']
        j = bpy.data.objects['joint']
        assert j.parent == root and len(root.nvb.animList)==1
        anim = root.nvb.animList[0]
        assert anim.name=='wave' and len(anim.eventList)==1
        bpy.context.scene.frame_set(round((anim.frameStart+anim.frameEnd)/2))
        assert abs(j.location.z-1)<1e-4, tuple(j.location)
        bpy.context.scene.frame_set(0)
    roundtrip('nvactor','node dummy joint\n parent nvactor\nendnode',verify,animation('nvactor'))

def skin():
    def verify():
        ob=bpy.data.objects['body']
        assert [ob.vertex_groups['joint'].weight(i) for i in range(4)]==[1,.75,.5,.25]
        assert ob.vertex_groups['joint2'].weight(3)==.75
    nodes='node dummy joint\n parent nvskin\nendnode\nnode dummy joint2\n parent joint\nendnode\n'
    nodes+=mesh('nvskin','body',typ='skin',extra='  weights 4\n    joint 1\n    joint .75 joint2 .25\n    joint .5 joint2 .5\n    joint .25 joint2 .75')
    roundtrip('nvskin',nodes,verify,kind='character')

check('textured geometry',static)
if int(smoke):
    assert tuple(n.bl_info['version']) == (5, 0, 0)
    assert not list(Path(n.__file__).parent.rglob('*.exe'))
    (out/'results.json').write_text(json.dumps(results,indent=2))
    assert all(v=='PASS' for v in results.values()), 'smoke check failed'
    bpy.ops.wm.quit_blender()
    raise SystemExit(0)
check('animation',animated)
check('skin',skin)

def rig(mode):
    load(src/'nvactor.mdl')
    prefs=bpy.context.preferences.addons['neverblender'].preferences
    prefs.util_amt_anim_mode=mode
    assert ops.nvb.amt_psb2amt()=={'FINISHED'}
    arm=bpy.context.object
    assert arm.type=='ARMATURE' and 'joint' in arm.pose.bones
    if mode=='CONSTRAINT':
        assert arm.pose.bones['joint'].constraints
    else:
        binding = arm.animation_data if mode=='ACTION' else arm.animation_data.nla_tracks[0].strips[0]
        curves=n.nvb_compat.curves(binding) if not baseline else binding.action.fcurves
        assert any('joint' in f.data_path and len(f.keyframe_points)>=2 for f in curves)
        prefs.util_psb_anim_mode=mode
        assert ops.nvb.amt_amt2psb()=={'FINISHED'}
        assert any(o.name.startswith('joint.') and o.animation_data for o in bpy.data.objects)
    if bpy.context.mode!='OBJECT':
        ops.object.mode_set(mode='OBJECT')

def slots():
    load(src/'nvactor.mdl')
    joint=bpy.data.objects['joint']
    second=bpy.data.objects['nvactor']
    binding=second.animation_data_create()
    binding.action=joint.animation_data.action
    binding.action_slot=binding.action.slots.new('OBJECT','second')
    assert not n.nvb_compat.curves(binding)
    bag=n.nvb_utils.get_action(second,'second')
    curve=n.nvb_utils.get_fcurve(bag,'location',2)
    curve.keyframe_points.insert(1,9)
    assert n.nvb_compat.curves(joint.animation_data).find('location',index=2)!=curve
    assert len(binding.action.slots)==2 and curve.evaluate(1)==9

def special():
    nodes = """node light glow
  parent nvmisc
  radius 6
  multiplier 2
  color 1 0.3 0.2
  lensflares 1
  flareradius 2
  texturenames 1
    nvtest
  flaresizes 1
    1
  flarepositions 1
    0.5
  flarecolorshifts 1
    1 1 1
endnode
node reference ref
  parent nvmisc
  refmodel nvstatic
  reattachable 1
endnode
node emitter spark
  parent nvmisc
  xsize 10
  ysize 20
  texture nvtest
  birthrate 8
  lifeexp 1
endnode
"""
    nodes+=mesh('nvmisc','cloth',typ='danglymesh',extra='  period 2\n  tightness 0.4\n  displacement 0.5\n  constraints 4\n    0\n    85\n    170\n    255')
    def verify():
        obs=bpy.data.objects
        assert obs['glow'].data.nvb.uselensflares and obs['glow'].type=='LIGHT' and len(obs['spark'].particle_systems)==1
        assert obs['ref'].parent==obs['nvmisc'] and len(obs['cloth'].vertex_groups)
    data=roundtrip('nvmisc',nodes,verify,kind='effect')
    for token in ('refmodel nvstatic','texture nvtest','constraints 4','texturenames 1'):
        assert token in data, token

def tile():
    nodes = mesh('nvtile','ground',typ='aabb').replace('0 2 3 1 0 2 3 0','0 2 3 1 0 2 3 3')
    def verify():
        o=bpy.data.objects['ground']
        assert [p.material_index for p in o.data.polygons]==[0,3]
    data=roundtrip('nvtile',nodes,verify,kind='tile')
    assert 'aabb ' in data and 'faces 2' in (out/'nvtile.wok').read_text()
    path=out/'nv.set'
    assert ops.scene.nvb_setexport(filepath=str(path))=={'FINISHED'}
    assert 'nvtile' in path.read_text().lower()
    bpy.context.scene.nvb.set_filepath=str(path)
    assert ops.scene.set_reload()=={'FINISHED'}

def sidecar(ext):
    name='nv'+ext
    (src/(name+'.'+ext)).write_text(mesh(name,'walk',tex='NULL'))
    def verify():
        assert len(bpy.data.objects['walk'].data.polygons)==2
    roundtrip(name,mesh(name),verify,kind='door' if ext=='dwk' else 'item')
    assert 'faces 2' in (out/(name+'.'+ext)).read_text()

def material():
    (src/'nvmat.mtr').write_text('texture0 nvtest\ncustomshaderVS nvshader\nparameter float Scale 0.25 0.5\nparameter int Count 3\n')
    def verify():
        m=bpy.data.objects['plane'].active_material.nvb.mtr
        assert m.use and m.shader_vs=='nvshader'
        assert {p.pname:p.pvalue for p in m.param_list}=={'Scale':'0.25 0.5','Count':'3'}
    roundtrip('nvmaterial',mesh('nvmaterial',tex='NULL',extra='  materialname nvmat'),verify)

def menu():
    # Synthetic GUI mesh with a unique two-colour texture for the EE test profile.
    nodes=mesh('pnl_main_bg','background','nvprobe').replace('0.25 0.5 0.75','0 0 0').replace('0 0 1 0.5','0 0 1 0').replace('    1 0 0\n    1 1 0','    1.78 0 0\n    1.78 1 0')
    im=bpy.data.images.new('nvprobe',width=128,height=128)
    im.pixels=[v for y in range(128) for x in range(128) for v in
               ((.02,.45,.33,1) if (x//16+y//16)%2 else (.4,.02,.35,1))]
    im.filepath_raw=str(src/'nvprobe.tga')
    im.file_format='TARGA_RAW'
    im.save()
    (out/'nvprobe.tga').write_bytes((src/'nvprobe.tga').read_bytes())
    roundtrip('pnl_main_bg',nodes,lambda:None,kind='gui')

def visual():
    load(out/'nvstatic.mdl')
    scene=bpy.context.scene
    ops.object.camera_add(location=(.35,1.7,6))
    scene.camera=bpy.context.object
    scene.camera.data.type='ORTHO'
    scene.camera.data.ortho_scale=3
    ops.object.light_add(type='SUN',location=(0,0,5))
    bpy.context.object.data.energy=3
    scene.render.engine='CYCLES'
    scene.cycles.samples=4
    scene.cycles.use_denoising=False
    scene.render.resolution_x=scene.render.resolution_y=384
    scene.render.resolution_percentage=100
    scene.render.filepath=str(out/'preview.png')
    scene.render.image_settings.file_format='PNG'
    ops.render.render(write_still=True)
    assert (out/'preview.png').stat().st_size>500

for mode in ('ACTION','NLA_TRACKS','NLA_STRIPS','CONSTRAINT'):
    check('armature '+mode,lambda:rig(mode))
if bpy.app.version >= (4,5):
    check('shared action slots',slots)
check('special nodes',special)
check('tile and SET',tile)
for ext in ['pwk','dwk']:
    check(ext,lambda:sidecar(ext))
check('MTR',material)
check('GUI model',menu)
if int(render):
    check('render',visual)

def animmesh():
    nodes=mesh('nvshape','sheet',typ='animmesh')
    samples=''.join(f'    {x} {y} {z}\n' for z in (0,1) for x,y in ((0,0),(1,0),(1,1),(0,1)))
    anim="""newanim ripple nvshape
  length 1
  transtime 0.25
  animroot nvshape
  node dummy nvshape
    parent NULL
  endnode
  node animmesh sheet
    parent nvshape
    sampleperiod 1
    faces 2
      0 1 2 1 0 1 2 0
      0 2 3 1 0 2 3 0
    animverts 8
"""+samples+"""    animtverts 8
      0 0 0
      1 0 0
      1 1 0
      0 1 0
      0.25 0 0
      1 0 0
      1 1 0
      0.25 1 0
  endnode
doneanim ripple nvshape"""
    def verify():
        m=bpy.data.objects['sheet'].data
        assert len(m.shape_keys.key_blocks)==3
        assert m.shape_keys.key_blocks[-1].data[2].co.z==1
        assert abs(m.uv_layers['animtverts.ripple.1'].data[0].uv.x-.25)<1e-5
    roundtrip('nvshape',nodes,verify,anim)

def smoothing():
    nodes=mesh('nvedges',extra='  colors 4\n    1 0 0\n    0 1 0\n    0 0 1\n    1 1 1').replace('0 2 3 1','0 2 3 2')
    def verify():
        m=bpy.data.objects['plane'].data
        assert any(e.use_edge_sharp and set(e.vertices)=={0,2} for e in m.edges)
        assert m.color_attributes.active_color.data[0].color[0]>.99
    roundtrip('nvedges',nodes,verify)

def edit():
    load(src/'nvactor.mdl')
    r=bpy.context.object
    r.nvb.animListIdx=0
    assert ops.nvb.anim_clone()=={'FINISHED'}
    assert len(r.nvb.animList)==2 and r.nvb.animList[1].eventList[0].name=='hit'
    r.nvb.animListIdx=1
    a=r.nvb.animList[1]
    size=a.frameEnd-a.frameStart
    assert ops.nvb.anim_pad(pad_front=2,pad_back=3)=={'FINISHED'}
    assert a.frameEnd-a.frameStart==size+5
    assert ops.nvb.anim_crop(cropFront=2,cropBack=3)=={'FINISHED'}
    assert a.frameEnd-a.frameStart==size
    assert ops.nvb.anim_scale(scaleFactor=2)=={'FINISHED'}
    assert a.frameEnd-a.frameStart==2*size
    assert ops.nvb.anim_moveback()=={'FINISHED'}
    r.nvb.animListIdx=1
    assert ops.nvb.anim_delete()=={'FINISHED'}
    assert len(r.nvb.animList)==1
    assert ops.scene.nvb_superimport(directory=str(src),files=[{'name':'nvactor.mdl'}],
                                   anim_ignore_existing=False)=={'FINISHED'}
    assert len(r.nvb.animList)==2

def util(op):
    load(src/'nvstatic.mdl')
    if op=='util_genwok':
        select(bpy.data.objects['plane'])
        bpy.context.object.data.materials.clear()
    assert getattr(ops.nvb,op)()=={'FINISHED'}
    if op=='util_minimap':
        assert bpy.context.scene.camera and bpy.data.objects['mm_light']
    elif op=='util_genwok':
        assert len(bpy.context.object.material_slots)==len(n.nvb_def.wok_materials)
    else:
        assert len(bpy.data.objects)>3

def invalid():
    try:
        n.nvb_mdl.Mdl().read_ascii_mdl('newmodel broken\n',n.nvb_def.ImportOptions())
    except n.nvb_def.MalformedMdlFile:
        return
    raise AssertionError('missing geometry accepted')

def binary():
    from unittest.mock import patch
    path=Path(profile)/'binary test.mdl'
    original=b'\x00'*24
    path.write_bytes(original)
    options=n.nvb_def.ImportOptions()
    options.compiler_use=True
    options.compiler_path=sys.executable
    options.compiler_command='-d %in_path% %out_path%'
    def fake(cmd,**kwargs):
        copy=Path(cmd[2])
        assert copy!=path and copy.read_bytes()==original and cmd[2]==cmd[3]
        copy.write_text((src/'nvstatic.mdl').read_text())
        return subprocess.CompletedProcess(cmd,0,b'')
    with patch.object(subprocess,'run',fake):
        mdl=n.nvb_mdl.Mdl()
        mdl.parse_mdl(str(path),options)
        assert len(mdl.mdlnodes)==3 and path.read_bytes()==original

check('animated vertices and UVs',animmesh)
check('sharp edges and colors',smoothing)
check('animation edits and supermodel',edit)
for op in ('util_minimap','util_nodes_pwk','util_nodes_dwk','util_nodes_tile','util_genwok'):
    check(op,lambda:util(op))
check('malformed input',invalid)
check('mock decompiler isolation',binary)

def angled():
    nodes=mesh('nvangled').replace('    0 0 1\n','    0.6 0 0.8\n')
    def verify():
        m=bpy.data.objects['plane'].data
        if hasattr(m,'calc_normals_split'):
            m.calc_normals_split()
        assert all(abs(l.normal.x-.6)<3e-4 for l in m.loops), tuple(m.loops[0].normal)
    roundtrip('nvangled',nodes,verify,export_normals=True)

def tileslice():
    load(src/'nvstatic.mdl')
    ob=bpy.data.objects['plane']
    select(ob)
    assert ops.nvb.util_tileslicer(target_mode='SELECTED',group_origin=(-5,-5,0),
                                   tile_count=(1,1),tile_prefix='cut')=={'FINISHED'}
    assert len(bpy.data.objects['cut01'].children)>0 and ob.name=='plane'

def transform():
    load(src/'nvactor.mdl')
    root=bpy.context.object
    root.scale=(2,2,2)
    root.location=(1,2,3)
    bpy.context.view_layer.update()
    assert ops.nvb.util_transform()=={'FINISHED'}
    bpy.context.scene.frame_set(round((root.nvb.animList[0].frameStart+root.nvb.animList[0].frameEnd)/2))
    assert tuple(root.scale)==(1,1,1) and abs(bpy.data.objects['joint'].matrix_world.translation.z-5)<.001

def mass():
    reset()
    bpy.context.scene.nvb.set_filepath=str(out/'nv.set')
    assert ops.scene.set_reload()=={'FINISHED'}
    bpy.context.scene.nvb.set_mode='TR'
    assert ops.scene.set_massimport()=={'FINISHED'}
    assert bpy.data.objects['nvtile'].nvb.classification=='tile'

def icons():
    import ast
    valid=set(bpy.types.UILayout.bl_rna.functions['label'].parameters['icon'].enum_items.keys())
    used=set()
    for module in Path(n.__file__).parent.glob('*.py'):
        for node in ast.walk(ast.parse(module.read_text(encoding='utf8'))):
            if isinstance(node,ast.keyword) and node.arg=='icon' and isinstance(node.value,ast.Constant):
                used.add(node.value.value)
    assert not (used-valid),used-valid

check('custom normal direction',angled)
check('tile slicing',tileslice)
check('transform animation',transform)
check('SET mass import',mass)
check('UI icon identifiers',icons)

def split_weights():
    load(src/'nvskin.mdl')
    obj=bpy.data.objects['body']
    for e in obj.data.edges:
        if set(e.vertices)=={0,2}:
            e.use_edge_sharp=True
    bpy.context.view_layer.update()
    dest=out/'split.mdl'
    data=export(dest,export_smoothing_mode='SPLIT',apply_modifiers=True)
    assert 'verts 6' in data and 'weights 6' in data, data[-400:]
    load(dest)
    obj=bpy.data.objects['body']
    for v in obj.data.vertices:
        expected={(0,0):1,(1,0):.75,(1,1):.5,(0,1):.25}[tuple(v.co.xy)]
        assert abs(obj.vertex_groups['joint'].weight(v.index)-expected)<1e-5

def shaders(shader, mode):
    bpy.context.preferences.addons['neverblender'].preferences.mat_displacement_mode=mode
    reset()
    path=src/'nvshader.mdl'
    names=['nvtest','nvnormal','nvspec','nvrough','nvheight','nvemit']
    for name in names[1:]:
        (src/(name+'.png')).write_bytes((src/'nvblue.png').read_bytes())
    (src/'nvfull.mtr').write_text('renderhint NormalAndSpecMapped\n'+
                                  ''.join(f'texture{i} {name}\n' for i,name in enumerate(names)))
    path.write_text(model('nvshader',mesh('nvshader',extra='  materialname nvfull')))
    assert ops.scene.nvb_mdlimport(filepath=str(path),mat_shader=shader)=={'FINISHED'}
    m=bpy.data.objects['plane'].active_material
    assert any(nd.bl_idname==shader for nd in m.node_tree.nodes)
    assert any(nd.type==mode for nd in m.node_tree.nodes),mode
    select(bpy.data.objects['nvshader'])
    export(out/'nvshader.mdl')
    data=(out/'nvfull.mtr').read_text()
    assert all(f'texture{i} {name}' in data for i,name in enumerate(names)),data

def evaluated():
    load(src/'nvstatic.mdl')
    obj=bpy.data.objects['plane']
    mod=obj.modifiers.new('Copies','ARRAY')
    mod.count=2
    bpy.context.view_layer.update()
    data=export(out/'evaluated.mdl',apply_modifiers=True)
    assert 'verts 8' in data and 'faces 4' in data
    assert len(obj.data.vertices)==4 and obj.modifiers[0]==mod

check('skin weights after split',split_weights)
for shader in ['ShaderNodeBsdfPrincipled','ShaderNodeEeveeSpecular']:
    for mode in ('BUMP','DISPLACEMENT'):
        check(shader+' '+mode,lambda:shaders(shader,mode))
check('evaluated geometry',evaluated)

def effects():
    nodes="""node light lamp
  parent nvfx
  color 1 0 0
  radius 2
  multiplier 1
endnode
node emitter cloud
  parent nvfx
  texture nvtest
  xsize 1
  ysize 1
  birthrate 2
endnode"""
    anim="""newanim pulse nvfx
  length 1
  transtime 0.25
  animroot nvfx
  node dummy nvfx
    parent NULL
  endnode
  node light lamp
    parent nvfx
    colorkey 2
      0 1 0 0
      1 0 1 0
    radiuskey 2
      0 2
      1 4
    multiplierkey 2
      0 1
      1 3
  endnode
  node emitter cloud
    parent nvfx
    birthratekey 2
      0 2
      1 8
  endnode
doneanim pulse nvfx"""
    def verify():
        scene=bpy.context.scene
        a=bpy.data.objects['nvfx'].nvb.animList[0]
        scene.frame_set(a.frameEnd)
        light=bpy.data.objects['lamp'].data
        assert light.color.g>.99 and light.shadow_soft_size==4 and light.energy==3
        assert bpy.data.objects['cloud'].particle_systems.active.settings.nvb.birthrate==8
        scene.frame_set(0)
    roundtrip('nvfx',nodes,verify,anim,kind='effect')

def arm_events():
    load(src/'nvactor.mdl')
    bpy.context.preferences.addons['neverblender'].preferences.util_amt_anim_mode='ACTION'
    assert ops.nvb.amt_psb2amt()=={'FINISHED'}
    arm=bpy.context.object
    assert ops.nvb.amt_event_new()=={'FINISHED'}
    idx=arm.nvb.amt_event_list_idx
    dp=f'nvb.amt_event_list[{idx}].fire'
    curves=n.nvb_compat.curves(arm.animation_data) if not baseline else arm.animation_data.action.fcurves
    assert curves.find(dp,index=0).group.name=='Events'
    assert ops.nvb.amt_event_delete()=={'FINISHED'}
    assert curves.find(dp,index=0) is None
    ops.object.mode_set(mode='OBJECT')

check('animated light and emitter',effects)
check('armature event channels',arm_events)

def pose_render():
    load(out/'nvshape.mdl')
    scene=bpy.context.scene
    root=bpy.context.object
    a=root.nvb.animList[0]
    scene.frame_set(a.frameEnd)
    mesh=bpy.data.objects['sheet'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    assert abs(mesh.vertices[2].co.z-1)<.001
    ops.object.camera_add(location=(.45,-4,4))
    scene.camera=bpy.context.object
    from mathutils import Vector
    scene.camera.rotation_euler=(Vector((.45,1.1,1.25))-scene.camera.location).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.type='ORTHO'
    scene.camera.data.ortho_scale=2.5
    ops.object.light_add(type='SUN',location=(0,0,5))
    bpy.context.object.data.energy=4
    scene.render.engine='CYCLES'
    scene.cycles.samples=4
    scene.cycles.use_denoising=False
    scene.render.resolution_x=scene.render.resolution_y=256
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    for frame, name in [(a.frameStart,'start'),(a.frameEnd,'end')]:
        scene.frame_set(frame)
        scene.render.filepath=str(out/(name+'.png'))
        ops.render.render(write_still=True)

if int(render):
    check('animated geometry renders',pose_render)

def lifecycle():
    reset()
    for i in range(2):
        assert ops.preferences.addon_disable(module='neverblender')=={'FINISHED'}
        for t in ('Object','Collection','Material','Light','Scene','ParticleSettings','Bone'):
            assert not hasattr(getattr(bpy.types,t),'nvb'),t
        assert ops.preferences.addon_enable(module='neverblender')=={'FINISHED'}
check('lifecycle',lifecycle)
(out/'results.json').write_text(json.dumps(results,indent=2))
assert all(v=='PASS' for v in results.values()), 'regression failures'

