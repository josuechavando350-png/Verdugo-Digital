"""Save compact features for re-prompting and reversible masked input tensors."""
import torch
from safetensors.torch import save_file,load_file

@torch.inference_mode()
def compact(folder,model,result,boxes):
    import bitsandbytes.functional as bnb
    original=result.image_embeddings
    arrays={}
    size=0
    for i,emb in enumerate(original):
        size+=emb.element_size()*emb.numel()
        q,state=bnb.quantize_blockwise(emb.float().contiguous(),blocksize=256)
        arrays.update({f'q{i}':q,f'max{i}':state.absmax,f'code{i}':state.code.clone()})
    file=folder/'features.safetensors'
    save_file(arrays,file,metadata={'blocksize':'256','source':'SAM 2.1 Tiny','format':'blockwise-uint8'})
    archive=load_file(file)
    restored=[]
    for i in range(len(original)):
        x=archive[f'q{i}']
        restored.append(bnb.dequantize_blockwise(x,absmax=archive[f'max{i}'],code=archive[f'code{i}'],
                                                blocksize=256))
    again=model(image_embeddings=restored,input_boxes=boxes,multimask_output=True)
    delta=float((again.pred_masks-result.pred_masks).abs().mean())
    if not torch.isfinite(again.pred_masks).all() or file.stat().st_size>=size:
        raise ValueError('No se pudo releer la caché de segmentación')
    return dict(original=size,cache=file.stat().st_size,logit_mae=round(delta,5),
                source_of_final_masks='float32')

def conditioning(folder,rgb,labels):
    from diffusers.image_processor import VaeImageProcessor
    from PIL import Image
    w,h=rgb.size
    W,H=(w+15)//16*16,(h+15)//16*16
    canvas=Image.new('RGB',(W,H))
    canvas.paste(rgb)
    selection=Image.new('L',(W,H))
    selection.paste(Image.fromarray((labels>0).astype('uint8')*255))
    process=VaeImageProcessor(vae_scale_factor=16,do_convert_rgb=True)
    mask=VaeImageProcessor(do_normalize=False,do_binarize=True,do_convert_grayscale=True,vae_scale_factor=16)
    photo=process.preprocess(canvas,height=H,width=W)
    region=mask.preprocess(selection,height=H,width=W)
    file=folder/'conditioning.safetensors'
    save_file({'pixels':photo.half().contiguous(),'selection':region.byte().contiguous()},file,
              metadata={'mode':'review only','width':str(w),'height':str(h)})
    saved=load_file(file)
    pixels=process.postprocess(saved['pixels'].float(),output_type='pt')
    reference=torch.from_numpy(labels.copy())>0
    if not torch.equal(saved['selection'][0,0,:h,:w].bool(),reference):
        raise ValueError('La máscara no conserva su alineación')
    if pixels.shape!=(1,3,H,W) or not torch.allclose(pixels,photo*.5+.5,atol=.001):
        raise ValueError('Error de normalización')
    return dict(size=[W,H],selected=int(reference.sum()),generated=False)
