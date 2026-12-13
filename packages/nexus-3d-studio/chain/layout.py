"""Dimension-based matches, a terrace furnishing study and two numerical checks."""
import numpy as np
from .geometry import read,write

def seats(u):
    from ortools.sat.python import cp_model
    import ipctk
    x,X=u['x']
    y,Y=u['terraza_desde'],u['y'][0]
    # 50 cm mock-ups with a 15 cm gap. Keep a continuous strip clear by the door.
    candidates=[(a,b) for b in np.arange(y+.45,Y-.84,.65) for a in np.arange(x+.45,X-.44,.15)]
    if not candidates:
        return []
    problem=cp_model.CpModel()
    chosen=[problem.new_bool_var(str(i)) for i in range(len(candidates))]
    for i,(a,b) in enumerate(candidates):
        for j,(c,d) in enumerate(candidates[:i]):
            if abs(a-c)<.649 and abs(b-d)<.649:
                problem.add(chosen[i]+chosen[j]<=1)
    problem.maximize(sum(chosen))
    solver=cp_model.CpSolver()
    solver.parameters.num_workers=1
    solver.parameters.max_time_in_seconds=5
    if solver.solve(problem)!=cp_model.OPTIMAL:
        raise ValueError('Sin óptimo certificado para la cuadrícula')
    ring=np.array([(x,y),(X,y),(X,Y),(x,Y),(x,y)])
    result=[]
    for bit,xy in zip(chosen,candidates,strict=True):
        if solver.value(bit):
            gap=np.sqrt(min(ipctk.point_edge_distance(np.array(xy),a,b) for a,b in zip(ring,ring[1:])))-.25
            if gap<.18:
                raise ValueError('Objeto junto al borde')
            result.append([round(v,4) for v in xy])
    return result

def settle(blocks):
    import mujoco as mj
    if not blocks:
        raise ValueError('Sin muebles que simular')
    bodies=''.join(f'<body pos="{x} {y} .85"><freejoint/><geom type="box" size=".25 .25 .225"/></body>'
                   for x,y in blocks)
    model=mj.MjModel.from_xml_string('<mujoco><worldbody><geom type="plane" size="0 0 1"/>'+bodies+'</worldbody></mujoco>')
    d=mj.MjData(model)
    mj.mj_step(model,d,nstep=800)
    delta=np.abs(d.xpos[1:,:3]-np.array([[x,y,.225] for x,y in blocks])).max()
    if delta>.004 or d.ncon<len(blocks):
        raise ValueError('Posición final fuera de tolerancia')
    return round(float(delta),6)

def bench(width):
    # Reference strip on the scale model for a regression against a known solution,
    # never an estimate of structural strength.
    from Pynite import FEModel3D
    l=width/100
    model=FEModel3D()
    model.add_node('A',0,0,0)
    model.add_node('B',l,0,0)
    model.add_material('Demo',2e9,8e8,.25,1e4)
    I=.01*.002**3/12
    model.add_section('Rect',.01*.002,.002*.01**3/12,I,I)
    model.add_member('Strip','A','B','Demo','Rect')
    model.def_support('A',True,True,True,True,True,True)
    model.add_node_load('B','FY',-.01)
    model.analyze_linear()
    expected=.01*l**3/(3*2e9*I)
    error=abs(-model.nodes['B'].DY['Combo 1']/expected-1)
    if error>1e-5:
        raise ValueError('Error al comprobar la tira de prueba')
    return float(error)

def build(base,out):
    import faiss
    import pyceres as ce
    site=read(base,'site.json')
    units=site['condos']
    zones=read(out,'zones.json')
    vectors=np.array([[u['x'][1]-u['x'][0],u['y'][1]-u['y'][0],u['y'][0]-u['terraza_desde']] for u in units],'float32')
    index=faiss.IndexFlatL2(3)
    index.add(vectors)
    faiss.write_index(index,str(out/'layouts.faiss'))
    _,matches=index.search(vectors,min(3,len(units)))
    # Least-squares fit of a typical module for a physical scale mock-up.
    common=vectors[0].astype('float64')
    prob=ce.Problem()
    for v in vectors:
        prob.add_residual_block(ce.factors.NormalPrior(v.astype(float),np.eye(3)),None,[common])
    sol=ce.SolverSummary()
    ce.solve(ce.SolverOptions(),prob,sol)
    if not sol.IsSolutionUsable() or not np.allclose(common,vectors.mean(0),atol=1e-4):
        raise ValueError('Error al ajustar el módulo tipo')
    items=[]
    for u,row in zip(units,matches,strict=True):
        same=[units[i]['n'] for i in row if units[i]['n']!=u['n']][:2]
        items.append(dict(n=u['n'],seats=seats(u),similar=same,zones=[z['id'] for z in zones if z['n']==u['n']]))
    blocks=[xy for u in items for xy in u['seats']]
    return write(out,'layout.json',dict(units=items,objects=len(blocks),settling_error_m=settle(blocks),
        template_mm_1_100=np.round(common*10,3).tolist(),test_strip_relative_error=bench(float(common[0]))))
