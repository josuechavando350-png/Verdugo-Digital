"""Offline verification by projection, optical flow and plan segmentation."""
import ctypes as c
import math
import subprocess
import numpy as np
import cv2
from PIL import Image, ImageDraw
from chain.geometry import write, read
from .object import native


def layout(project,out):
    import pypdfium2
    with pypdfium2.PdfDocument(project/'estate/planta.pdf') as pdf:
        page = pdf[0]
        im = page.render(scale=1550/max(page.get_size())).to_pil().convert('RGB')
    gray = np.ascontiguousarray(im.convert('L'))
    h,w = gray.shape
    lib = c.CDLL('libtesseract.so.5')
    lib.TessVersion.restype = c.c_char_p
    version = lib.TessVersion().decode()
    if version!='5.5.0':
        raise ValueError('Se requiere Tesseract 5.5.0')
    lib.TessBaseAPICreate.restype = lib.TessBaseAPIAnalyseLayout.restype = c.c_void_p
    api = c.c_void_p(lib.TessBaseAPICreate())
    boxes = []
    try:
        lib.TessBaseAPIInitForAnalysePage(api)
        lib.TessBaseAPISetPageSegMode(api,3)
        lib.TessBaseAPISetImage(api,c.c_void_p(gray.ctypes.data),w,h,1,w)
        it = c.c_void_p(lib.TessBaseAPIAnalyseLayout(api))
        if it:
            coords = [c.c_int() for _ in range(4)]
            while True:
                if lib.TessPageIteratorBoundingBox(it,2,*map(c.byref,coords)):
                    left,top,right,bottom = [n.value for n in coords]
                    if 4<=bottom-top<=h*.12 and 4<=right-left<=w*.94:
                        boxes.append([left,top,right,bottom])
                if not lib.TessPageIteratorNext(it,2):
                    break
            lib.TessPageIteratorDelete(it)
    finally:
        lib.TessBaseAPIEnd(api)
        lib.TessBaseAPIDelete(api)
    if not boxes:
        raise ValueError('Revisar zonas del plano')
    draw = ImageDraw.Draw(im)
    for box in boxes:
        draw.rectangle(box,outline='#df6726',width=2)
    im.save(out/'revision.png')
    write(out,'zonas.json',dict(boxes=boxes,engine=version,ocr=False))


def stereo(project,out):
    import algorithms as lib
    import geometry3
    import torch
    from geocalib.camera import Pinhole
    # Estimate the scale and crop between the lossless render and its portable cover.
    base = project/'estate'
    image = cv2.imread(str(base/'coast.png'))
    cover = cv2.imread(str(base/'cover.jpg'))
    h,w = cover.shape[:2]
    image = cv2.resize(image,(w,h),interpolation=cv2.INTER_AREA)
    def features(im):
        pts,_,_,_,desc = lib.run_opencv_sift(cv2.SIFT_create(nfeatures=1400),cv2.cvtColor(im,cv2.COLOR_BGR2GRAY))
        return pts,lib.sift_to_rootsift(torch.from_numpy(desc)).numpy()
    a,u = features(image)
    b,v = features(cover)
    pairs = [m for m,n in cv2.BFMatcher().knnMatch(u,v,k=2) if m.distance<.74*n.distance]
    src = np.float32([a[m.queryIdx] for m in pairs])
    dst = np.float32([b[m.trainIdx] for m in pairs])
    affine, inliers = cv2.estimateAffinePartial2D(src,dst,ransacReprojThreshold=2)
    if affine is None or int(inliers.sum())<12:
        raise ValueError('Registro insuficiente')
    depth = cv2.imread(str(base/'depth/profundidad.png'),cv2.IMREAD_UNCHANGED)
    if depth.ndim==3:
        depth = depth[:,:,0]
    depth = cv2.warpAffine(cv2.resize(depth,(w,h)).astype('float32'),affine,(w,h),borderMode=cv2.BORDER_REPLICATE)
    # Relative depth is mapped to a virtual 2..5 m for viewing only.
    z = 5-3*cv2.normalize(depth,None,0,1,cv2.NORM_MINMAX)
    fov, focus, ipd = .75,3.,.064
    focal = h*.5/math.tan(.5*fov)
    k = torch.tensor([[focal,0,w*.5],[0,focal,h*.5],[0,0,1]])
    cam = Pinhole.from_dict(dict(width=float(w),height=float(h),f=focal))
    y,x = np.indices((h,w),dtype=np.float32)
    xy = torch.from_numpy(np.stack([x,y],axis=2).reshape(-1,2))
    cloud = geometry3.unproject(xy,torch.from_numpy(z.ravel()),k)
    check, valid = cam.world2image(cloud[None,::43])
    error = (check[valid]-xy[None,::43][valid]).abs().max().item()
    projection = np.fromstring(native('stereo',f'{w/h} {fov} {focus} {ipd}'),sep=' ').reshape(2,4,4).transpose(0,2,1)
    views = []
    for eye,m in zip([-.5*ipd,.5*ipd],projection):
        predicted = (m[0,0]*(cloud[:,0].numpy().reshape(h,w)-eye)/z-m[0,2]+1.)*.5*w
        views.append(cv2.remap(cover,(2*x-predicted).astype('float32'),y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))
    if error>.002 or np.array_equal(*views):
        raise ValueError('Proyección inválida')
    cv2.imwrite(str(out/'estereo.jpg'),np.hstack(views),[cv2.IMWRITE_JPEG_QUALITY,94])
    write(out,'camaras.json',dict(relative=True,matches=int(inliers.sum()),error_px=error,
            projection=projection.tolist(),focal_px=focal,baseline=ipd,focus=focus,registration=affine.tolist()))


def interpolate(a,b):
    import torch
    from flow import warp
    def half(first,second):
        flow = cv2.calcOpticalFlowFarneback(cv2.cvtColor(first,cv2.COLOR_RGB2GRAY),
              cv2.cvtColor(second,cv2.COLOR_RGB2GRAY),None,.5,3,19,3,5,1.2,0)
        def tensor(v):
            return torch.from_numpy(v).float().permute(2,0,1)[None]
        return warp(tensor(first),-.5*tensor(flow))[0].permute(1,2,0).numpy()
    return np.clip((half(a,b)+half(b,a))*.5,0,255).astype('uint8')


def animate(out):
    import algorithms as lib
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    obj = trimesh.load(out/'pieza.glb',force='mesh',process=False)
    obj.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2,[1,0,0]))
    obj.apply_translation(-obj.bounding_box.centroid)
    obj.merge_vertices(merge_tex=True,merge_norm=True)
    cast = RayMeshIntersector(obj)
    rgb = np.array(read(out,'perfil.json')['rgb'])
    w,h = lib.best_output_size(1,1,16,16,320**2)
    origins,dirs = lib.get_spherical_cameras(18,12,2.35*float(obj.extents[2]),33,h,w)
    frames = []
    y,x = np.indices((h,w))
    bg = np.array([239,232,219])-(y[:,:,None]/h)*15.
    for origin,direction in zip(origins,dirs):
        rays = direction.reshape(-1,3).numpy()
        pts,index,face = cast.intersects_location(origin.reshape(-1,3).contiguous().numpy(),rays,multiple_hits=False)
        surface = obj.triangles[face]
        bary = trimesh.triangles.points_to_barycentric(surface,pts)
        normals = np.einsum('ni,nij->nj',bary,obj.vertex_normals[obj.faces[face]])
        intensity = np.clip(normals @ [-.52,-.51,.68],0,1)
        shade = rgb[None,:]*(.53+.72*intensity[:,None])
        half = trimesh.util.unitize([- .52,-.51,.68]-rays[index])
        spec = np.clip(np.sum(half*normals,axis=1),0,1)**36
        frame = bg.copy().reshape(-1,3)
        frame[index] = shade+spec[:,None]*70
        frames.append(frame.reshape(h,w,3).clip(0,255).astype('uint8'))
    allframes = []
    for a,b in zip(frames,frames[1:]+frames[:1]):
        allframes.extend([a,interpolate(a,b)])
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}',
         '-r','12','-i','-','-an','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',out/'giro.mp4'],
         input=np.stack(allframes).tobytes(),check=True,timeout=30)
    video = cv2.VideoCapture(str(out/'giro.mp4'))
    quality = []
    for raw in allframes:
        ok,decoded = video.read()
        if not ok:
            raise ValueError('Video incompleto')
        restored = cv2.cvtColor(decoded,cv2.COLOR_BGR2RGB)
        quality.append([lib.psnr(raw,restored),lib.l2(raw,restored)])
    video.release()
    write(out,'video.json',dict(views=len(frames),frames=len(quality),size=[w,h],
              min_psnr=float(np.min(quality,axis=0)[0]),max_l2=float(np.max(quality,axis=0)[1])))
