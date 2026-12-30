"""Re-read both serializations and check coverage of CAD results for each configuration."""
from pathlib import Path
import sys,os,json,hashlib,math,collections
root=Path(sys.argv[0]).resolve().parent
os.chdir(root)
os.environ.update(TMP=str(root),TEMP=str(root),OPENBLAS_NUM_THREADS='1')
import numpy as np
import trimesh as tm
from print_io import read_pair

def scene(suffix):
    path=Path('reference_models')/(prefix+suffix+'.glb')
    with open(path,'rb') as f:
        sc=tm.load(f,file_type='glb',force='scene',process=False)
    assert len(sc.geometry)==data['reference_models'][path.name]
    assert all(len(m.faces) and np.isfinite(m.vertices).all() for m in sc.geometry.values())
    return sc.geometry

def verify_joints():
    specs={(8,'圆柱头'):5.5,(12,'沉头'):6.,(12,'扁平头'):10.}
    used=collections.Counter()
    for j in data['joints']:
        key=j['length'],j['head']
        used[key]+=1
        n=j['id']
        assert set(j['parts'])<=set(shell)
        i='XYZ'.index(j['axis'])
        t=j['entry'][i]
        sign=np.sign(j['end']-t)
        def extent(k):return np.sort((full[k].bounds[:,i]*1000-t)*sign)
        start,end=extent(n)
        assert abs(end-key[0])<.0002 and abs(start+(0 if key[1]=='沉头' else 3))<.0002
        assert abs(max(np.delete(full[n].extents*1000,i))-specs[key])<.02
        if j['nut']:
            a,b=extent(n+'_nut0')
            c,d=extent(n+'_nut1')
            assert abs(a-sign*(j['nut_seat']-t))<.0002 and b<c and d<end and d-a<4.2
            length=b-a+d-c
        else:
            target,face=('BUY_storage_ssd',0) if j['use']=='硬盘底固' else ('BUY_storage_flex_1U',1)
            assert abs(full[target].bounds[face,i]*1000-j['end'])<.0002
            length=end-sign*(j['end']-t)
        assert length>=2.5 and abs(length-j['engagement_mm'])<.0002
    assert used=={(r['length'],r['head']):r['count'] for r in data['BOM']}

big=root.name=='v9_unibody_standard'
prefix='unibody' if big else 'a1mini'
limit=256 if big else 176
p=Path('parts' if big else 'plates')
if '--rebuild' in sys.argv:
    import chassis
    chassis.build()
data=json.loads(Path('verification.json').read_text(encoding='utf8'))
files=data[p.name]
for ext in ('.3mf','.stl'):
    assert set(root.rglob('*'+ext))=={root/p/(name+ext) for name in files}
step=Path('reference_models/unibody_assembly.step')
skip_step=big and '--rebuild' not in sys.argv and not step.exists()
if skip_step:
    print('SKIP optional assembly STEP (run build.py to regenerate)')
for filename,digest in data['sha256'].items():
    if skip_step and filename==step.as_posix():
        continue
    assert hashlib.sha256(Path(filename).read_bytes()).hexdigest()==digest,filename
names=[]
for name,info in files.items():
    stats=read_pair(p/name,info['parts'],limit)
    assert all(info[k]==v for k,v in stats.items()),name
    assert len(info['parts'])==len(info['up']) and (not big or info['parts']==[name])
    names.extend(info['parts'])
s=data['structural_summary']
assert len(names)==len(set(names))==s['printable_designs']
shell=scene('_shell_only')
full=scene('_with_hardware')
assert set(shell)==set(names)-{'fan_6015_blank_cover'} and len(shell)==s['installed_parts']
assert set(tuple(m.visual.face_colors[0][:3]) for m in shell.values())=={(244,244,239),(255,190,22)}
assert set(full)==set(shell)|{'BUY_'+n for n in data['hardware']}|{k for k in full if k.startswith('M3_')}
assert len(full)==len(shell)+len(data['hardware'])+s['screws']+s['nuts']
verify_joints()
audit=data['interference']
assert not audit['nonzero_mm3'] and data['max_interference_mm3']==0
for mode,count in [('powered',len(full)),('passive',len(full)-2)]:
    assert audit[mode]['tested_pairs']==math.comb(count,2) and audit[mode]['max_interference_mm3']==0
assert audit['unique_pairs']==math.comb(len(full),2)+len(full)-3
assert max(data['sata_extraction_mm3'].values())==0
assert data['seam_audit']['min_head_gap_mm']>=4 and data['fan_open_ratio']>=.65
assert len(data['seam_audit']['seams'])==(0 if big else 6)
if big:
    if not skip_step:
        assert step.read_bytes().strip().endswith(b'END-ISO-10303-21;')
    other=root.parent/'v8_a1mini_refined'
    base=json.loads((other/'verification.json').read_text(encoding='utf8'))
    assert data['hardware']==base['hardware'] and data['cable']==base['cable']
    with open(other/'reference_models/a1mini_with_hardware.glb','rb') as f:
        original=tm.load(f,file_type='glb',force='scene',process=False)
    for n in data['hardware']:
        k='BUY_'+n
        assert np.allclose(full[k].bounds,original.geometry[k].bounds,atol=1e-7),n
print('PASS',len(names),'printable /',len(files),'pairs STL+3MF / max mm',
      max(max(x['size_mm']) for x in files.values()),'/ 0 defective edges / 0 warnings')
print('CAD pairs',audit['powered']['tested_pairs'],audit['passive']['tested_pairs'],
      '/ max interference 0.0 mm3 / SATA 0.0 mm3 / M3',s['screws'],'nuts',s['nuts'])
