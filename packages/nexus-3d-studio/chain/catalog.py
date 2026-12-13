"""Exercise read-only endpoints without binding ports or making outbound requests."""
import asyncio
import json
from .geometry import read,write

def cards(base,rows):
    import pdfplumber
    from matplotlib.font_manager import findfont
    from fontTools.ttLib import TTFont
    font=TTFont(findfont("DejaVu Sans"))
    cmap=font.getBestCmap()
    with pdfplumber.open(base/'fichas.pdf') as book:
        if len(book.pages)!=len(rows)+2:
            raise ValueError('Revisar páginas del libro')
        for page,row in zip(book.pages[1:-1],rows,strict=True):
            text=page.extract_text()
            title=f"Condo {row['n']:02d}"
            if (title not in text or not all(ord(c) in cmap for c in title+' m²')
                or not all(f"{row[k]:.2f}" in text for k in ['interior_m2','terraza_m2','huella_m2'])):
                raise ValueError('Las fichas no coinciden con el informe')
            row['page']=page.page_number

async def export(rows):
    from fastapi import FastAPI,HTTPException
    app=FastAPI(title="Estudio local",docs_url=None,redoc_url=None)
    @app.get('/units/{ident}')
    def unit(ident:int):
        if ident not in rows:
            raise HTTPException(404)
        return rows[ident]
    async def call(ident,expected):
        messages=[]
        async def receive():
            return dict(type='http.request',body=b'',more_body=False)
        async def send(data):
            messages.append(data)
        await app(dict(type='http',method='GET',path='/units/'+str(ident),headers=[],query_string=b'',
                       scheme='http',http_version='1.1'),receive,send)
        if messages[0]['status']!=expected:
            raise ValueError('Contrato local incorrecto')
        return json.loads(messages[-1]['body'])
    await call(-1,404)
    await call('x',422)
    return [await call(n,200) for n in rows],app.openapi()

def notebook(out,rows):
    import nbformat as nb
    from kagglesdk.kernels.types.kernels_api_service import ApiKernelMetadata
    # Use only anonymized quality measurements. No submission, log-in or remote dataset.
    m=ApiKernelMetadata()
    m.title='Revisión de siluetas'
    m.language='python'
    m.kernel_type='notebook'
    m.is_private=True
    m.enable_gpu=False
    m.enable_internet=False
    data=json.loads(ApiKernelMetadata.to_json(m))
    if not data.get('isPrivate') or data.get('enableInternet'):
        raise ValueError('Metadatos incompatibles')
    scores=[float(row['iou']) for row in rows]
    report=nb.v4.new_notebook(cells=[nb.v4.new_markdown_cell('# Acuerdo visual aproximado\nValores bajos requieren revisar las siluetas.'),
        nb.v4.new_code_cell('scores = '+repr(scores)+'\nprint("Media", sum(scores)/len(scores))\nprint("Menores a 0.5", sum(x<.5 for x in scores))')])
    nb.validate(report)
    nb.write(report,out/'review.ipynb')
    write(out,'notebook-request.json',data)

def build(base,out):
    rows=read(base,'audit.json')['por_modulo_y_planta']
    cards(base,rows)
    for row in rows:
        def find(file,key):
            return next(u for u in read(out,file)[key] if u['n']==row['n'])
        row.update(find('layout.json','units'))
        row['iou']=find('masks/masks.json','units')['iou']
        row['view']=[v['open_pct'] for v in read(out,'light.json')['visibility'] if v['n']==row['n']]
    result,schema=asyncio.run(export({u['n']:u for u in rows}))
    if result!=rows:
        raise ValueError('Catálogo alterado')
    notebook(out,result)
    digits(out)
    write(out,'api.json',schema)
    write(out,'catalog.json',result)
    import shutil,subprocess
    from pathlib import Path
    shutil.copyfile(Path(__file__).with_name('sheet.typ'),out/'sheet.typ')
    subprocess.run(['typst','compile','sheet.typ','review.pdf'],cwd=out,check=True,timeout=45)
    return result


def digits(out):
    """Original seven-segment numerals. No external font in the 3D annotations."""
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    fb=FontBuilder(1000,isTTF=True)
    names=['.notdef','space']+[f'd{i}' for i in range(10)]
    fb.setupGlyphOrder(names)
    fb.setupCharacterMap({32:'space',**{48+i:f'd{i}' for i in range(10)}})
    parts={'a':(105,720,455,800),'g':(105,360,455,440),'d':(105,0,455,80),
           'f':(20,445,100,715),'b':(460,445,540,715),'e':(20,85,100,355),'c':(460,85,540,355)}
    glyphs={}
    for name,pattern in zip(names,['','','abcdef','bc','abged','abgcd','fgbc','afgcd','afgecd','abc','abcdefg','abcdfg'],strict=True):
        pen=TTGlyphPen(None)
        for key in pattern:
            x,y,X,Y=parts[key]
            pen.moveTo((x,y))
            for q in [(x,Y),(X,Y),(X,y)]:
                pen.lineTo(q)
            pen.closePath()
        glyphs[name]=pen.glyph()
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n:(610,getattr(g,'xMin',0)) for n,g in glyphs.items()})
    fb.setupHorizontalHeader(ascent=900,descent=-100)
    fb.setupNameTable({'familyName':'Studio Digits','styleName':'Regular'})
    fb.setupOS2(sTypoAscender=900,sTypoDescender=-100,usWinAscent=900,usWinDescent=100)
    fb.setupPost()
    fb.save(out/'digits.ttf')
