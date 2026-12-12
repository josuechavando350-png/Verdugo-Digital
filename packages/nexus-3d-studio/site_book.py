"""A3 dimensional plan, A4 module sheets and private review log. All data stay local."""
from urllib.parse import quote
import json
import numpy as np
import ezdxf
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle,Polygon
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.image import imread
import qrcode
import pypdfium2 as pdf

INK="#183c3b"
GOLD="#9a542a"
SAND="#f4f1e8"
MUTED="#536764"
STATUS={"disponible":"#226d56","apartado":"#9e6229","vendido":"#984c43"}


def floor(s,report,root):
    doc=ezdxf.new("R2010",setup=True)
    doc.units=6
    ms=doc.modelspace()
    for name,c in [('PREDIO',7),('MODULOS',3),('TERRAZA',4),('COMUN',8),('AGUA',5),('COTAS',30),('NOTAS',7)]:
        doc.layers.add(name,color=c)
    def ring(points,layer):
        ms.add_lwpolyline(points,close=True,dxfattribs={"layer":layer})
    def label(x,y,value,size=.38):
        ms.add_text(value,height=size,dxfattribs={"layer":"NOTAS"}).set_placement((x,y))
    ring(s.terreno.poligono,"PREDIO")
    for u in s.condos:
        a,b=u.x
        y,Y=u.y
        ring(list(u.shape.exterior.coords)[:-1],"MODULOS")
        ring([(a,u.terraza_desde),(b,u.terraza_desde),(b,y),(a,y)],"TERRAZA")
        label(a+.25,(y+Y)/2,f"{u.n:02d}")
        ms.add_linear_dim(base=(a,Y+.5),p1=(a,Y),p2=(b,Y),angle=0,dxfattribs={"layer":"COTAS"},
                         override={"dimdec":3,"dimtxt":.18,"dimasz":.1}).render()
    for part in (s.lobby,s.amenidades,*s.alberca):
        ring(list(part.shape.exterior.coords)[:-1],"AGUA" if part in s.alberca else "COMUN")
    w=s.terreno.frente
    ms.add_linear_dim(base=(0,-1),p1=(0,0),p2=(w,0),angle=0,dxfattribs={"layer":"COTAS"},
                      override={"dimdec":3,"dimtxt":.27,"dimasz":.2}).render()
    label(.1,-2.3,"MAR  /  ANTEPROYECTO APROXIMADO  /  NO CONSTRUIR",.47)
    doc.set_modelspace_vport(height=38,center=(w/2,12))
    doc.saveas(root/"conjunto.dxf")
    check=ezdxf.readfile(root/"conjunto.dxf")
    if check.audit().errors or check.units!=6:
        raise ValueError("Error en DXF")
    actual=[d.get_measurement() for d in check.modelspace().query('DIMENSION')]
    target=[u.x[1]-u.x[0] for u in s.condos]+[w]
    error=float(np.max(np.abs(np.asarray(actual)-target))*1000)
    if error>1:
        raise ValueError("Medida DXF discordante")
    fig=Figure(figsize=(420/25.4,297/25.4))
    # 1:150 for a 40 m front, 1:200 or a larger divisor for larger sites.
    d=max(q[1] for q in s.terreno.poligono)
    scale=max(150,50*int(np.ceil(max(w/.34,d/.198)/50)))
    k=1000/scale
    a=fig.add_axes([0,0,1,1],xlim=(0,420),ylim=(0,297))
    a.set_axis_off()
    tx=lambda x,y,v,fs=11,col=INK,**kw:a.text(x,y,v,fontsize=fs,color=col,va='center',parse_math=False,**kw)
    tx(18,277,s.proyecto,19,weight='bold')
    tx(402,277,'A–01   /   ESTUDIO DE CONJUNTO',12,GOLD,ha='right')
    a.plot([18,402],[266]*2,color=INK,lw=.65)
    ox,oy=210-k*w/2,63
    a.add_patch(Polygon(np.array(s.terreno.poligono)*k+[ox,oy],fc=SAND,ec=INK,lw=1.2))
    def rect(part,label,fill,col=INK,rot=0):
        x,y,X,Y=part.shape.bounds
        a.add_patch(Rectangle((ox+k*x,oy+k*y),k*(X-x),k*(Y-y),fc=fill,ec='white',lw=1))
        if label:
            tx(ox+k*(x+X)/2,oy+k*(y+Y)/2,label,10,col,ha="center",rotation=rot)
    rect(s.lobby,"Lobby","#dcc5a2",rot=90)
    rect(s.amenidades,"Amenidades","#dcc5a2",rot=90)
    for j,r in enumerate(s.alberca):
        rect(r,"Alberca" if not j else "","#7eb7bd",rot=90)
    for r in s.condos:
        x,X=r.x
        y,Y=r.y
        rect(r,f"{r.n:02d}",INK,"white")
        a.add_patch(Rectangle((ox+k*x,oy+k*r.terraza_desde),(X-x)*k,(y-r.terraza_desde)*k,fc="#bd9161",ec="white"))
        tx(ox+k*(x+X)/2,oy+k*Y+4,f"{X-x:.2f}",9,ha="center")
        tx(ox+k*(x+X)/2,oy+k*(y+2),f"{Y-y:.2f}",9,"white",ha="center",rotation=90)
    a.plot([ox,ox+w*k],[oy-6]*2,color=GOLD,lw=.8)
    for x in (ox,ox+w*k):
        a.plot([x-1.7,x+1.7],[oy-7.7,oy-4.3],color=GOLD,lw=.9)
    tx(210,oy-12,f"FRENTE AL MAR     /     {w:.3f} m",11,GOLD,ha="center")
    if report["advertencias"]:
        tx(210,oy-20,"Hay interferencias pendientes de revisión. Consultar la hoja de control.",10,GOLD,ha="center")
    a.plot([18,402],[33]*2,color=INK,lw=.65)
    tx(18,23,f"Área de terreno    {report['terreno_m2']:.4f} m²    /    {s.niveles} niveles    /    Altura nominal    {report['altura_m']:.2f} m")
    tx(402,23,f"METROS    /    A3    /    1:{scale} AL 100 %",11,ha="right")
    tx(18,12,"Medidas proporcionadas como aproximaciones. El origen está en la esquina izquierda del frente al mar.",10,MUTED)
    tx(402,12,"SIN VALIDEZ CONSTRUCTIVA",10,GOLD,ha="right")
    fig.savefig(root/"planta.pdf",metadata={"CreationDate":None})
    return fig,dict(dxf_max_mm=error,scale=scale,dimensions=len(target))


def book(s,audit,root):
    import cv2
    planar,metrics=floor(s,audit,root)
    cover=imread(root/"cover.jpg")
    def page():
        fig=Figure(figsize=(210/25.4,297/25.4),facecolor='#fcfaf5')
        ax=fig.add_axes([0,0,1,1],xlim=(0,210),ylim=(0,297))
        ax.set_axis_off()
        def label(x,y,v,size=11,col=INK,**kwargs):
            ax.text(x,y,v,fontsize=size,color=col,va='center',parse_math=False,**kwargs)
        label(14,280,s.proyecto,17,weight='bold')
        label(196,280,s.zona.upper()+"   /   ESTUDIO",9,GOLD,ha="right")
        ax.plot([14,196],[272]*2,color=INK,lw=.6)
        ax.plot([14,196],[22]*2,color=INK,lw=.6)
        label(14,14,"ESTUDIO CONCEPTUAL     /     DATOS DE PRUEBA     /     SIN VALIDEZ COMERCIAL NI CONSTRUCTIVA",8,GOLD)
        return fig,ax,label
    checked=0
    with PdfPages(root/"fichas.pdf",metadata={"CreationDate":None}) as pages:
        pages.savefig(planar)
        for u,rec in zip(s.condos,audit['por_modulo_y_planta'],strict=True):
            fig,a,t=page()
            a.imshow(cover,extent=(14,196,162,264.375),aspect="auto")
            t(14,151,"MÓDULO   /   ESTUDIO POR PLANTA",9,GOLD)
            t(14,135,f"Condo {u.n:02d}",30,fontfamily="DejaVu Serif")
            t(196,148,u.estatus.capitalize(),12,STATUS[u.estatus],ha="right",weight="bold")
            t(196,135,f"${u.precio:,} MXN" if u.precio else "Precio por confirmar",13,ha="right")
            for i,(key,label) in enumerate([("interior_m2","Interior bruto"),("terraza_m2","Terraza"),("huella_m2","Huella total")]):
                t(14+62*i,117,label,10,MUTED)
                t(14+62*i,107,f"{rec[key]:.2f} m²",17)
            a.plot([14,196],[97]*2,color='#bcc6bd',lw=.7)
            t(14,87,"Localización en el conjunto",11,weight="bold")
            k=min(110/s.terreno.frente,50/max(v[1] for v in s.terreno.poligono))
            a.add_patch(Polygon(np.array(s.terreno.poligono)*k+[14,31],fc=SAND,ec=INK,lw=.75))
            for r in s.condos:
                a.add_patch(Rectangle((14+k*r.x[0],31+k*r.terraza_desde),k*(r.x[1]-r.x[0]),k*(r.y[1]-r.terraza_desde),
                                      facecolor=GOLD if r.n==u.n else "#97aea7",ec="#fff"))
            for r in s.alberca:
                a.add_patch(Polygon(np.array(r.shape.exterior.coords)*k+[14,31],fc="#508c96"))
            t(69,27,"MAR",8,MUTED,ha='center')
            t(132,87,f"Frente interior de {u.x[1]-u.x[0]:.2f} m",10)
            t(132,80,f"Fondo interior de {u.y[1]-u.y[0]:.2f} m",10)
            t(132,73,f"Terraza de {u.y[0]-u.terraza_desde:.2f} m de fondo",10)
            t(132,66,"Áreas aproximadas sin descontar muros.",8,MUTED)
            if s.whatsapp_ventas:
                link='https://wa.me/'+s.whatsapp_ventas[1:]+'?text='+quote(f'Informes del condo {u.n:02d}')
                code=np.asarray(qrcode.make(link).convert("L"))
                if cv2.QRCodeDetector().detectAndDecode(code)[0]!=link:
                    raise ValueError("QR ilegible")
                checked+=1
                a.imshow(code,extent=(132,164,27,59),cmap="gray",interpolation="none",aspect="auto")
                t(166,45,"WhatsApp",9)
                t(166,39,"de ventas",9)
            pages.savefig(fig)
        fig,a,t=page()
        t(14,254,"Por confirmar con "+s.responsable,22,fontfamily="DejaVu Serif")
        t(14,240,"Antes de sustituir los datos de prueba y compartir la maqueta con clientes.",10,MUTED)
        rows=[
            ("01    Linderos y coordenadas","Plano aprobado, datum, orientación, límites y posición real de la costa."),
            ("02    Alberca y amenidades","Confirmar dónde termina el agua y empieza el área de amenidades."),
            ("03    Inventario por nivel","Validar si cada módulo se vende completo o se subdivide por piso. Confirmar claves."),
            ("04    Superficies","Verificar muros, vanos, áreas privativas, terrazas y altura de cubierta."),
            ("05    Fachada y paisaje","Validar acabados, vegetación, desniveles y encuadres contra fotos autorizadas."),
            ("06    Comercialización","Confirmar precios, moneda, vigencia, estatus, número de ventas y permiso de publicación."),
            ("07    Captura y escala","Video continuo de unos dos minutos, vistas solapadas y una distancia medida."),
            ("08    Aceptación","Mediciones de control independientes y prueba en Android físico antes de publicar.")]
        for j,(head,desc) in enumerate(rows):
            t(14,222-j*22,head,12,weight='bold')
            t(14,214-j*22,desc,9.6,MUTED)
        for j,issue in enumerate(audit['advertencias'][:2]):
            if "elementos" in issue:
                t(14,43-j*8,"Interferencia de "+" y ".join(issue["elementos"])+f"   /   {issue['traslape_m2']:.4f} m²",10,GOLD)
        t(14,28,"La profundidad estimada por IA no valida cotas ni sustituye el levantamiento del lugar.",9,GOLD)
        pages.savefig(fig)
    with pdf.PdfDocument(root/"fichas.pdf") as doc:
        if len(doc)!=len(s.condos)+2:
            raise ValueError("Fichas incompletas")
        for i,u in enumerate(s.condos,1):
            page=doc[i]
            text=page.get_textpage()
            if f"Condo {u.n:02d}" not in text.get_text_bounded():
                raise ValueError("Identificador ausente")
            text.close()
            page.close()
        metrics.update(pages=len(doc),codes=checked)
    return metrics
