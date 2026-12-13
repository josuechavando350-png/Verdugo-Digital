"""Build a solid of revolution in metres from a front silhouette."""
from pathlib import Path
import subprocess
import sys
import re
import numpy as np
import trimesh
from PIL import Image
from chain.geometry import write, read
from .setup import TOOLS, CACHE, BLENDER, HERE


def native(mode, stream):
    return subprocess.check_output([TOOLS/'native',mode],input=stream,text=True,timeout=80)


def render(project, out):
    pot = trimesh.load(project/'plus/jardin.glb',force='scene').geometry['barro']
    h = round(float(pot.extents[1]), 6)
    spectrum = np.fromstring(native('temperature','4800'),sep=' ')
    source = (CACHE/'85-spectrum.cpp').read_text()
    def curve(k):
        raw = source.split('const Float CIE_'+k+'[nCIESamples] = {')[1].split('}')[0]
        return np.fromstring(re.sub('//[^\n]*','',raw).replace('f','').strip().rstrip(','),sep=',')
    xyz = np.array([curve(k) for k in 'XYZ']) @ spectrum
    color = [[3.24,-1.537,-.499],[-.969,1.876,.042],[.055,-.204,1.057]] @ xyz
    color = (color/color.max()).clip(0,1)
    subprocess.run([TOOLS/BLENDER/'blender','-b','--factory-startup','-t','3','--python-exit-code','1',
                    '-P',HERE/'still.py','--',out,TOOLS/'metal.osl',str(h),*map(str,color)],
                   check=True,timeout=120,stdout=sys.stderr)
    Image.open(out/'foto.png').convert('RGB').save(out/'cover.jpg',quality=97)
    write(out,'light.json',dict(height=h,kelvin=4800,rgb=color.tolist(),synthetic=True))


def configure():
    from plus.setup import TOOLS as plus
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(plus/'libs'),str(plus),str(TOOLS)]
    import torch
    torch.set_num_threads(3)


def segment(out):
    from plus.vision import matte
    matte(out,out)


def extract(out):
    import torch
    import algorithms as lib
    import tempfile
    tensor = lib.default_prep(Image.open(out/'foto.png').convert('RGB'), limit_pixels=512**2)
    rgb = ((tensor.permute(1,2,0)+1)*127.5).round().byte().numpy()
    alpha = np.asarray(Image.open(out/'recorte.png'))[:,:,3]
    mask = torch.from_numpy(alpha.copy())[None,None].float()/255
    half = lib._pyrdown_mask(mask,eps=.5)
    core = lib._erode_mask(half.clone(),torch.ones((3,3)))
    Image.fromarray(np.dstack([rgb,core[0,0].numpy().repeat(2,0).repeat(2,1).astype('uint8')*255])).save(out/'muestra.png')
    Image.fromarray(half[0,0].numpy().astype('uint8')*255).save(out/'silueta.png')
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        lib.worker(str(out/'muestra.png'),dict(crop_size=128,step=128,thresh_size=0,
                     save_folder=tmp,compression_level=2))
        tiles = sorted(Path(tmp).glob('*.png'))
        samples = []
        for tile in tiles:
            t = np.asarray(Image.open(tile))
            samples.extend(t[t[:,:,3]>128,:3][::32])
    if len(samples)<64:
        raise ValueError('Muestra vacía')
    write(out,'muestras.json',dict(tiles=len(tiles),colors=np.asarray(samples).tolist()))


def palette(out):
    import algorithms as lib
    import torch
    from skimage.color import rgb2lab
    # Use only the local similarity and voting steps of the evaluation code.
    swatches = dict(Terracota=[162,81,46], Caliza=[212,199,174], Obsidiana=[53,52,50],
                    Olivo=[99,109,85], Latón=[196,146,80])
    def lab(colors):
        return torch.tensor(rgb2lab(np.asarray(colors,dtype='uint8')),dtype=torch.float32)
    class Vote(lib.KnnModule):
        def __init__(self):
            torch.nn.Module.__init__(self)
            self.T,self.max_k,self.nb_knn,self.num_classes = 12.,3,[3],len(swatches)

        def compute_neighbors(self, x):
            similarity = -torch.cdist(x,lab(list(swatches.values())))
            return self._get_knn_sims_and_labels(similarity,torch.arange(len(swatches)).expand(len(x),-1))
    votes = Vote()(lab(read(out,'muestras.json')['colors']))[3].mean(0).tolist()
    ranked = native('rank',' '.join(map(str,votes))).splitlines()
    order = [list(swatches)[int(row.split(':')[1])] for row in ranked]
    write(out,'acabados.json',dict(swatches=swatches,order=order,rgb=swatches[order[0]],votes=votes))


def volume(out):
    import algorithms as lib
    import ovoxel
    import torch
    from scipy.ndimage import gaussian_filter1d
    mask = np.asarray(Image.open(out/'silueta.png'))[::-1]>128
    rows = np.flatnonzero(mask.sum(1)>4)
    if len(rows)<40 or np.diff(rows).max()>2:
        raise ValueError('Perfil incompleto')
    width = np.array([np.ptp(np.flatnonzero(mask[i]))+1 for i in rows])
    ratio = float(width.max()/(rows[-1]-rows[0]+1))
    height = read(out,'light.json')['height']
    # Axisymmetric reconstruction, plus a margin for surface extraction.
    r = np.interp(np.linspace(rows[0],rows[-1],96),rows,width)/width.max()*46
    xy = np.arange(100)-49.5
    field = np.hypot(xy[None,:],xy[:,None])[:,:,None] < r
    grid = torch.from_numpy(np.pad(field,((0,0),(0,0),(2,2)))).float()
    smooth = lib.smooth_gaussian_gpu(grid,sigma=1)
    xyz = lib.find_mesh_grid_coordinates_fast_gpu(smooth-.5)
    shade = torch.tensor(read(out,'acabados.json')['rgb'],dtype=torch.uint8)
    ovoxel.write_npz(out/'piel.npz',xyz,dict(rgb=shade.expand(len(xyz),-1)))
    coords, attrs = ovoxel.read_npz(out/'piel.npz')
    if not torch.equal(coords,xyz) or not torch.equal(attrs['rgb'],shade.expand(len(xyz),-1)):
        raise ValueError('Error en la conversión a vóxeles')
    x,y,z = coords.numpy().T
    radii = [np.hypot(x[z==k]-49.5,y[z==k]-49.5).max() for k in np.unique(z)]
    shape = gaussian_filter1d(radii,1.15)
    shape = np.interp(np.linspace(0,len(shape)-1,42),np.arange(len(shape)),shape)
    shape = shape/shape.max()*ratio*.5
    write(out,'perfil.json',dict(height=height,diameter=height*ratio,radii=shape.tolist(),
            voxels=len(xyz),rgb=attrs['rgb'][0].tolist(),type='solid-of-revolution'))


def maps(out,rgb):
    import cv2
    nodes = read(CACHE,'144-chain.json')['content']['nodes']
    def options(kind):
        return [n['data']['inputData'] for n in nodes if n['data']['schemaId'].split(':')[-1]==kind]
    blur, = options('gaussian_blur')
    normal, = options('normalize_normal_map')
    if normal['1']!=0:
        raise ValueError('Formato normal no admitido')
    suffixes = {s['2']:s['0']+s['2'] for s in options('text_append')}
    if set(suffixes.values())!={'_normal_dx','_height','_diffuse','_roughness'}:
        raise ValueError('Grafo de materiales inesperado')
    noise = np.random.default_rng(81).normal(size=(256,256))
    relief = cv2.GaussianBlur(noise,(0,0),blur['1'],sigmaY=blur['2'])
    dy,dx = np.gradient(relief)
    n = np.stack([-dx*.24,dy*.24,np.ones_like(dx)],axis=2)
    n /= np.linalg.norm(n,axis=2,keepdims=True)
    def save(key,array):
        img = Image.fromarray(np.clip(array,0,255).astype(np.uint8))
        img.save(out/('barro'+suffixes[key]+'.png'))
        return img
    diffuse = save('diffuse',np.array(rgb)[None,None,:]+relief[:,:,None]*10)
    save('height',127+relief*68)
    roughness = save('roughness',134+relief*36)
    save('normal_dx',(n+1)*127.5)
    n[:,:,1] *= -1
    normal_gl = Image.fromarray(np.clip((n+1)*127.5,0,255).astype('uint8'))
    grey = Image.new('L',roughness.size,0)
    return trimesh.visual.material.PBRMaterial(name='Cerámica',baseColorTexture=diffuse,
            metallicFactor=0.,roughnessFactor=1.,normalTexture=normal_gl,
            metallicRoughnessTexture=Image.merge('RGB',(grey,roughness,grey)))


def unroll(mesh):
    faces = mesh.faces
    adj = np.full(faces.shape,4294967295,dtype=np.uint32)
    edges = {}
    for i,face in enumerate(faces):
        for k in range(3):
            edge = tuple(sorted((face[k],face[(k+1)%3])))
            if edge in edges:
                j,p = edges.pop(edge)
                adj[i,k],adj[j,p] = j,i
            else:
                edges[edge] = (i,k)
    if edges:
        raise ValueError('Malla abierta')
    stream = f'{len(mesh.vertices)} {len(faces)}\n'
    for a in [mesh.vertices,faces,adj]:
        stream+=' '.join(map(str,a.ravel().tolist()))+'\n'
    reply = np.fromstring(native('atlas',stream),sep=' ')
    nv,nf,charts = map(int,reply[:3])
    points = reply[4:4+nv*5].reshape(nv,5)
    triangles = reply[4+nv*5:].astype(int).reshape(nf,3)
    uv = points[:,3:]
    areas = np.linalg.det(np.diff(uv[triangles],axis=1))
    if not (nf==len(faces) and np.isfinite(reply).all() and uv.min()>=-1e-4 and uv.max()<=1.0001
            and np.all(abs(areas)>1e-12)):
        raise ValueError('Atlas UV inválido')
    return points[:,:3],triangles,uv,charts,float(reply[3])


def make(out):
    import algorithms as lib
    profile = read(out,'perfil.json')
    h, rgb = profile['height'],profile['rgb']
    curve = list(zip(profile['radii'],np.linspace(0,1,len(profile['radii']))))
    mesh = trimesh.creation.revolve(np.array([(0,0),*curve,(0,1)])*h,sections=48)
    if not mesh.is_volume:
        raise ValueError('Sólido inválido')
    material = maps(out,rgb)
    vertices,faces,uv,charts,stretch = unroll(mesh)
    obj = trimesh.Trimesh(vertices,faces,process=False,
              visual=trimesh.visual.TextureVisuals(uv=uv,material=material))
    obj.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
    obj.export(out/'pieza.glb')
    loaded = trimesh.load(out/'pieza.glb',force='mesh',process=False)
    np.random.seed(15)
    probes = lib.sample_surface(4096,loaded.vertices,loaded.faces)
    full = loaded.copy()
    full.merge_vertices(merge_tex=True,merge_norm=True)
    error = float(np.max(np.abs(full.extents-[profile['diameter'],h,profile['diameter']])))
    if error>1e-5 or not full.is_volume or not np.isfinite(probes).all() or loaded.visual.uv is None:
        raise ValueError('Cambió el tamaño, la superficie o el volumen')
    sampled = np.hypot(probes[:,0],probes[:,2]).max()*2
    if abs(sampled-profile['diameter']) > .01*h:
        raise ValueError('Diámetro fuera de rango')
    write(out,'malla.json',dict(charts=charts,stretch=stretch,faces=len(faces),probes=len(probes),
              error_m=error,volume_m3=full.volume.item(),diameter_sample_m=float(sampled),height_m=h))


def compile_material(out):
    rgb = read(out,'perfil.json')['rgb']
    base = ','.join(f'{(v/255)**2.2:.6f}' for v in rgb)
    rough = np.asarray(Image.open(out/'barro_roughness.png')).mean()/255
    source = out/'ceramica.mat'
    source.write_text('material {name : Ceramica, shadingModel : lit}\n'
        'fragment {void material(inout MaterialInputs material) {prepareMaterial(material);'
        'material.baseColor = vec4('+base+',1.0); material.metallic=0.0;'
        'material.roughness='+str(float(rough))+';}}\n')
    subprocess.run([TOOLS/'matc','-p','mobile','-a','opengl','-o',out/'ceramica.filamat',source],
                   check=True,timeout=30)
