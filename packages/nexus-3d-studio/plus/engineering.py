"""Conceptual IDS acceptance criteria and a kinetic facade study for the web model."""
from collections import Counter
from itertools import combinations
import math
import subprocess
import sys
import xml.etree.ElementTree as ET
from shapely.geometry import Polygon
from shapely.affinity import rotate
from chain.geometry import read, write
from .setup import TOOLS


def compare_names(names, expected):
    if not expected or Counter(names) != Counter(expected) or len(set(expected)) != len(expected):
        raise ValueError('Faltan espacios IFC o hay nombres duplicados')


def ids(project, out):
    import ifcopenshell
    model = read(project / 'estate', 'site.json')
    expected = [f"C{u['n']:02d}-P{level+1}" for level in range(model['niveles']) for u in model['condos']]
    source = ifcopenshell.open(str(project / 'chain/zones.ifc'))
    if source.schema != 'IFC4':
        raise ValueError('El control de nombres requiere IFC4')
    names = [v.Name for v in source.by_type('IfcSpace')]
    compare_names(names, expected)
    values = ''.join(f'<xs:enumeration value="{v}"/>' for v in expected)
    spec = out / 'espacios.ids'
    spec.write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<ids xmlns="http://standards.buildingsmart.org/IDS" xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
  xsi:schemaLocation="http://standards.buildingsmart.org/IDS http://standards.buildingsmart.org/IDS/1.0/ids.xsd">
  <info><title>Control interno de espacios de la maqueta</title></info>
  <specifications>
    <specification name="Nombres de módulos por nivel" ifcVersion="IFC4" identifier="VD3D-01">
      <applicability minOccurs="1" maxOccurs="unbounded">
        <entity><name><simpleValue>IFCSPACE</simpleValue></name></entity>
      </applicability>
      <requirements>
        <attribute cardinality="required">
          <name><simpleValue>Name</simpleValue></name>
          <value><xs:restriction base="xs:string">{values}</xs:restriction></value>
        </attribute>
      </requirements>
    </specification>
  </specifications>
</ids>
''')
    check = subprocess.check_output([TOOLS / 'runtime/dotnet', TOOLS / 'tools/net8.0/any/ids-tool.dll',
                                     'audit', spec], timeout=60, stderr=subprocess.STDOUT)
    if b'Completed with status: Ok.' not in check or b'Ids1_0' not in check:
        raise ValueError('No se pudo validar la especificación IDS')
    compare_names(names, [x.attrib['value'] for x in ET.parse(spec).iter('{http://www.w3.org/2001/XMLSchema}enumeration')])
    return write(out, 'ids.json', dict(schema=source.schema, specification='IDS 1.0',
                                      scope='IfcSpace.Name', status='Ok', matched=len(names)))


def trajectory(width, depth, height):
    import pychrono as c
    system = c.ChSystemNSC()
    anchor = c.ChBody()
    anchor.SetFixed(True)
    system.Add(anchor)
    panel = c.ChBodyEasyBox(width, depth, height, 570., False, False)
    system.Add(panel)
    motor = c.ChLinkMotorRotationAngle()
    motor.Initialize(panel, anchor, c.ChFramed(c.ChVector3d(0,0,0)))
    motor.SetAngleFunction(c.ChFunctionConstAcc(math.radians(60), .25, .75, 2.))
    system.AddLink(motor)
    angles, loads = [], []
    for k in range(481):
        if k:
            system.DoStepDynamics(1/240)
        loads.append(abs(motor.GetMotorTorque()))
        if k % 4 == 0:
            angles.append(round(math.degrees(motor.GetMotorAngle()), 5))
    if not 59.9 < angles[-1] < 60.1 or angles != sorted(angles) or not 0 < max(loads) < 1e4:
        raise ValueError('Movimiento no válido')
    return angles, round(max(loads), 6)


def clearance(panels, obstacles, angles):
    # Parallel, vertical rigid fins. The Z overlap is filtered before this 2D test.
    for index, angle in enumerate(angles):
        moving = [rotate(shape, angle) for shape in panels]
        if (any(a.intersects(b) for a, b in combinations(moving, 2))
                or any(a.intersects(b) for a in moving for b in obstacles)):
            if index == 0:
                raise ValueError('La celosía ya se solapa en el plano')
            return index-1
    return len(angles)-1


def mechanism(estate, out):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(TOOLS / 'lib/python3.12/site-packages'))
    pieces = read(estate, 'parts.json')
    model = read(estate, 'site.json')
    blocks = [Polygon(piece['ring']) for piece in pieces]
    banks, tracks, samples = [], {}, {}
    for u in model['condos']:
        for level in range(model['niveles']):
            floor = model['altura_nivel']*level+(.16 if level == 0 else 0)
            indices = [i for i, p in enumerate(pieces) if p['n'] == u['n'] and p['material'] == 'timber'
                       and abs(p['z0']-floor) < 1e-5 and p['ring'][2][1] < u['y'][0]-.01]
            if len(indices) != 7:
                raise ValueError('Revisar despiece de celosías')
            first = pieces[indices[0]]
            x, y, X, Y = blocks[indices[0]].bounds
            dimensions = (round(X-x, 5), round(Y-y, 5), round(first['z1']-first['z0'], 5))
            if dimensions not in samples:
                samples[dimensions] = trajectory(*dimensions)
            angles, torque = samples[dimensions]
            panels = [blocks[i] for i in indices]
            nearby = [blocks[i] for i, p in enumerate(pieces) if i not in indices
                      and p['z1'] > floor+.0001 and p['z0'] < first['z1']-.0001
                      and any(b.distance(blocks[i]) < .14 for b in panels)]
            signature = tuple(round(a-x if i%2 == 0 else a-y, 6)
                              for shape in panels+nearby for i, a in enumerate(shape.bounds))
            if signature not in tracks:
                tracks[signature] = clearance(panels, nearby, angles)
            limit = tracks[signature]
            banks.append(dict(n=u['n'], level=level+1, indices=indices, limit=limit,
                              stop_deg=angles[limit], peak_free_nm=torque))
    if not samples or len({tuple(v[0]) for v in samples.values()}) != 1:
        raise ValueError('No hay una curva de motor común')
    return write(out, 'motion.json', dict(banks=banks, angles=angles, seconds=2, hz=60,
        density_kg_m3=570, checked='sampled', physical_validation=False))
