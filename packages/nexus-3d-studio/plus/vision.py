"""Local image matting and framing. Never resolve model classes from a remote config."""
import io
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from chain.geometry import read, write
from chain.offline import verify
from .setup import TOOLS


def matte(base, out):
    import torch
    from torchvision import transforms
    from safetensors.torch import load_file
    from biref.birefnet import BiRefNet
    model = BiRefNet(bb_pretrained=False).eval()
    weights = load_file(TOOLS / 'biref/model.safetensors', device='cpu')
    model.load_state_dict(weights, strict=True)
    image = Image.open(base / 'cover.jpg').convert('RGB')
    prepare = transforms.Compose([transforms.Resize((768, 768)), transforms.ToTensor(),
        transforms.Normalize([.485, .456, .406], [.229, .224, .225])])
    with torch.inference_mode():
        prob = model(prepare(image)[None])[-1].sigmoid()[0]
        if not torch.isfinite(prob).all():
            raise ValueError('Predicción no válida')
        alpha = transforms.ToPILImage()(prob).resize(image.size, Image.Resampling.LANCZOS)
    area = float((np.asarray(alpha) >= 128).mean())
    if not .002 < area < .998:
        raise ValueError('Revisar máscara vacía o saturada')
    image.putalpha(alpha)
    image.save(out / 'recorte.png')
    return write(out, 'matte.json', dict(width=image.width, height=image.height, area=round(area, 5),
        size=768, tensors=len(weights), manual_review=True))


def frame(base, chain, out):
    import torch
    from pytorch3d.transforms import quaternion_to_matrix, matrix_to_quaternion, axis_angle_to_matrix
    stops = read(chain, 'walk.json')['stops']
    p = read(base, 'site.json')
    units = {u['n']: u for u in p['condos']}
    height = p['altura_nivel']*p['niveles']
    corners = torch.tensor([[[x, y, -s['front']] for x in units[s['n']]['x'] for y in (0., height)]
                            for s in stops], dtype=torch.float64)
    original = torch.tensor([s['pose']['position'] for s in stops], dtype=torch.float64)
    xyzw = torch.tensor([s['pose']['rotation'] for s in stops], dtype=torch.float64)
    basis = quaternion_to_matrix(xyzw.roll(1, 1))
    delta = torch.zeros_like(original, requires_grad=True)
    shift = torch.zeros(len(stops), 1, dtype=torch.float64, requires_grad=True)
    opt = torch.optim.Adam([delta, shift], lr=.025)
    # NDC, vertical field of view 42 degrees, narrowest layout 5:4.
    def project():
        rotation = basis @ axis_angle_to_matrix(delta)
        position = original + basis[:, :, 2]*shift*height
        local = (corners - position[:, None]) @ rotation
        depth = -local[:, :, 2:]
        points = local[:, :, :2]/depth.clamp_min(.1)/np.tan(np.deg2rad(21))
        points[:, :, 0] /= 1.25
        lower, upper = points.amin(1), points.amax(1)
        center, span = (lower+upper)*.5, (upper-lower)*.5
        loss = (center.square().sum(1)+(span.amax(1)-.62).square()
                + .05*delta.square().sum(1) + .008*shift[:, 0].square()).mean()
        return loss, position, rotation, points, depth
    initial = project()[0].item()
    for _ in range(110):
        opt.zero_grad()
        project()[0].backward()
        opt.step()
    with torch.no_grad():
        loss, pos, rot, projection, depth = project()
        peak = float(projection.abs().max())
        if not peak < .87 or not depth.min() > .1 or loss > initial+1e-6:
            raise ValueError('Alguna fachada quedó fuera del encuadre')
        poses = torch.cat([pos, matrix_to_quaternion(rot).roll(-1, 1)], dim=1).numpy()
    steps = 24
    text = io.StringIO()
    print(len(stops), steps, file=text)
    np.savetxt(text, poses, fmt='%.12g')
    raw = subprocess.check_output([TOOLS / 'track'], input=text.getvalue().encode(), timeout=20)
    samples = np.loadtxt(io.BytesIO(raw), ndmin=2)
    if (samples.shape != (1+steps*(len(stops)-1), 7) or not np.isfinite(samples).all()
            or not np.allclose(samples[::steps, :3], poses[:, :3], atol=1e-5)
            or not np.allclose(np.linalg.norm(samples[:, 3:], axis=1), 1, atol=1e-5)
            or not np.allclose(abs((samples[::steps, 3:]*poses[:, 3:]).sum(1)), 1, atol=1e-5)):
        raise ValueError('Pista de animación inválida')
    return write(out, 'track.json', dict(order=[s['n'] for s in stops], steps=steps,
        initial=initial, final=float(loss), max_ndc=peak, frames=samples.round(7).tolist()))


if __name__ == '__main__':
    verify()
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(TOOLS / 'libs'), str(TOOLS), str(TOOLS / '10')]
    import torch
    torch.set_num_threads(3)
    project, folder = map(Path, sys.argv[1:])
    frame(project / 'estate', project / 'chain', folder)
    matte(project / 'estate', folder)
