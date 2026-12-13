"""One gross space per module and floor, no claim of construction BIM."""
from .geometry import read,write
import numpy as np

def build(base,out):
    import openstudio as os
    import ifcopenshell as ifc
    from ifcopenshell import api
    data=read(base,'site.json')
    house=os.model.Model()
    model=ifc.file(schema='IFC4')
    def call(action,**args):
        return api.run(action,model,**args)
    def root(kind,name):
        return call('root.create_entity',ifc_class=kind,name=name)
    def add(kind,name,parent):
        item=root(kind,name)
        call('aggregate.assign_object',products=[item],relating_object=parent)
        return item
    project=root('IfcProject','Concept')
    unit=call('unit.add_si_unit',unit_type='LENGTHUNIT')
    call('unit.assign_unit',units=[unit])
    space=call('context.add_context',context_type='Model')
    body=call('context.add_context',context_type='Model',context_identifier='Body',target_view='MODEL_VIEW',parent=space)
    building=add('IfcBuilding','01',add('IfcSite','Local',project))
    h=data['altura_nivel']
    zones=[]
    spaces=os.model.SpaceVector()
    for i in range(data['niveles']):
        level=add('IfcBuildingStorey',f'P{i+1}',building)
        level.Elevation=i*h
        for u in data['condos']:
            x,X=u['x']
            y,Y=u['y']
            w,d=X-x,Y-y
            name=f"C{u['n']:02d}-P{i+1}"
            item=add('IfcSpace',name,level)
            # All axes in IFC and OSM are Z up.
            rep=call('geometry.add_slab_representation',context=body,depth=h,
                     polyline=[(0.,0.),(w,0.),(w,d),(0.,d),(0.,0.)])
            call('geometry.assign_representation',product=item,representation=rep)
            t=np.eye(4)
            t[:3,3]=[x,y,i*h]
            call('geometry.edit_object_placement',product=item,matrix=t,is_si=True)
            ring=os.Point3dVector()
            for a,b in [(x,y),(x,Y),(X,Y),(X,y)]:
                ring.append(os.Point3d(a,b,i*h))
            room=os.model.Space.fromFloorPrint(ring,h,house).get()
            room.setName(name)
            zone=os.model.ThermalZone(house)
            zone.setName('Z-'+name)
            room.setThermalZone(zone)
            spaces.append(room)
            if abs(room.floorArea()-w*d)>1e-5 or abs(room.volume()-h*w*d)>1e-4:
                raise ValueError('La envolvente no coincide')
            zones.append(dict(id=name,n=u['n'],floor=i+1,area_m2=round(w*d,5),volume_m3=round(room.volume(),5)))
    os.model.matchSurfaces(spaces)
    model.write(str(out/'zones.ifc'))
    path=os.path(str(out/'zones.osm'))
    house.save(path,True)
    check=os.model.Model.load(path).get()
    if len(check.getThermalZones())!=len(zones) or len(ifc.open(str(out/'zones.ifc')).by_type('IfcSpace'))!=len(zones):
        raise ValueError('Se perdieron zonas')
    return write(out,'zones.json',zones)
