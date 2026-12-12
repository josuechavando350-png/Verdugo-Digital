"""Survey the actual STEP and plot first-floor sections from the exported DXF."""
from pathlib import Path
import subprocess
import os
import tempfile
import shutil
import re
import numpy as np
import ezdxf


def bounds(path):
    import cadquery as cq
    shape = cq.importers.importStep(str(path)).val()
    box = shape.BoundingBox()
    return shape, [v/1000 for v in (box.xlen,box.ylen,box.zlen)]


def plan(s,base,out):
    from matplotlib.figure import Figure
    from matplotlib.patches import Polygon
    from matplotlib.backends.backend_pdf import FigureCanvasPdf
    shape, (w,d,h) = bounds(base/"model/master.step")
    doc = ezdxf.new("R2010",setup=True)
    doc.units = 6
    for name,color in [("LOSA",8),("CORTE",7),("COTAS",30),("ALTURA",30)]:
        doc.layers.add(name,color=color)
    space=doc.modelspace()
    # Horizontal cut 1.2 m above the datum, plus the full footprint of the base slab.
    slab_area=0
    for solid in shape.Solids():
        bb=solid.BoundingBox()
        floor=abs(bb.zmin)<.01
        if not floor and not bb.zmin < 1200 < bb.zmax:
            continue
        face=max(solid.Faces(), key=lambda f:f.Center().z)
        if floor:
            slab_area+=face.Area()/1e6
        wire=face.outerWire()
        pts=[]
        segments=[]
        for edge in wire:
            count=1 if edge.geomType()=="LINE" else 20
            positions=[edge.positionAt(i/count) for i in range(count+1)]
            segments.append(positions)
        # Orient the first edge against the next, preserving exact CAD corners.
        if min((segments[0][0]-p).Length for p in (segments[1][0],segments[1][-1]))<.001:
            segments[0].reverse()
        for positions in segments:
            if pts and (positions[-1]-pts[-1]).Length < (positions[0]-pts[-1]).Length:
                positions.reverse()
            pts.extend(positions[1:] if pts else positions)
        if pts and (pts[0]-pts[-1]).Length>.01:
            if s.building.outline:
                raise ValueError("Sección abierta en STEP")
            pts=[wire.positionAt(i/256) for i in range(256)]
        space.add_lwpolyline([(p.x/1000,p.y/1000) for p in (pts[:-1] if (pts[0]-pts[-1]).Length<.001 else pts)],
                             close=True,dxfattribs={"layer":"LOSA" if floor else "CORTE"})
    x=w/2
    for p1,p2,base_pt,angle in [((-x,d),(x,d),(0,d+1.25),0),
                                  ((x,0),(x,d),(x+1.25,0),90)]:
        dim=space.add_linear_dim(base=base_pt,p1=p1,p2=p2,angle=angle,
            dxfattribs={"layer":"COTAS"},override={"dimdec":3,"dimtxt":.22,"dimasz":.18})
        dim.render()
    space.add_text(f"ALTURA {h:.3f} m",height=.24,dxfattribs={"layer":"ALTURA"}).set_placement((-x,-1))
    doc.set_modelspace_vport(height=d+8,center=(0,d*.5))
    doc.saveas(out/"planta.dxf")
    reread=ezdxf.readfile(out/"planta.dxf")
    if reread.audit().errors:
        raise ValueError("DXF no válido")
    # Metres -> 10 mm on A3 at 1:100. Fixed axes, no tight-crop or auto-scaling.
    fig=Figure(figsize=(420/25.4,297/25.4),facecolor="white")
    FigureCanvasPdf(fig)
    ax=fig.add_axes([0,0,1,1],xlim=(0,42),ylim=(0,29.7))
    ax.set_axis_off()
    ox,oy=20.5,14.4-d/2
    dark="#18333b"
    accent="#af491a"
    def label(a,b,msg,size=10,**kw):
        ax.text(a,b,msg,fontsize=size,fontfamily="DejaVu Sans",va="center",**kw)
    for item in reread.modelspace().query("LWPOLYLINE"):
        slab=item.dxf.layer=="LOSA"
        points=np.array(item.get_points("xy"))+[ox,oy]
        ax.add_patch(Polygon(points,facecolor="#f3f0e9" if slab else dark,
                             edgecolor=dark,linewidth=.85,zorder=0 if slab else 1))
    def tick(X,Y):
        ax.plot([X-.11,X+.11],[Y-.11,Y+.11],color=accent,lw=.8)
    for dim in reread.modelspace().query("DIMENSION"):
        a,b=dim.dxf.defpoint2,dim.dxf.defpoint3
        tx,ty=dim.dxf.defpoint.x+ox,dim.dxf.defpoint.y+oy
        vertical=dim.dxf.angle==90
        ends=[(tx,p.y+oy) if vertical else (p.x+ox,ty) for p in (a,b)]
        ax.plot(*zip(*ends),color=accent,lw=.65)
        for (xx,yy),pt in zip(ends,(a,b)):
            tick(xx,yy)
            ax.plot([pt.x+ox,xx],[pt.y+oy,yy],color=accent,lw=.4)
        mx,my=np.mean(ends,axis=0)
        label(mx+(.43 if vertical else 0),my+(0 if vertical else .37),
              f"{dim.get_measurement():.3f} m",12,color=accent,ha="center",rotation=90 if vertical else 0)
    label(2,27.55,"NEXUS   /   3D STUDIO",13,color=dark,weight="bold")
    label(40,27.55,"COSTA     /     PLANTA DE ACCESO                                     A–01",12,ha="right",color=accent)
    ax.plot([2,40],[26.74]*2,color=dark,lw=.7)
    if not s.building.outline:
        label(ox,oy+1.03,"T E R R A Z A     /     M A R",9,color=accent,ha="center")
    label(ox,oy-1.15,"VOLUMEN CONCEPTUAL   ·   SIN DISTRIBUCIÓN INTERIOR",9,color=dark,ha="center")
    label(38,17.15,"N",11,ha="center",color=dark)
    ax.annotate("",(38,16.75),(38,14.6),arrowprops={"arrowstyle":"-|>","color":dark})
    ax.plot([2,40],[3.45]*2,color=dark,lw=.7)
    label(2,2.5,"HUELLA DE LOSA",9,color=accent)
    label(2,1.55,f"{slab_area:.2f} m²",13,color=dark)
    label(11,2.5,"ALTURA TOTAL",9,color=accent)
    label(11,1.55,f"{h:.3f} m",13,color=dark)
    label(18,2.5,"NIVELES",9,color=accent)
    label(18,1.55,str(s.building.levels),13,color=dark)
    label(40,2.5,"A3   /   1:100   /   COTAS EN METROS",10,ha="right",color=dark)
    label(40,1.55,"EJERCICIO FICTICIO   ·   NO APTO PARA CONSTRUCCIÓN",10,ha="right",color=accent)
    fig.savefig(out/"planta.pdf",metadata={"CreationDate":None})
    fig.savefig(out/"planta.png",dpi=95)
    return dict(footprint_m2=slab_area,step_dimensions_m=[w,d,h],dxf_audit_errors=0)


def sheet(s,base,out):
    import qrcode
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        p=Path(tmp)
        shutil.copy(base/"render/coast.png",p/"image.png")
        shutil.copy(base/"plan-out/planta.png",p/"plan.png")
        link=os.environ.get("N3D_TOUR","")
        footer="Recorrido local · disponible en el paquete web"
        if link:
            if not re.fullmatch(r"https://[A-Za-z0-9.-]+/[A-Za-z0-9_./-]*",link):
                raise ValueError("Se requiere una URL pública HTTPS sin parámetros")
            qrcode.make(link).save(p/"qr.png")
            footer='#image("qr.png",width:26mm)  Recorrido 3D'
        b=s.building
        content=f'''
#set page(width: 420mm,height: 297mm,margin: 15mm)
#set text(font: "Libertinus Serif", fill: rgb("#173037"), size: 13pt)
#text(size: 18pt,weight:"bold")[NEXUS   /   3D STUDIO] #h(1fr) COSTA     /     ESTUDIO DE VOLUMEN      01
#line(length: 100%, stroke: 0.6pt)
#v(6mm)
#grid(columns:(244mm,134mm),gutter:12mm,[
 #image("image.png",width:100%)
 #v(4mm)
 #text(size:35pt)[Residencia frente al mar]
 #v(2mm)
 #text(size:16pt)[{b.levels} niveles   ·   {b.width:.3f} × {b.depth:.3f} m   ·   Altura de {b.height:.3f} m]
 #v(5mm)
 Estudio conceptual con terrazas, celosías de madera y alberca. Las dimensiones corresponden a la envolvente del edificio. El paisaje ilustra una propuesta de ambientación.
],[
 #text(size:17pt)[Planta de acceso]
 #image("plan.png",width:100%)
 #v(4mm)
 #text(fill: rgb("#a84319"))[01    /    MODELO PARAMÉTRICO]
 #v(2mm)
 El plano anexo conserva la escala de impresión. Esta vista reducida sirve solo como referencia gráfica.
 #v(10mm)
 {footer}
])
#place(bottom+left, text(size:11pt)[EJERCICIO FICTICIO    /    SIN VALIDEZ CONSTRUCTIVA])
'''
        (p/"sheet.typ").write_text(content)
        subprocess.run(["typst","compile","--root",str(p),str(p/"sheet.typ"),str(out/"lamina.pdf")],check=True,timeout=60)
