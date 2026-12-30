"""Nominal CAD checks. Alternate covers never occupy the same build."""
def common(a,c):
    hits=a.intersect(c)
    return sum(abs(s.volume) for h in (hits or []) for s in h.solids())

def interference():
    shapes={**parts,**fasteners}
    bounds={k:bb(s) for k,s in shapes.items()}
    checks={}
    for mode,omit in [('powered',{blank}),('passive',{grille,'storage_fan_6015','storage_extractor'})]:
        names=[n for n in shapes if n not in omit]
        direct=0
        for a,c in itertools.combinations(names,2):
            key=a+'/'+c
            if key in checks:continue
            p,q=bounds[a],bounds[c]
            vol=0.
            if np.all(np.minimum(p[1],q[1])-np.maximum(p[0],q[0])>1.e-6):
                direct+=1
                vol=common(shapes[a],shapes[c])
            if vol>1e-7:print('COLLISION',key,vol,flush=True)
            checks[key]=round(vol,7)
        yield mode,dict(tested_pairs=math.comb(len(names),2),new_brep_pairs=direct,
            max_interference_mm3=max(checks[a+'/'+c] for a,c in itertools.combinations(names,2)),
            omitted=sorted(omit))
    yield 'unique_pairs',len(checks)
    yield 'nonzero_mm3',{k:v for k,v in checks.items() if v}

def open_area(s,probe,depth=.4):
    return (probe.volume-common(s,probe))/depth

def seam_audit():
    report=[]
    for a,c in itertools.combinations(bolts,2):
        if a['axis']!=c['axis']:continue
        i='XYZ'.index(a['axis'])
        if a['entry'][i]!=c['entry'][i] or a['entry'][i] not in (0,186,254,132):continue
        d=math.dist(a['entry'],c['entry'])
        gap=d-(a['head_dh'][0]+c['head_dh'][0])/2
        report.append(dict(ids=[a['id'],c['id']],centers_mm=round(d,4),gap_mm=round(gap,4)))
    nearest=min(report,key=lambda r:r['gap_mm'])
    assert nearest['gap_mm']>=4,nearest
    return dict(scope='all coplanar exterior heads on the six case faces',min_head_gap_mm=nearest['gap_mm'],
                min_center_mm=min(r['centers_mm'] for r in report),nearest=nearest,seams=seams)

audit=dict(interference())
slide=slide_test()
print('CAD',audit,'SATA',max(slide.values()),flush=True)
spacing=seam_audit()
print('SEAMS',spacing,flush=True)
assert not audit['nonzero_mm3'] and not max(slide.values())
