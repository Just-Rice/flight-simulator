import bpy,sys,os,math,random,time
kind=sys.argv[1]; res=int(sys.argv[2]); nf=int(sys.argv[3]); step=int(sys.argv[4]); px=int(sys.argv[5]); spp=int(sys.argv[6]); frames=[int(x) for x in sys.argv[7].split(',')] if len(sys.argv)>7 and sys.argv[7]!='all' else None
out=os.path.abspath(f'expl/{kind}'); os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=nf
random.seed(5)
H=12 if kind=='boom' else 10
W=10 if kind=='boom' else 5
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,H/2)); dom=bpy.context.object; dom.scale=(W,W,H); bpy.ops.object.transform_apply(scale=True,location=False)
m=dom.modifiers.new('f','FLUID'); m.fluid_type='DOMAIN'; d=m.domain_settings
d.domain_type='GAS'; d.resolution_max=res; d.use_adaptive_domain=False
d.use_collision_border_bottom=True
d.cache_directory=out+f'/cache{res}'; d.cache_type='ALL'; d.cache_frame_start=1; d.cache_frame_end=nf
d.vorticity=.35 if kind=='boom' else .12
d.burning_rate=.55 if kind=='boom' else .9; d.flame_smoke=1.3 if kind=='boom' else .5; d.flame_vorticity=.7 if kind=='boom' else .4
d.flame_max_temp=2.6; d.flame_ignition=1.4
d.alpha=.6; d.beta=.9 if kind=='boom' else 1.6
d.time_scale=.9 if kind=='boom' else 1.0
d.use_dissolve_smoke=False
if res>=80: d.use_noise=True; d.noise_scale=2; d.noise_strength=1.2
sc.gravity=(0,0,-9.81)
def flow(loc,r,on,off,vel,fuel):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=r,location=loc); o=bpy.context.object
    for v in o.data.vertices: v.co*=1+random.uniform(-.25,.25)
    fm=o.modifiers.new('f','FLUID'); fm.fluid_type='FLOW'; f=fm.flow_settings
    f.flow_type='BOTH'; f.flow_behavior='INFLOW'; f.fuel_amount=fuel; f.temperature=2.5; f.density=.8
    f.use_initial_velocity=True; f.velocity_normal=vel[0]; f.velocity_coord=(vel[1],vel[2],vel[3]); f.velocity_random=.6
    if off<nf:
        f.use_inflow=False; f.keyframe_insert('use_inflow',frame=0)
        f.use_inflow=True; f.keyframe_insert('use_inflow',frame=on)
        f.use_inflow=False; f.keyframe_insert('use_inflow',frame=off)
    o.hide_render=True
if kind=='boom':
    flow((0,0,1.0),.85,1,5,(3.5,0,0,4.5),2.6)
    for i in range(9):
        a=i/9*6.283+random.uniform(-.3,.3); r=random.uniform(.5,1.3)
        s=random.uniform(2.5,5.5)
        flow((math.cos(a)*r,math.sin(a)*r,random.uniform(.6,1.3)),random.uniform(.28,.5),1+random.randint(0,3),5+random.randint(0,4),(1.5,math.cos(a)*s,math.sin(a)*s,random.uniform(1,6)),2.2)
else:
    for i in range(6):
        a=i/6*6.283; r=random.uniform(.2,.75)
        flow((math.cos(a)*r,math.sin(a)*r,.45),random.uniform(.25,.42),1,nf+9,(.4,0,0,1.0),1.5)
t=time.time()
if not os.path.exists(out+f'/cache{res}/done'):
    bpy.context.view_layer.objects.active=dom; dom.select_set(True)
    print('bake',bpy.ops.fluid.bake_all()); open(out+f'/cache{res}/done','w').write('1')
print('bake time',time.time()-t,flush=True)
# ---- render
sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=spp; cy.use_denoising=True; cy.volume_bounces=4; cy.max_bounces=6
try: cy.volume_step_rate=1.5; cy.volume_preview_step_rate=1.5; cy.volume_max_steps=160
except Exception as e: print(e)
sc.render.resolution_x=px if kind=='boom' else px//2; sc.render.resolution_y=px; sc.render.film_transparent=True
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.image_settings.color_depth='8'
sc.view_settings.view_transform='Raw' if 'Raw' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=H*1.0; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co)
co.location=(0,-30,H/2); co.rotation_euler=(math.pi/2,0,0); sc.camera=co
def sun(rot,col,e):
    l=bpy.data.lights.new('s','SUN'); l.energy=e; l.color=col; l.angle=.2; o=bpy.data.objects.new('s',l); o.rotation_euler=rot; sc.collection.objects.link(o); return o
suns=[sun((0,math.pi/2,0),(1,0,0),3.1),sun((0,0,0),(0,1,0),3.1),sun((math.pi/2,0,0),(0,0,1),3.1)]  # from right, from top, from camera
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1)
mat=bpy.data.materials.new('v'); mat.use_nodes=True; nt=mat.node_tree; nt.nodes.clear()
O=nt.nodes.new('ShaderNodeOutputMaterial'); V=nt.nodes.new('ShaderNodeVolumePrincipled')
A=nt.nodes.new('ShaderNodeAttribute'); A.attribute_name='density'; F=nt.nodes.new('ShaderNodeAttribute'); F.attribute_name='flame'
M=nt.nodes.new('ShaderNodeMath'); M.operation='MULTIPLY'; nt.links.new(A.outputs['Fac'],M.inputs[0]); 
E=nt.nodes.new('ShaderNodeMath'); E.operation='MULTIPLY'; nt.links.new(F.outputs['Fac'],E.inputs[0]); E.inputs[1].default_value=0
V.inputs['Density Attribute'].default_value=''; V.inputs['Blackbody Intensity'].default_value=0
nt.links.new(M.outputs[0],V.inputs['Density']); nt.links.new(E.outputs[0],V.inputs['Emission Strength']); nt.links.new(V.outputs[0],O.inputs['Volume'])
dom.data.materials.clear(); dom.data.materials.append(mat)
for f in (frames or range(1,nf+1,step)):
    sc.frame_set(f); t=time.time()
    M.inputs[1].default_value=5.0 if kind=='boom' else 2.0
    V.inputs['Color'].default_value=(.82,.82,.82,1); E.inputs[1].default_value=0
    for s in suns: s.hide_render=False
    if kind=='boom':
        sc.render.filepath=out+f'/L{f:03d}.png'; bpy.ops.render.render(write_still=True)
    V.inputs['Color'].default_value=(0,0,0,1); E.inputs[1].default_value=1.4 if kind=='boom' else 1.0
    for s in suns: s.hide_render=True
    sc.render.filepath=out+f'/E{f:03d}.png'; bpy.ops.render.render(write_still=True)
    print('frame',f,round(time.time()-t,1),flush=True)
