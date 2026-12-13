"""Se ejecuta DENTRO de Blender:  blender -b -P render_oblicuo_bl.py -- params.json   (o:  python render_oblicuo_bl.py params.json  con el módulo bpy).
Terreno con color por altura sobre el río (albedo.png con alfa), cámara en perspectiva y sol bajo; fondo transparente."""
import sys, json, math, numpy as np, bpy
from mathutils import Vector
P=json.load(open(sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else sys.argv[1])); C=P["carpeta"]
z=np.load(C+"/z_crop.npy").astype(np.float32); h,w=z.shape; cs=float(P.get("cs",15.0))
EX=P["exageracion"]; z0=float(z.min()); zz=(z-z0)*EX
bpy.ops.wm.read_factory_settings(use_empty=True)
xs=np.arange(w,dtype=np.float32)*cs; ys=(h-1-np.arange(h,dtype=np.float32))*cs
X,Y=np.meshgrid(xs,ys); verts=np.stack([X,Y,zz],-1).reshape(-1,3).astype(np.float32)
idx=np.arange(h*w).reshape(h,w); quads=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4).astype(np.int32)
me=bpy.data.meshes.new("t"); me.vertices.add(len(verts)); me.vertices.foreach_set("co",verts.ravel())
me.loops.add(len(quads)*4); me.loops.foreach_set("vertex_index",quads.ravel())
me.polygons.add(len(quads)); me.polygons.foreach_set("loop_start",np.arange(0,len(quads)*4,4,dtype=np.int32))
me.polygons.foreach_set("loop_total",np.full(len(quads),4,np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth",np.ones(len(quads),bool))
ob=bpy.data.objects.new("terreno",me); bpy.context.scene.collection.objects.link(ob)
mat=bpy.data.materials.new("m"); mat.use_nodes=True; nt=mat.node_tree; nt.nodes.clear()
tc=nt.nodes.new("ShaderNodeTexCoord"); im=nt.nodes.new("ShaderNodeTexImage"); im.image=bpy.data.images.load(C+"/albedo.png"); im.interpolation="Linear"; im.extension="EXTEND"
pb=nt.nodes.new("ShaderNodeBsdfPrincipled"); pb.inputs["Roughness"].default_value=0.92
if P.get("detalle",0)>0:      # relieve fino procedural (cosmético): dos octavas de ruido que perturban la normal
    for esc,fuerza in ((0.045,1.0),(0.20,0.45)):
        nz=nt.nodes.new("ShaderNodeTexNoise"); nz.noise_dimensions="3D"; nz.inputs["Scale"].default_value=esc; nz.inputs["Detail"].default_value=6.0; nz.inputs["Roughness"].default_value=0.6
        bp=nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value=min(1.0,P["detalle"]*fuerza); bp.inputs["Distance"].default_value=0.6
        nt.links.new(tc.outputs["Object"],nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"],bp.inputs["Height"])
        if "prev" in dir(): nt.links.new(prev.outputs["Normal"],bp.inputs["Normal"])
        prev=bp
    nt.links.new(prev.outputs["Normal"],pb.inputs["Normal"])
for nombre in ("Specular IOR Level","Specular"):
    if nombre in pb.inputs: pb.inputs[nombre].default_value=0.04; break
tp=nt.nodes.new("ShaderNodeBsdfTransparent"); mx=nt.nodes.new("ShaderNodeMixShader"); o=nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(tc.outputs["Generated"],im.inputs["Vector"]); nt.links.new(im.outputs["Color"],pb.inputs["Base Color"])
nt.links.new(im.outputs["Alpha"],mx.inputs["Fac"]); nt.links.new(tp.outputs[0],mx.inputs[1]); nt.links.new(pb.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],o.inputs["Surface"]); ob.data.materials.append(mat)
sun=bpy.data.lights.new("sol","SUN"); sun.energy=P["sol"]; sun.angle=math.radians(P.get("sol_ang",3)); so=bpy.data.objects.new("sol",sun); bpy.context.scene.collection.objects.link(so)
a,e=math.radians(P["az"]),math.radians(P["el"])
so.rotation_euler=(-Vector((math.cos(e)*math.sin(a),math.cos(e)*math.cos(a),math.sin(e)))).to_track_quat("-Z","Y").to_euler()
Wm,Hm=(w-1)*cs,(h-1)*cs
tgt=Vector((Wm*P["tx"],Hm*P["ty"],(P.get("tz",300.0))*EX/3))
hd=math.radians(P["rumbo"]); pit=math.radians(P["cabeceo"]); D=P["dist"]
dirh=Vector((math.sin(hd),math.cos(hd),0))
campos=tgt-dirh*D*math.cos(pit)+Vector((0,0,D*math.sin(pit)))
cam=bpy.data.cameras.new("c"); cam.lens=P["lente"]; cam.sensor_width=36; cam.clip_start=50; cam.clip_end=400000
co=bpy.data.objects.new("c",cam); bpy.context.scene.collection.objects.link(co); co.location=campos
co.rotation_euler=(tgt-campos).to_track_quat("-Z","Y").to_euler()
sc=bpy.context.scene; sc.camera=co
sc.render.engine="CYCLES"; sc.cycles.samples=P["muestras"]; sc.cycles.use_denoising=True
try: sc.cycles.denoiser="OPENIMAGEDENOISE"
except Exception: pass
sc.cycles.device="CPU"; sc.render.threads=0; sc.render.film_transparent=True
sc.render.resolution_x=P["ancho"]; sc.render.resolution_y=P["alto"]; sc.render.resolution_percentage=100
sc.view_settings.view_transform="Standard"; sc.view_settings.look="None"
wd=bpy.data.worlds.new("w"); wd.use_nodes=True; bg=wd.node_tree.nodes["Background"]
bg.inputs["Color"].default_value=(*P.get("mundo",[0.80,0.87,1.0]),1); bg.inputs["Strength"].default_value=P["ambiente"]; sc.world=wd
sc.render.image_settings.file_format="PNG"; sc.render.image_settings.color_mode="RGBA"; sc.render.filepath=P["salida"]
bpy.ops.render.render(write_still=True); print("RENDER OK")
