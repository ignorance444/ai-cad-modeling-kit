"""Binary print files. All file-system access goes through Python Unicode paths."""
from pathlib import Path
import lib3mf as lib
import numpy as np
import trimesh as tm

wrapper=lib.get_wrapper()

def save_pair(base,names,meshes):
    model=wrapper.CreateModel()
    for name,m in zip(names,meshes,strict=True):
        obj=model.AddMeshObject()
        obj.SetName(name)
        obj.SetGeometry([lib.Position(tuple(row)) for row in m.vertices.tolist()],
                        [lib.Triangle(tuple(row)) for row in m.faces.tolist()])
        model.AddBuildItem(obj,wrapper.GetIdentityTransform())
    with open(base.with_suffix('.3mf'),'wb') as f:
        f.write(bytes(model.QueryWriter('3mf').WriteToBuffer()))
    with open(base.with_suffix('.stl'),'wb') as f:
        f.write(tm.exchange.stl.export_stl(tm.util.concatenate(meshes)))

def check_mesh(m,bodies):
    assert np.isfinite(m.vertices).all()
    assert np.all(m.area_faces>1e-10) and np.all(m.edges_unique_length>0)
    assert np.all(np.bincount(m.edges_unique_inverse)==2)
    assert m.is_watertight and m.is_winding_consistent and m.is_volume
    assert m.body_count==bodies and all(s.volume>0 for s in m.split(only_watertight=False,repair=False))

def read_pair(base,names,limit):
    with open(base.with_suffix('.stl'),'rb') as f:
        raw=tm.load(f,file_type='stl',process=False)
    raw.merge_vertices(digits_vertex=6)
    check_mesh(raw,len(names))
    model=wrapper.CreateModel()
    reader=model.QueryReader('3mf')
    reader.SetStrictModeActive(True)
    reader.ReadFromBuffer(base.with_suffix('.3mf').read_bytes())
    assert reader.GetWarningCount()==0 and model.GetUnit()==lib.ModelUnit.MilliMeter
    it=model.GetMeshObjects()
    meshes={}
    while it.MoveNext():
        obj=it.GetCurrentMeshObject()
        assert obj.IsManifoldAndOriented()
        m=tm.Trimesh([tuple(v.Coordinates) for v in obj.GetVertices()],
                     [tuple(f.Indices) for f in obj.GetTriangleIndices()],process=False)
        check_mesh(m,1)
        assert abs(m.bounds[0,2])<1e-5 and obj.GetName() not in meshes
        for other in meshes.values():
            gap=np.maximum(m.bounds[0]-other.bounds[1],other.bounds[0]-m.bounds[1])
            assert gap[:2].max()>=3.9999,(base,obj.GetName(),gap)
        meshes[obj.GetName()]=m
    items=model.GetBuildItems()
    placed=[]
    while items.MoveNext():
        item=items.GetCurrent()
        assert not item.HasObjectTransform() or np.allclose(np.array(item.GetObjectTransform().Fields),np.array(wrapper.GetIdentityTransform().Fields))
        placed.append(item.GetObjectResource().GetName())
    assert list(meshes)==placed==names
    joined=tm.util.concatenate(list(meshes.values()))
    assert raw.triangles.shape==joined.triangles.shape and np.allclose(raw.triangles,joined.triangles,rtol=0,atol=2e-5)
    margin=2 if limit==176 else 0
    for m in (raw,joined):
        assert max(m.extents)<=limit and m.bounds[0,:2].min()>=margin and m.bounds[1,:2].max()<=limit+margin
    return dict(size_mm=np.round(raw.extents,5).tolist(),triangles=len(raw.faces),
                watertight=True,defective_edges=0,degenerate_faces=0,lib3mf_strict=True,
                warnings=reader.GetWarningCount(),volume_mm3=round(raw.volume,3))
