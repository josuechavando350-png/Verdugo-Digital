"""Test the image masks against independent projections of visible CAD prisms."""
import json
from pathlib import Path
import numpy as np
from .setup import weights


def project(base,w,h):
    import cv2
    view=json.loads((base/'visual.json').read_bytes())['camera']
    pos=np.array(view['position'])
    def unit(a):
        return a/np.linalg.norm(a)
    z=unit(np.asarray(view['aim'])-pos)
    x=unit(np.cross(z,[0,0,1]))
    y=np.cross(x,z)
    def camera(points):
        xyz=(np.array(points)-pos)@np.stack((x,-y,z)).T
        if xyz[:,2].min()<=0:
            raise ValueError("Cámara dentro de la malla")
        return xyz[:,:2]/xyz[:,2:]*view['lens_mm']*w/36+[w/2,h/2], xyz[:,2].mean()
    parts=json.loads((base/'parts.json').read_bytes())
    site=json.loads((base/'site.json').read_bytes())
    pins=json.loads((base/'pins.json').read_bytes())
    for u in site['condos']:
        uv,_=camera([[sum(u['x'])/2,u['terraza_desde'],site['altura_nivel']*site['niveles']]])
        if np.max(np.abs(uv[0]-np.asarray(pins[str(u['n'])])*[w,h]))>.05:
            raise ValueError("La cámara de Blender no coincide con la proyección")
    labels=np.zeros((h,w),'uint8')
    regions=[]
    for part in parts:
        uv,d=camera([[x,y,z] for x,y in part['ring'] for z in [part['z0'],part['z1']]])
        regions.append((d,part['n'],cv2.convexHull(uv.round().astype('int32'))))
    # Painter order is a proxy for the visible envelope, ignoring vegetation.
    for _,n,poly in sorted(regions,key=lambda v:-v[0]):
        cv2.fillConvexPoly(labels,poly,n)
    return labels,[u['n'] for u in site['condos']]


def evaluate(base,out):
    import cv2
    import torch
    import kornia
    import vtracer
    from svgelements import SVG
    from PIL import Image
    from accelerate import Accelerator
    from transformers import Sam2Model
    from skimage.measure import label,regionprops
    torch.set_num_threads(4)
    folder=weights()
    params=json.loads((folder/'preprocessor_config.json').read_text())
    device=Accelerator(cpu=True)
    model,info=Sam2Model.from_pretrained(folder,local_files_only=True,trust_remote_code=False,
                                         use_safetensors=True,output_loading_info=True)
    if any(info.get(k) for k in ('missing_keys','mismatched_keys','error_msgs')):
        raise ValueError("El modelo no cargó con todos los parámetros")
    model=device.prepare_model(model.eval(),evaluation_mode=True)
    rgb=np.asarray(Image.open(base/'coast.png').convert('RGB'))
    h,w=rgb.shape[:2]
    ref,ids=project(base,w,h)
    boxes=[]
    for n in ids:
        yy,xx=np.nonzero(ref==n)
        if len(xx)<100:
            raise ValueError("Módulo oculto. Cambia la cámara")
        boxes.append([xx.min(),yy.min(),xx.max(),yy.max()])
    size=params['size']['width']
    x=torch.from_numpy(rgb.copy()).permute(2,0,1).float()[None]*params['rescale_factor']
    x=kornia.geometry.transform.resize(x,(size,size),interpolation='bilinear',antialias=True,align_corners=False)
    x=kornia.enhance.normalize(x,torch.tensor(params["image_mean"]),torch.tensor(params["image_std"]))
    prompts=torch.tensor(np.float32(boxes)/np.float32([w,h,w,h])*size)
    with torch.inference_mode():
        result=model(pixel_values=x,input_boxes=prompts[None],multimask_output=True)
        masks=result.pred_masks[0]
    session=decoder(out,h,w,list(masks.shape[-2:]))
    stats=[]
    svg=[]
    labels=np.zeros_like(ref)
    for i,n in enumerate(ids):
        # Use the network ranking. Do not cherry-pick the mask with the best reference match.
        index=result.iou_scores[0,i].argmax().item()
        logits=masks[i,index].numpy()
        mask=session.run(None,{'logits':logits[None,None]})[0][0,0]
        if np.mean(mask!=(cv2.resize(logits,(w,h))>0))>1e-5:
            raise ValueError("Inconsistencia del decodificador")
        gt=ref==n
        size=int(np.count_nonzero(mask))
        iou=float(np.count_nonzero(mask & gt)/np.count_nonzero(mask|gt))
        blobs=regionprops(label(mask))
        if size==0 or not blobs:
            raise ValueError("Sin segmento")
        largest=max(blobs,key=lambda v:v.area)
        labels[mask & gt]=n
        stats.append(dict(n=n,iou=round(iou,4),pixels=size,largest_component=int(largest.area),
                          centroid_xy=list(reversed(largest.centroid))))
        # Convert the model mask to editable paths. Keep it separate from metric drawings.
        img=out/f'mask-{n}.png'
        cv2.imwrite(str(img),np.uint8(~mask)*255)
        vector=out/f'mask-{n}.svg'
        cfg=vtracer.Config.bw()
        cfg.filter_speckle=40
        vtracer.convert_file(str(img),str(vector),cfg)
        parsed=SVG.parse(str(vector))
        bb=parsed.bbox()
        if not bb or bb[2]<=bb[0] or bb[3]<=bb[1]:
            raise ValueError("Vector vacío")
        stats[-1]["bounds"]=list(bb)
        svg.append(vector.name)
    cv2.imwrite(str(out/'projected.png'),ref)
    cv2.imwrite(str(out/'agreement.png'),labels)
    from .cache import compact,conditioning
    features=compact(out,model,result,prompts[None])
    inputs=conditioning(out,Image.fromarray(rgb),labels)
    test=dict(features=features,conditioning=inputs,method="SAM 2.1 Tiny, cajas de la escena y máscaras del render",device=str(device.device),
        scope="Coincidencia con la proyección aproximada de los prismas. No valida medidas ni visibilidad real.",
        mean_iou=round(float(np.mean([s['iou'] for s in stats])),4),units=stats,vectors=svg)
    (out/'masks.json').write_text(json.dumps(test,ensure_ascii=False,indent=2,allow_nan=False))
    return test

def decoder(out,h,w,shape):
    """Portable, weight-free postprocessing graph for SAM logits."""
    import onnx
    from onnx import helper as oh,TensorProto as tp
    import onnxruntime as ort
    ort.disable_telemetry_events()
    sizes=oh.make_tensor('shape',tp.INT64,[4],[1,1,h,w])
    zero=oh.make_tensor('cut',tp.FLOAT,[],[0.])
    graph=oh.make_graph([
        oh.make_node('Resize',['logits','','','shape'],['score'],mode='linear',coordinate_transformation_mode='half_pixel'),
        oh.make_node('Greater',['score','cut'],['mask'])],
        'silhouette',[oh.make_tensor_value_info('logits',tp.FLOAT,[1,1,*shape])],
        [oh.make_tensor_value_info('mask',tp.BOOL,[1,1,h,w])],[sizes,zero])
    model=oh.make_model(graph,opset_imports=[oh.make_opsetid('',17)],ir_version=9)
    onnx.checker.check_model(model)
    file=out/'mask-decoder.onnx'
    onnx.save(model,file)
    opt=ort.SessionOptions()
    opt.intra_op_num_threads=2
    return ort.InferenceSession(str(file),opt,providers=['CPUExecutionProvider'])
