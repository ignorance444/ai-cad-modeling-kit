"""Run with -B. The two versions share this renderer. No CAD rebuilds."""
import sys
import json
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
V8, V9 = ROOT/'v8_a1mini_refined', ROOT/'v9_unibody_standard'
V6 = ROOT/'v6_realview_hardware'
sys.path.insert(0, str(V6))
import studio
from studio import np, tm, Image, F, I
from PIL import ImageDraw, ImageFont, ImageFilter
from scipy.spatial import ConvexHull

# Linear base colour, metalness, perceptual roughness
def finish(name, rgb, metal, rough):
    return tm.visual.material.PBRMaterial(name=name, baseColorFactor=[*rgb,255],
                                          metallicFactor=metal, roughnessFactor=rough)

ivory = finish('ivory', (209,205,190), .015, .60)
amber = finish('amber', (242,113,2), .015, .52)
gun = finish('gunmetal', (42,52,62), .86, .31)
inox = finish('inox', (142,158,174), .91, .29)
rubber = finish('wiring', (6,9,12), .06, .54)
FAN = ('BUY_storage_fan_6015','BUY_storage_extractor')
VIEW = (-.76,-1,.66)

@lru_cache(None)
def data(v):
    return json.loads((v/'verification.json').read_bytes())

@lru_cache(None)
def meshes(v):
    path = next((v/'reference_models').glob('full*.glb' if v==V6 else '*with_hardware.glb'))
    with path.open('rb') as f:
        scene = tm.load(f, file_type='glb', process=False, force='scene')
    scene.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[1,0,0]))
    result = {}
    for name, mesh in scene.geometry.items():
        if name.startswith('v5_') or (name.startswith('BUY_') and name not in FAN):
            continue
        mesh.apply_transform(scene.graph[name][0])
        mesh.apply_scale(1000)
        if v == V6:
            mat = mesh.visual.material
            if mat.alphaMode == 'BLEND':
                continue
        elif name.startswith('M3_'):
            mat = inox if '_nut' in name else gun
        elif name in FAN:
            mat = rubber
        else:
            mat = ivory if name.startswith(('front_','floor_','insulator_','deck_','lid_',
                       'partition_','unibody_','beam_','rear_vent_beam')) else amber
        result[name] = (mesh, mat)
    return result

def bundle(items):
    points, normals, faces, uv, ids, mats = [], [], [], [], [], []
    names = {}
    start = 0
    for (mesh,mat), shift in items:
        if mat.name not in names:
            names[mat.name] = len(mats)
            mats.append(mat)
        ids.append(np.full(len(mesh.faces), names[mat.name], I))
        if mat.name in ('ivory','amber','gunmetal','inox','wiring'):
            # Preserve sharp CAD edges, including the perforations.
            p = mesh.triangles.reshape(-1,3).astype(F)
            normals.append(np.repeat(mesh.face_normals.astype(F),3,axis=0))
            faces.append(np.arange(start,start+len(p),dtype=I).reshape(-1,3))
            uv.append(np.zeros((len(p),2),F))
        else:
            p = mesh.vertices.astype(F)
            normals.append(mesh.vertex_normals.astype(F))
            faces.append(mesh.faces.astype(I)+start)
            tc = mesh.visual.uv
            uv.append(tc.astype(F) if tc is not None else np.zeros((len(p),2),F))
        points.append(p+np.asarray(shift,F))
        start += len(p)
    return SimpleNamespace(p=np.concatenate(points),n=np.concatenate(normals),t=np.concatenate(faces),
                           uv=np.concatenate(uv),mid=np.concatenate(ids),mats=mats)

# Add fine deterministic moulding grain and directional brushing in object space.
original_surface = studio.surface
def textured(g,p,ids,x,y,rot):
    n,base,metal,rough = original_surface(g,p,ids,x,y,rot)
    index = g.mid[ids[y,x]]
    kind = np.array([{'ivory':1,'amber':1,'gunmetal':2,'inox':2}.get(m.name,0)
                     for m in g.mats])[index]
    i = kind>0
    grain = np.sin(x[i]*12.9898+y[i]*78.233)*43758.5453
    noise = (grain%1-.5).astype(F)
    brush = np.sin(y[i]*2.34+x[i]*.085)
    base[i] *= (1+np.where(kind[i]==1,.064*noise,.21*noise+.08*brush))[:,None]
    rough[i,0] += noise*.07
    return n,base,metal,rough
studio.surface = textured

ink, gray, yellow = '#16232e','#53616c','#ffb400'
def label(x,y,s,size=23,color=ink,anchor='lt',bold=False):
    face = 'arialbd' if bold else 'arial'
    font = ImageFont.truetype('C:/Windows/Fonts/'+face+'.ttf',size)
    draw.text((x,y),s,fill=color,font=font,anchor=anchor)

def page(num,title,sub):
    global sheet,draw
    y,x = np.ogrid[:1200,:1920]
    tone = 250-26*(y/1200)**1.4-10*((x-610)/1450)**2
    sheet = Image.fromarray(np.uint8(tone[:,:,None]+np.array([0,2,3])))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((66,55,83,105),fill=yellow)
    label(104,54,title,57,bold=True)
    label(106,125,sub,23,gray)
    label(1850,58,'3501    /    DESIGN SERIES',21,ink,'rt',True)
    label(1850,96,f'{num:02}    -    06',20,gray,'rt')

def save(v,key):
    dest = v/'renders'/('render_'+key+'.png')
    dest.parent.mkdir(exist_ok=True)
    with dest.open('wb') as f:
        sheet.save(f,'PNG')
    print(dest.name,flush=True)

def place(items,area,view=VIEW,ground=False,pad=.94,**opts):
    x,y,w,h = area
    model = bundle(items)
    im = studio.shot(model,w,h,view,pad=pad,ss=2,**opts)
    if ground:
        # Project the bounding footprint onto the plane through the feet.
        frame = studio.frame(view,(0,0,1))
        p = model.p@frame
        scale = min([w,h]/np.ptp(p[:,:2],axis=0))*pad
        center = (p.max(0)+p.min(0))/2
        for expand,blur,dx,dy,alpha in [(12,48,42,13,97),(-3,15,8,1,68)]:
            corners = np.array([[u,v,-6.6] for u in [-expand,254+expand]
                                for v in [-expand,186+expand]])
            xy = ((corners@frame-center)[:,:2]*[scale,-scale]+[x+w/2+dx,y+h/2+dy])
            mask = Image.new('L',sheet.size)
            ImageDraw.Draw(mask).polygon([tuple(pt) for pt in xy[ConvexHull(xy).vertices]],fill=alpha)
            sheet.paste('#172231',(0,0,*sheet.size),mask.filter(ImageFilter.GaussianBlur(blur)))
    elif 'focus' not in opts:
        mask = Image.new('L',sheet.size)
        mask.paste(im.getchannel('A'),(x+6,y+14))
        sheet.paste('#1d3346',(0,0,*sheet.size),mask.filter(ImageFilter.GaussianBlur(13)).point(lambda a:a*.21))
    sheet.paste(im,(x,y),im)

def select(v,test=lambda n:True,shift=(0,0,0)):
    return [(m,shift) for name,m in meshes(v).items() if test(name)]

def full(v):
    return select(v)+select(V6)

def hero(v):
    small = v==V8
    page(1 if small else 4,'V8   /   A1 mini' if small else 'V9   /   Unibody',
         'Keyed lap joints     +     modular shell' if small else 'R4 corners     +     continuous panels')
    place(full(v),(100,124,1720,1012),ground=True,pad=.97)
    label(68,1134,'WARM WHITE    /    AMBER',19,gray,bold=True)
    label(1850,1134,'254    ×    186    ×    132 mm',20,gray,'rt')
    save(v,'v8_hero_white_yellow' if small else 'v9_unibody_hero')

def compare():
    page(6,'Two builds. One footprint.','A1 mini     /     standard bed                                      254 × 186 × 132 mm')
    for i,v in enumerate((V8,V9)):
        x = i*930
        place(full(v),(x+35,184,920,670),ground=True,pad=.93)
        label(x+495,890,['V8    /    A1 mini','V9    /    Unibody'][i],30,ink,'mt',True)
    draw.line((70,969,1850,969),fill='#aab3bb',width=2)
    def stats(v):
        d = data(v)
        s = d['structural_summary']
        return (s['printable_designs'],s['screws'],s['nuts'],len(d['seam_audit']['seams']),
                round(max(max(i['size_mm']) for i in d.get('plates',d.get('parts')).values())))
    for i,(key,a,b) in enumerate(zip(['PRINT DESIGNS','M3 SCREWS','THIN NUTS','SEAMS','MAX SPAN   /   mm'],stats(V8),stats(V9))):
        x = 240+360*i
        label(x,1015,key,19,gray,'mt',True)
        label(x-34,1071,str(a),44,gray,'rt')
        draw.line((x-16,1086,x+15,1086),fill=ink,width=4)
        draw.line((x+5,1076,x+15,1086,x+5,1096),fill=ink,width=4)
        label(x+34,1071,str(b),44,ink,'lt',True)
    save(V9,'v9_vs_v8_comparison')

def caption(x,y,number,title):
    draw.rectangle((x,y-1,x+9,y+21),fill=yellow)
    label(x+21,y,number+'    /    '+title,23,ink,bold=True)

def details():
    page(2,'V8   /   Interfaces','Keyed joint     +     rear cooling options')
    draw.line((960,183,960,1120),fill='#b4bfc5',width=2)
    caption(74,202,'01','Stepped lap     /     13.9 mm')
    pieces = [(meshes(V8)['deck_'+lr],(dx,0,dz)) for lr,dx,dz in [('L',-7,0),('R',7,5)]]
    place(pieces,(72,260,824,435),(-.36,-1,1.32),focus=(124,82,80),width=65)
    label(74,716,'4 × 8 × 3.2 mm key     /     0.20 mm relief',23,gray)
    nearest = data(V8)['seam_audit']['nearest']
    place(select(V8,lambda n:n in [*nearest['ids'],'psu_rear_mount_shield','rear_service']),
          (72,800,824,260),(.08,1,.07),focus=(178.75,186,26),width=48)
    label(74,1086,'Ø10 mm heads     /     14.3 mm pitch     /     4.3 mm minimum gap',23,gray)
    caption(1026,202,'02','6015     /     choose one cover')
    with next((V8/'plates').glob('17_*.stl')).open('rb') as f:
        blank = max(tm.load(f,file_type='stl').split(),key=lambda m:m.volume)
    # Undo the plate rotations (Y-up print followed by in-plane nesting).
    blank.vertices = blank.vertices[:,[1,2,0]]
    blank.apply_translation([208,187.1,92]-blank.bounds.mean(0))
    for x,item in [(1015,meshes(V8)['fan_6015_grille']),(1450,(blank,amber))]:
        place([(item,(0,0,0))],(x,263,405,498),(.30,1,.22))
    label(1217,774,'Honeycomb   /   75.59%',22,gray,'mt')
    label(1652,774,'Passive   /   slotted',22,gray,'mt')
    place(select(V8,lambda n:n in ('rear_6015','fan_6015_grille')),
          (1026,843,821,217),(.12,1,.12),focus=(190,186,57.8),width=42)
    label(1026,1086,'Rear tie points     /     2 pairs of 2.4 × 5.4 mm slots',23,gray)
    save(V8,'v8_seam_and_fan_detail')

def exploded():
    page(3,'V8   /   Modular assembly','A1 mini     /     selected printed components')
    items = []
    for name,(m,mat) in meshes(V8).items():
        offset = None
        for prefix,z in [('lid_',162),('deck_',69),('insulator_',-12),('floor_',-126)]:
            if name.startswith(prefix):
                offset = (-14 if name.endswith('L') else 14,0,z)
        if name.startswith('corner_'):
            offset = (-57 if name[7]=='L' else 57, -42 if name[8]=='F' else 42,0)
        if name.startswith('partition_'):
            offset = (0,0,-104)
        if name.startswith('foot_'):
            offset = (0,0,-146)
        if offset:
            items.append(((m,mat),offset))
    place(items,(400,148,1115,1008),(-.59,-1,.48),pad=.99)
    # Side elevations keep the shields and tray clear of the vertical stack.
    for k,n in enumerate(['gpu_pcie_bracket_shield','mobo_io_shield_left','psu_rear_mount_shield']):
        place(select(V8,lambda s:s==n),(55,266+233*k,400,180),
              (-1,-.48,.36) if k<2 else (.5,1,.42))
    caption(70,201,'01','Removable shields')
    caption(1480,204,'02','SATA slide tray')
    place(select(V8,lambda n:n=='sata_caddy'),(1450,266,410,276),(-.57,-1,1.1))
    caption(1480,667,'03','Four corner posts')
    place(select(V8,lambda n:n.startswith('corner_')),(1456,719,394,320),(-.55,-1,.38))
    label(73,1100,'PCIe    /    I/O    /    1U',22,gray)
    label(1849,1100,'Lid     /     GPU deck     /     thermal barrier     /     base',21,gray,'rt')
    save(V8,'v8_exploded_a1mini')

def wiring():
    # Visual routing study only. Anchor dimensions come from the verified rear panel.
    items = []
    for x in [184,186]:
        items.append(( (tm.creation.cylinder(radius=.94,segment=[[x,179,52],[x,179,130]]),rubber),(0,0,0)))
    for row in data(V9)['cable_tie_anchor']:
        x1,x2 = row['x']
        z = row['z']
        for x,y,w,d in [(x1,182,1.1,11),(x2,182,1.1,11),(185,177,7,1),(185,187,7,1)]:
            strap = tm.creation.box([w,d,2.1]).apply_translation([x,y,z])
            items.append(((strap,gun),(0,0,0)))
    return items

def interior():
    page(5,'V9   /   Inside the chassis','Open front, side panels and lid     /     illustrative harness routing')
    keep = ('unibody_base_tub','unibody_insulator','unibody_deck','fan_clamp','rear_6015',
            'rear_service','sata_caddy','duct','foot_','psu_clamp_bar','BUY_','rear_spine')
    place(select(V9,lambda n:n.startswith(keep))+select(V6)+wiring(),
          (20,176,1252,851),(.77,-1,.72),pad=.97)
    caption(77,1094,'01','Dual-slot GPU    /    NVMe to PCIe x16')
    names = list(meshes(V6))
    board = names[names.index('GD15A'):names.index('carrier')]
    storage = names[names.index('PSU case'):]
    place(select(V6,lambda n:n in board)+select(V9,lambda n:n=='duct'),
          (1290,154,580,302),(-.32,-1,1.22))
    caption(1308,473,'02','GD15A    /    intake duct')
    place(select(V6,lambda n:n in storage)+select(V9,lambda n:n=='sata_caddy'),
          (1290,522,580,280),(.46,1,1.05))
    caption(1308,817,'03','Flex ATX    /    YRDD6    /    SATA')
    place(select(V9,lambda n:n in ('rear_6015',*FAN))+wiring(),
          (1306,882,542,182),(.41,-1,.11),focus=(194,177,64),width=67)
    caption(1308,1094,'04','Cable ties    /    6015')
    save(V9,'v9_cutaway_realview')

if __name__=='__main__':
    for i,job in [(1,lambda:hero(V8)),(2,details),(3,exploded),(4,lambda:hero(V9)),(5,interior),(6,compare)]:
        if not sys.argv[1:] or str(i) in sys.argv[1:]:
            job()
