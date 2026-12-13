"""Single entry point for producing a mobile study from a project or a checked base."""
import shutil
import tempfile
from pathlib import Path

from chain.offline import isolate
from forge.run import build, verify_project
from plus.run import verify_project as verify_base


def deliver(project, source=None, reuse=None, demo=False, capture=None):
    isolate()
    if sum(p is not None for p in [source,reuse])>1:
        raise ValueError('Elige una fuente por versión')
    if (demo and capture) or ((demo or capture) and source is None):
        raise ValueError('El terreno solo se define al crear la escena')
    if project.is_symlink() or project.parent.is_symlink():
        raise ValueError('Destino externo')
    if project.exists():
        if source or reuse:
            raise FileExistsError('El proyecto ya existe. Elige otro nombre para la nueva versión.')
        return verify_project(project) if (project/'finish').exists() else build(project)
    if not source and not reuse:
        raise ValueError('Indica --source o --reuse para crear el estudio')
    project.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=project.parent) as tmp:
        work=Path(tmp)/project.name
        work.mkdir()
        if reuse:
            if reuse.is_symlink() or reuse.parent.is_symlink():
                raise ValueError('Proyecto externo')
            for stage in ('estate','chain','plus'):
                folder=reuse/stage
                if folder.is_symlink() or any(p.is_symlink() or not (p.is_dir() or p.is_file()) for p in folder.rglob('*')):
                    raise ValueError('La fuente contiene enlaces o archivos especiales')
            original=verify_base(reuse)
            for stage in ('estate','chain','plus'):
                shutil.copytree(reuse/stage,work/stage)
            if verify_base(work)!=original:
                raise ValueError('No se pudo reproducir el proyecto')
        else:
            from chain.pipeline import preflight,link
            from plus.run import build as extend
            from estate import produce
            preflight()
            produce(source,work)
            link(work,demo,capture)
            extend(work)
        receipt=build(work)
        if verify_project(work)!=receipt:
            raise ValueError('El proyecto no supera la comprobación final')
        if project.exists() or project.is_symlink():
            raise FileExistsError('El proyecto se modificó durante la ejecución')
        work.rename(project)
    return receipt
