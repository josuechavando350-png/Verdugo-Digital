"""Reconcile the render, material library and unobstructed rays of the same model."""
import numpy as np
from .geometry import read,write

def radiometry(base):
    import OpenEXR
    import OpenImageIO as oiio
    filename=str(base/'beauty.exr')
    image=OpenEXR.File(filename).channels()['RGBA'].pixels
    stats=oiio.ImageBufAlgo.computePixelStats(oiio.ImageBuf(filename))
    if not np.isfinite(image).all() or not np.allclose(image.max(axis=(0,1)),stats.max):
        raise ValueError("Canales EXR inválidos")
    lum=image[:,:,:3].astype('float32')@np.array([.2126,.7152,.0722],'float32')
    return dict(dimensions=list(image.shape[:2])[::-1],peak_rgb=stats.max[:3],p99_luminance=float(np.percentile(lum,99)))

def library(out):
    import colour
    import MaterialX as mx
    import PyOpenColorIO as ocio
    conf=ocio.Config.CreateFromBuiltinConfig('ocio://cg-config-v2.2.0_aces-v1.3_ocio-v2.4')
    proc=conf.getProcessor('Linear Rec.709 (sRGB)','sRGB Encoded Rec.709 (sRGB)').getDefaultCPUProcessor()
    swatches=[]
    from .setup import pin,NATIVE,PBR,PBR_SHA
    ref=NATIVE/"open_pbr_surface.mtlx"
    pin(ref,PBR,PBR_SHA)
    standard=mx.createDocument()
    mx.readFromXmlFile(standard,str(ref))
    definition=standard.getNodeDef("ND_open_pbr_surface_surfaceshader")
    doc=mx.createDocument()
    for mat in read(out,'geometry.json')['materials']:
        p=mat['pbrMetallicRoughness']
        r,g,b,a=p['baseColorFactor']
        node=doc.addNodeInstance(definition,'surface_'+mat['name'])
        node.setInputValue('base_color',mx.Color3(r,g,b))
        node.setInputValue('specular_roughness',float(p['roughnessFactor']))
        node.setInputValue('base_metalness',float(p.get('metallicFactor',0)))
        node.setInputValue('geometry_opacity',float(a))
        for socket in node.getInputs():
            if definition.getInput(socket.getName()).getType()!=socket.getType():
                raise ValueError('Entrada PBR no válida')
        doc.addMaterialNode(mat['name'],node)
        rgb=proc.applyRGB([r,g,b])
        lab=colour.XYZ_to_Lab(colour.sRGB_to_XYZ(rgb))
        swatches.append(dict(name=mat['name'],hex='#'+''.join(f'{round(i*255):02x}' for i in rgb),
                             lightness=round(float(lab[0]),2)))
    ok,errors=doc.validate()
    if not ok:
        raise ValueError(errors)
    mx.writeToXmlFile(doc,str(out/'materials.mtlx'))
    return swatches

def visibility(base,out):
    import mitsuba as mi
    import drjit as dr
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    mi.set_variant('llvm_ad_rgb')
    scene=mi.load_dict({'type':'scene','shell':{'type':'ply','filename':str((out/'rays.ply').resolve())}})
    ref=RayMeshIntersector(trimesh.load_mesh(out/'inspection.stl',process=False))
    site=read(base,'site.json')
    h=site['altura_nivel']
    az,alt=np.meshgrid(np.deg2rad(np.linspace(-60,60,41)),np.deg2rad(np.linspace(1,79,27)))
    directions=np.column_stack([(np.sin(az)*np.cos(alt)).ravel(),np.sin(alt).ravel(),(np.cos(az)*np.cos(alt)).ravel()])
    summary=[]
    for u in site['condos']:
        for j in range(site['niveles']):
            point=[np.mean(u['x']),j*h+1.45,-(u['y'][0]+u['terraza_desde'])/2]
            ray=mi.Ray3f(mi.Point3f(*map(float,point)),mi.Vector3f(*directions.T.astype('float32').copy()))
            clear=~scene.ray_test(ray)
            count=int(dr.count(clear)[0])
            hits=ref.intersects_any(np.tile(point,(len(directions),1)),directions)
            delta=float(np.mean(np.asarray(clear)==hits))
            if delta>.01:
                raise ValueError(f'Rayos discordantes {delta}')
            summary.append(dict(n=u['n'],floor=j+1,open_pct=round(100*count/len(hits),2),rays=len(hits),discrepancy=delta))
    return summary

def build(base,out):
    return write(out,'light.json',dict(exr=radiometry(base),palette=library(out),visibility=visibility(base,out),
        note="Apertura del encuadre desde media terraza. Muestreo uniforme en ángulos, materiales opacos, sin entorno ni clima."))
