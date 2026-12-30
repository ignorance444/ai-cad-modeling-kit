from print_io import save_pair,read_pair
import io, hashlib

def vents():
    def pair(layer):
        return parts['unibody_base_tub' if layer=='floor' else 'unibody_'+layer] if BIG else pack([parts[layer+'_'+k] for k in 'LR'])
    a={}
    for n,x in [('lower_left_vent_panel',1),('lower_right_psu_inlet',252),('upper_right_exhaust',252),('io_shield_right',252)]:
        y,z,w,h={'lower_left_vent_panel':(20,8,72,36.1),'lower_right_psu_inlet':(100,8,65,36.1),
                 'upper_right_exhaust':(21,81,144,45),'io_shield_right':(112,67,39,8.6)}[n]
        a[n]=open_area(parts[n],box(x,y,z,.4,w,h))
    a['floor']=sum(open_area(pair('floor'),box(x,18,1,w,49,.4)) for x,w in [(27,83),(140,65)])
    a['lid']=sum(open_area(pair('lid'),box(x,21,130,w,137,.4)) for x,w in [(14,98),(138,105)])
    a['front_lower']=sum(open_area(pair('front'),box(x,1,54,w,.4,20)) for x,w in [(22,92),(140,62)])
    a['front_upper']=sum(open_area(pair('front'),box(x,1,87,w,.4,24)) for x,w in [(22,92),(140,95)])
    a['gpu_rear']=open_area(parts['rear_vent_beam' if BIG else 'gpu_rear_vent'],box(21,182,79,135,.4,32))
    a['cpu_rear']=open_area(parts['mobo_rear_exhaust_shield'],box(42,182,55,72,.4,17))
    a['psu_rear']=open_area(parts['psu_rear_mount_shield'],rod(1,182,130,26.75,40,.4))
    a['rear_6015']=open_area(parts['rear_6015'],rod(1,182,208,92,56,.4))
    for n in (grille,blank):
        a[n]=open_area(parts[n],rod(1,187,208,92,56,.4))
    assert all(v>0 for v in a.values())
    assert abs(a['rear_6015']-pi*28**2)<.001 and a[grille]/a['rear_6015']>=.65
    return {k:round(v,4) for k,v in a.items()}

areas=vents()
print('VENTS',areas,flush=True)

def mesh(s):
    points,triangles=s.tessellate(.025,.19)
    return tm.Trimesh(np.array([tuple(v) for v in points]),np.asarray(triangles),process=True)

def oriented(n):
    m=meshes[n].copy()
    if orient[n]!='Z':
        a,d={'-Z':(0,180),'X':(1,-90),'-X':(1,90),'Y':(0,90),'-Y':(0,-90)}[orient[n]]
        m.apply_transform(tm.transformations.rotation_matrix(math.radians(d),vec(a)))
    if m.extents[1]>m.extents[0]:
        m.apply_transform(tm.transformations.rotation_matrix(pi/2,vec(2)))
    return m.apply_translation(-m.bounds[0])

def layout():
    # Use only one filament colour per bed. Keep alternatives apart from common parts.
    if BIG:return [[(n,oriented(n))] for n in orient]
    plans=[]
    for names in ([n for n in orient if colors[n]==WHITE],
                  [n for n in orient if colors[n]==YELLOW and n not in (grille,blank)],[grille,blank]):
        beds=[]
        for n,m in sorted(((n,oriented(n)) for n in names),key=lambda pair:-pair[1].extents[1]):
            w,h,_=m.extents
            for bed in beds:
                row=next((row for row in bed if row[0]+w<=176 and row[1]>=h),None)
                if row is None and sum(r[1]+4 for r in bed)+h<=176:
                    row=[0,h,[]]
                    bed.append(row)
                if row is not None:break
            else:
                row=[0,h,[]]
                beds.append([row])
            row[2].append((n,m.apply_translation([row[0],0,0])))
            row[0]+=w+4
        for bed in beds:
            plan=[]
            y=0
            for w,h,row in bed:
                plan.extend((n,m.apply_translation([0,y,0])) for n,m in row)
                y+=h+4
            plans.append(plan)
    return plans

def printsets():
    catalog={}
    for i,plan in enumerate(layout(),1):
        ns,ms=map(list,zip(*plan))
        stem=ns[0] if BIG else f'{i:02d}_'+ns[0]
        shift=(128 if BIG else 90)-np.max([m.bounds[1][:2] for m in ms],axis=0)/2
        for m in ms:m.apply_translation([*shift,0])
        print('WRITE',stem,ns,flush=True)
        save_pair(P/stem,ns,ms)
        stats=read_pair(P/stem,ns,LIMIT)
        catalog[stem]=dict(parts=ns,up=[orient[n] for n in ns],
                           color='白' if colors[ns[0]]==WHITE else '黄',**stats)
    assert sorted(sum((p['parts'] for p in catalog.values()),[]))==sorted(orient)
    return catalog

def references():
    out={}
    for hardware in (False,True):
        scene=tm.Scene()
        for n,m in meshes.items():
            if n==blank or (not hardware and n not in orient):continue
            m=m.copy()
            m.visual.face_colors=list(bytes.fromhex(colors[n]))+[255]
            m.apply_scale(.001)
            key=n if n in orient or n in fasteners else 'BUY_'+n
            scene.add_geometry(m,geom_name=key,node_name=key)
        scene.apply_transform(tm.transformations.rotation_matrix(-pi/2,[1,0,0]))
        path=R/(prefix+('_with_hardware' if hardware else '_shell_only')+'.glb')
        path.write_bytes(scene.export(file_type='glb'))
        out[path.name]=len(scene.geometry)
    if BIG:
        solids=[]
        for n,s in shapes.items():
            if n==blank:continue
            s.label=n if n in orient or n in fasteners else 'BUY_'+n
            s.color=b.Color('#'+colors[n])
            solids.append(s)
        path=R/'unibody_assembly.step'
        shape=pack(solids)
        print('STEP',len(shape.solids()),flush=True)
        stream=io.BytesIO()
        assert b.export_step(shape,stream)
        path.write_bytes(stream.getvalue())
        imported=b.import_step(str(path))
        assert imported.is_valid and len(imported.solids())==len(shape.solids())
        out[path.name]=len(imported.solids())
    return out

prefix='unibody' if BIG else 'a1mini'
colors.update({n:'B5BFC5' if '_nut' in n else '485868' for n in fasteners})
shapes={**parts,**fasteners}
meshes={n:mesh(s) for n,s in shapes.items()}
catalog=printsets()
ref=references()
specs=collections.Counter((j['head'],j['length']) for j in bolts)
structure=dict(printable_designs=len(orient),installed_parts=len(orient)-1,
               screws=len(bolts),nuts=len(fasteners)-len(bolts),
               seam_screws=sum(j['use'].startswith(('搭接法兰','前板与中柱')) for j in bolts),
               panel_thickness_mm=3.2,base_corner_R_mm=4 if BIG else 0,
               part_volume_mm3={n:round(parts[n].volume,3) for n in orient},
               supports_xyz_mm=POSTS,case_mm=[254,186,132])
data=dict(units='mm',structural_summary=structure,GPU_max=[236,120,44],cable=route,
          hardware={n:np.round(bb(s),5).tolist() for n,s in parts.items() if n not in orient},
          joints=bolts,BOM=[dict(head=h,length=l,count=c) for (h,l),c in specs.items()],
          seam_audit=spacing,vent_areas_mm2=areas,
          fan_open_ratio=areas[grille]/areas['rear_6015'],
          cable_tie_anchor=[dict(x=[182,188],z=z,slot=[2.4,5.4]) for z in (56.5,126.6)],
          interference=audit,max_interference_mm3=max(audit[k]['max_interference_mm3'] for k in ('powered','passive')),
          sata_extraction_mm3=slide,limit_mm=LIMIT,reference_models=ref,
          labels=labels,**{P.name:catalog})
files=[P/(stem+ext) for stem in catalog for ext in ('.3mf','.stl')]+[R/k for k in ref]
data['sha256']={p.as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
Path('verification.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
print('PASS',len(catalog),len(orient),len(bolts),ref,flush=True)
