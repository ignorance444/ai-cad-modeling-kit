"""GD15A / GDI5A • all dimensions mm • use -B."""
from pathlib import Path
import os,sys,math,json,itertools,collections
SOURCE=Path(__file__).resolve().parent
ROOT=Path(sys.argv[0]).resolve().parent
BIG=ROOT.name=='v9_unibody_standard'
LIMIT=256 if BIG else 176
assert BIG or ROOT==SOURCE
os.chdir(ROOT)
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',TMP=str(ROOT),TEMP=str(ROOT))
import numpy as np
import build123d as b
from nanocct.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
from nanocct.gp import gp_Pnt,gp_Dir,gp_Ax2
import trimesh as tm
from math import pi,sin,cos,sqrt
from lib3mf import get_wrapper
P=Path('parts' if BIG else 'plates'); R=Path('reference_models')
P.mkdir(exist_ok=True); R.mkdir(exist_ok=True)
LEFT=[(63,17,8),(85.8,18,14.5),(106.7,16,8.5),(127.6,16,8.5)]
RIGHT=[(44,16,8.5),(72,28,4)]
AUDIO,DC,WIFI=146.9,24,(136,153)
IOZ=63
MB=[(22,51),(178,24),(17,155),(158,157)]
IO=[(222,27),(234,27),(222,88),(234,88)]
EARS=[93.04,113.36]
SSD=[(x,y) for x in (54,130.6) for y in (25.14,86.86)]
POSTS=[(x,y) for x in (9.5,244.5) for y in (11.5,174.5)]
def vec(a,n=1):return tuple(np.eye(3)[a]*n)
def pt(a,t,u,v):
    p=[u,v];p.insert(a,t);return tuple(p)
def box(x,y,z,w,d,h):return b.Solid(BRepPrimAPI_MakeBox(gp_Pnt(x,y,z),w,d,h).Shape())
def rod(a,t,u,v,d,h):return b.Solid(BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*pt(a,t,u,v)),gp_Dir(*vec(a))),d/2,h).Shape())
def rect(a,t,u,v,w,h,l):return box(*pt(a,t,u-w/2,v-h/2),*pt(a,l,w,h))
def prism(pts,d):return b.Solid.extrude(b.Face(b.Wire.make_polygon(pts,close=True)),d)
def hexagon(a,t,u,v,af,h):
    return prism([pt(a,t,u+af/sqrt(3)*cos(k*pi/3),v+af/sqrt(3)*sin(k*pi/3)) for k in range(6)],vec(a,h))
def slot(a,t,u,v,w,h,l):
    s=rect(a,t,u,v,w,h,l)
    return s.fillet(min(w,h)/2-.01,s.edges().filter_by([b.Axis.X,b.Axis.Y,b.Axis.Z][a]))
def add(s,*a):return s.fuse(*a).clean() if a else s
def sub(s,*a):return s.cut(*a).clean() if a else s
def move(s,*p):return s.moved(b.Location(p))
def pack(items):return b.Compound(children=list(items))
def bb(s):
    q=s.bounding_box()
    return np.array([tuple(q.min),tuple(q.max)])
parts={};cuts=collections.defaultdict(list);colors={};groups={};orient={};labels={};bolts=[]
ink='344657';shell='9CAFB9';light='D6E1E3';accent='E59144';aqua='239D97';blue='497FA7'
def part(n,s,c,desc,ori='Z'):
    assert n not in parts
    parts[n]=s;colors[n]=c;groups[n]='case';orient[n]=ori;labels[n]=desc
    return n
def cut(n,*tools):cuts[n].extend(tools)
from nanocct.BRepPrimAPI import BRepPrimAPI_MakeCone
AF=5.9
POCKET=2.1
THIN=1.8
HEAD={'圆柱头':(5.5,3.),'扁平头':(10.,3.),'沉头':(6.,1.5)}
def joint(desc,ns,a,t,e,u,v,length=12,cap='扁平头',nut=True,seat=None,side=False):
    if BIG and desc in ('前板与中柱','隔墙与底板','横梁与面板'):return
    sign=1 if e>t else -1
    if length==8:cap='圆柱头'
    seat=seat if seat is not None else length-3.9
    def at(d):return t+sign*d
    data=dict(use=desc,parts=ns,axis='XYZ'[a],entry=pt(a,t,u,v),end=e,length=length,head=cap,nut=nut,
              tip=at(length),head_dh=HEAD[cap],sidefeed=side)
    for n in ns:cut(n,rod(a,min(t,at(length))-.2,u,v,3.5,length+.4))
    if cap=='沉头':
        ax=gp_Ax2(gp_Pnt(*pt(a,at(-.1),u,v)),gp_Dir(*vec(a,sign)))
        cut(ns[0],b.Solid(BRepPrimAPI_MakeCone(ax,3.1,1.5,1.6).Shape()))
    if nut:
        # Two 2.1 mm bays share flats. Allow axial float to clock both threads.
        span=2*POCKET
        base=min(at(seat),at(seat+span))
        tool=hexagon(a,base,u,v,AF,span)
        if side:
            tool=tool.rotate(b.Axis((u,v,0),(0,0,1)),90)
            cut(ns[-1],box(u-AF/2,v if v<90 else v-8,base,AF,8,span))
        elif abs(e-t)>seat+span:
            # Clearance behind the pair for insertion from the inside.
            cut(ns[-1],rod(a,min(e,at(seat+span-.1))-.1,u,v,7.2,abs(e-t)-seat-span+.4))
        cut(ns[-1],tool)
        data.update(nut_seat=at(seat),pocket=span)
    bolts.append(data)
def endbolt(n,p,x,y,top=False):
    ns=[n,p]
    if not top:
        f=part('foot_'+p[-2:],rod(2,-6.6,x,y,15,6.6),ink,'脚垫','-Z')
        cut(f,rod(2,-7,x,y,10.6,4))
        ns.insert(0,f)
    joint('顶盖' if top else '脚垫与底板',ns,2,132 if top else -3,120 if top else 9,x,y,side=True)
def build_frame():
    for x,y in POSTS:
        lr='L' if x<100 else 'R';fb='F' if y<90 else 'B'
        p=part('corner_'+lr+fb,box(x-6.5,y-6.5,3.2,13,13,125.6),ink,'双向锁紧角柱')
        for z,n in zip([18,61,99],side[lr]):
            joint('侧板与角柱',[n,p],0,0 if lr=='L' else 254,16 if lr=='L' else 238,y,z)
        ns=front[lr] if fb=='F' else back[lr]
        for z,n in zip([32,70,110],ns):
            joint('前后板与角柱',[n,p],1,0 if fb=='F' else 186,18 if fb=='F' else 168,x,z)
        for top in (False,True):endbolt(('lid_' if top else 'floor_')+lr,p,x,y,top)
    f=None if BIG else part('front_spine',box(116,5,18,22,12,96),ink,'前中柱','Y')
    r=part('rear_spine',add(box(167.5,169,3.2,22.5,12,47.8),box(155.2,169,51,22.5,12,77.8)),ink,'错位后中柱','Y')
    for i,lr in enumerate('LR'):
        for z in [36,90]:joint('前板与中柱',[front[lr][0],f],1,0,17,119.8+14.4*i,z)
        for j,z in enumerate([26,68,112]):joint('后挡板与中柱',[back[lr][j],r],1,186,169,(171.6 if j==0 else 159.3)+14.3*i,z)
    for fb,x,y,l in [('F',45,5,164),('B',22,169,132.8)]:
        n=part('beam_'+fb,box(x,y,114,l,12,14.8),ink,'前横梁' if fb=='F' else '后横梁','Y')
        if not BIG:cut(n,box(110.8,y-1,125.5,23.4,14,4))
        for u in [x+12,x+l-12]:
            panel=front['L' if u<127 else 'R'][0] if fb=='F' else back['L'][2]
            joint('横梁与面板',[panel,n],1,0 if fb=='F' else 186,17 if fb=='F' else 169,u,120)
        for u in [x+30,x+l-54]:
            joint('顶盖与横梁',['lid_'+('L' if u<127 else 'R'),n],2,132,114,u,y+6)
side={};front={};back={}
def walls():
    for lr,x in [('L',0),('R',251)]:
        names=['lower_left_vent_panel','mobo_io_shield_left','gpu_pcie_bracket_shield'] if not x else ['lower_right_psu_inlet','io_shield_right','upper_right_exhaust']
        desc=['电池对流','整片主板接口','双槽 PCIe 整片与耳座'] if not x else ['电源补风','小板接口与冷风口','显卡侧排']
        side[lr]=[part(n,box(x,5.1,z,3,175.8,h),c,d,'X' if not x else '-X') for n,z,h,c,d in zip(names,[0,51.1,76.1],[50.9,24.8,55.9],[shell,light,shell],desc)]
        low,io,up=names
        for y,w,h in LEFT if not x else RIGHT:cut(io,rect(0,x-1,y,IOZ,w,h,5))
        if not x:
            cut(io,rod(0,-1,AUDIO,IOZ,7,5),rod(0,-1,AUDIO,IOZ,11,2.5))
            for z in EARS:
                parts[up]=add(parts[up],box(2.8,151,z-5.5,13.2,7,11))
                cut(up,slot(0,-1,90.5,z,113,18.4,5))
                joint('显卡金属耳片',[up],1,150,158,9,z,8)
        else:
            for y in range(116,148,5):cut(io,slot(0,250,y,71.6,3.6,7.4,5))
            for y in range(25,164,8):cut(up,slot(0,250,y,104,4.8,42,5))
        for y in (range(105,166,7) if x else range(24,93,7)):cut(low,slot(0,x-1,y,27,4.2,34,5))
        for y in [24,161]:
            for z,layer in [(46,'insulator'),(71,'deck')]:
                joint('隔板与侧板',[low if z==46 else io,layer+'_'+lr],0,254 if x else 0,240 if x else 14,y,z)
        nf=part('front_'+lr,box(0 if not x else (127 if BIG else 127.1),0,0,127 if BIG else 126.9,5,132),shell,'前面板 · '+('补风' if not x else '开关与灯'), 'Y')
        front[lr]=[nf]*3
        cut(nf,box(20,3,5,190,3,12))
        for u in range(26 if not x else 146,112 if not x else 231,7):
            if u<202:cut(nf,slot(1,-1,u,64,4.2,17,7))
            cut(nf,slot(1,-1,u,99,4,21,7))
        if x:cut(nf,rod(1,-1,209,63,6,7),rod(1,-1,220,63,2.5,7))
    ps=part('psu_rear_mount_shield',box(0,181,0,175.9,5,50.9),light,'1U 整片后挡板','-Y')
    cut(ps,rect(1,180,69,26.75,34,25,7),rod(1,180,130,26.75,40,7))
    for x,z in itertools.product([27,157],[11.5,42]):
        cut(ps,slot(1,180,x,z,14,3.6,7))
        joint('电源原厂螺孔',[ps],1,186,181,x,z,8,nut=False)
    rear=part('mobo_rear_exhaust_shield',box(0,181,51.1,167.4,5,24.8),light,'DC、散热鳍片、天线整片','-Y')
    cut(rear,rod(1,180,DC,63,10.5,7),rect(1,180,78,63,68,14,7),*[rod(1,180,x,63,3.6,7) for x in WIFI])
    vent=part('gpu_rear_vent',box(0,181,76.1,167.4,5,55.9),shell,'显卡后排','-Y')
    for x in range(25,155,8):cut(vent,slot(1,180,x,95,5,29,7))
    low=part('rear_service',box(176.1,181,0,77.9,5,50.9),shell,'下仓检修盖','-Y')
    fan=part('rear_6015',box(167.6,181,51.1,86.4,5,80.9),shell,'60×60×15 后抽风','-Y')
    cut(fan,rod(1,180,208,92,56,7))
    for z in [67,117]:
        bar=part('fan_nuts_'+str(z),box(178,162,62 if z==67 else z-4,60,4,17.2 if z==67 else 8),ink,'6015 防转背条')
        cz=58.5 if z==67 else 125.4
        cut(bar,rod(1,161,208,92,56,6))
        for x in [198,227]:
            parts[bar]=add(parts[bar],box(x-5,162,54.5 if z==67 else 122,10,19,7.5 if z==67 else 6.7),
                           box(x-5,162,120 if z==117 else 61,10,4,3))
            joint('6015 罩与压条',['fan_6015_grille',fan,bar],1,188.2,162,x,cz)
    for z in (56.5,126.6):
        for x in (182,188):cut(fan,slot(1,180,x,z,2.4,5.4,7))  # cable_tie_anchor
    back['L']=[ps,rear,vent];back['R']=[low,fan,fan]

def layers():
    for layer,z,c,name in [('floor',0,shell,'底板'),('insulator',51,blue,'隔热中板'),('deck',76,blue,'显卡层板'),('lid',128.8,light,'蜂窝顶盖')]:
        lo=layer=='floor'; mid=layer in ('insulator','deck')
        for lr in 'LR':
            left=lr=='L'
            # lap tongue on left; floor is inverted
            a=3 if left else (120 if BIG else 120.1)
            plane=z+3.2 if lo else z-3.2
            body=box(a,5.1,z,(117 if left else 131) if BIG else (116.9 if left else 130.9),175.8,3.2)
            if left and not BIG:
                body=add(body,box(111,5.1,plane,23,175.8,3.2))
                if layer=='insulator':body=sub(body,box(108,114,47,28,20,4))
            n=part(layer+'_'+lr,body,c,name+' · '+('左' if left else '右'),'-Z' if not lo and left else 'Z')
            ys={'floor':[26,68,108,150,174],'insulator':[23,45,67,89,173],
                'deck':[32,62,104,143,163],'lid':[25,62,104,143,163]}[layer]
            for y in ([] if BIG else ys):
                reverse=not mid or (layer=='insulator' and y==173)
                if reverse:
                    # Flush on the hardware side, nut seats in the outboard boss.
                    if not left:
                        parts[n]=add(parts[n],rod(2,-5.8 if lo else z+3,127,y,11,6))
                        joint('搭接法兰 · 外凸台',[layer+'_L',n],2,6.4 if lo else z-3.2,
                              -5.8 if lo else z+9,127,y,12,'沉头')
                elif not left:
                    if layer=='deck':
                        joint('搭接法兰 · 显卡层',[layer+'_L',n],2,z-3.2,z+3.2,127,y,8)
                    else:
                        joint('搭接法兰 · 隔热层',[n,layer+'_L'],2,z+3.2,z-3.2,127,y,8 if y<80 else 12,seat=4.1 if y<80 else 5.1)
            if mid:
                for x,y in POSTS:cut(n,rect(2,z-5,x,y,13.6,13.6,10))
                if not BIG:cut(n,box(115.7,4,z-5,22.6,13.3,10))
                cut(n,box(154.9,168.7,z-5,23.1,14,10))
                if not left and layer=='deck':cut(n,box(177.4,161.8,z-5,60.6,21,10))
                for y in [24,161]:
                    x0=3 if left else 240
                    # lug extends downwards, print from upper skin
                    parts[n]=add(parts[n],box(x0,y-5,z-10,11,10,10.3))
                orient[n]='-Z'
                if layer=='insulator':
                    if not left:cut(n,rect(2,47,176,39,24,8,9),rect(2,47,171,65,18,6,9),rect(2,47,205,157,22,8,9),rect(2,47,208,115,14,12,9))
                else:
                    if left:cut(n,rect(2,72,70,14,30,9,9))
                    else:cut(n,rect(2,72,205,157,22,8,9),rect(2,72,208,22,16,12,9))
            if layer=='lid':
                for i in range(13):
                    for j in range(8):
                        x=(21 if left else 145)+12*j+6*(i%2);y=27+i*10.4
                        if (not left or x<=106) and x<239:cut(n,hexagon(2,128,x,y,9.4,5))
            if lo:
                for x in ([25,91] if left else [146,200]):
                    for y in [15,83]: parts[n]=add(parts[n],box(x-4,y-5,3,8,10,3.5))
                for x in ([24,85] if left else [150]):
                    for y in [108,169]:parts[n]=add(parts[n],box(x-5,y-5,3,10,10,3.5))
                
                # side locators
                parts[n]=add(parts[n],box(17.5 if left else 208.4,27,3,3,45,12))
                for x in (range(33,106,9) if left else range(146,203,9)):
                    for y in [29,56]:cut(n,slot(2,-1,x,y,4,20,6))
def lower():
    # battery with label z6.5..16.1, wall and pads; integral rear receivers for tray
    for lr,x0,w,xs in [('L',3.2,107.6,[11,68]),('R',111,139.8,[161,235])]:
        s=box(x0,95.6,3.2,w+(.2 if BIG and lr=='L' else 0),3.5,47.8)
        if not BIG and lr=='R':s=sub(s,box(110,94,3,24.3,7,3.6),box(110,94,47.6,24.3,7,4))
        n=part('partition_'+lr,s,ink,'3.5 mm 隔仓墙','-Y')
        for x in xs:
            # Flush inner flanges under the PSU, raised outer flanges beside it
            parts[n]=add(parts[n],box(x-5,95.6,3.2,10,13,3.1))
            floor='floor_'+lr
            if BIG:continue
            if x in (11,235):
                parts[n]=add(parts[n],box(x-5,95.6,6,10,13,6.3))
                joint('隔墙与底板',[floor,n],2,0,12.3,x,103.6)
            else:
                parts[floor]=add(parts[floor],rod(2,-5.8,x,103.6,10,6))
                joint('隔墙与底板',[n,floor],2,6.3,-5.8,x,103.6,12,'沉头')
        parts[n]=add(parts[n],box(27 if lr=='L' else 111,93.7,27.4,82 if lr=='L' else 49,3,3))
        x=33 if lr=='L' else 154
        parts[n]=add(parts[n],box(x-5.5,92.2,17,11,3.8,7))
    c=part('sata_caddy',add(box(27,18.6,24,133,76.6,3),box(39,18.6,26,109,2.1,10),
        box(39,91.3,26,109,2,10),*[box(x-6,18.6,17.4,12,11.4,9) for x in (34,100)]),accent,'2.5 英寸托盘 · 开口朝上')
    # side extraction over the battery; rear edge rides under two rigid rails
    parts['front_L']=add(parts['front_L'],*[box(x-6,4.8,17.4,12,13.8,10.6) for x in (34,100)])
    for x in (34,100):
        cut('front_L',rod(1,-1,x,22.8,10.6,15))
        joint('托盘前耳',['front_L',c],1,14,30,x,22.8)
    for k,x in [('floor_L',17.5),('floor_R',208.4)]:
        parts[k]=add(parts[k],box(x,38,14,3,24,4.5),box(17.5 if x<20 else 201.4,38,16.5,10,24,2))
    for x,y in SSD:
        parts[c]=add(parts[c],rod(2,22.5,x,y,10,1.8),rod(2,26.8,x,y,9,.7))
        joint('硬盘底固',[c],2,22.5,27.5,x,y,8,nut=False)
    for x in [54,130.6]:
        for y,e in [(18.6,20.7),(93.3,91.3)]:
            cut(c,slot(1,min(y,e)-.5,x,30.5,6,3.6,5))
    for x in [70,93,116]:cut(c,slot(2,23,x,54,13,48,6))
    # strap bears on a thin silicone strip
    s=add(box(14,116,47.6,156,14,3),box(14,116,3.2,2.8,14,45),box(167.2,116,3.2,2.8,14,45),
          box(4,116,3.2,11,14,4.8),box(169,116,3.2,11,14,4.8))
    n=part('psu_clamp_bar',s,accent,'一体 U 压条','Y')
    for x,lr in [(9,'L'),(175,'R')]:joint('U 压条',[n,'floor_'+lr],2,8,0,x,123,seat=6)
def upper():
    n=part('riser_mount_plate',add(box(17,19,79.2,146,5,35),*[box(x-6,6,79.2,12,14,6) for x in [22,99,159]]),accent,'转接板立架与滑槽','-Y')
    cut(n,box(54,18,79,32,8,20),box(136,18,100,30,8,16))
    for x in [22,99,159]:joint('转接立架',[n,'deck_'+('L' if x<120 else 'R')],2,85.2,76,x,12)
    for x,u in [(32,36.25),(148,143.75)]:
        cut(n,slot(1,18,u,87.5,27.6,3.6,8),rect(1,18,u,87.5,28,9,3.5))
        # removable keyed nut sliders at reference pitch
        s=part('riser_slider_'+str(x),add(box(x-4,15.5,82.5,8,3.5,10),box(x-4,18.8,83.25,8,2.7,8.5)),ink,'滑槽防转螺母座','Y')
        washer=part('riser_washer_'+str(x),sub(rod(1,26,x,87.5,9,1.6),box(35,25,82,5,4,12)),ink,'转接板沉头垫片','Y')
        joint('转接板滑块',[washer,n,s],1,27.6,15.5,x,87.5,12,'沉头')
    t=part('gpu_tail_support',add(box(220,81,79.2,27,32,2),box(240.5,81,81,8.5,32,15)),accent,'显卡防垂 · 41 mm 行程')
    for y in [87,107]:
        cut('deck_R',slot(2,75,224,y,44.6,3.6,6))
        # underside sliding keeper
        k=part('tail_keeper_'+str(y),box(239.5,y-5,74,10,10,2),ink,'尾撑滑动螺母座')
        joint('尾撑',[k,'deck_R',t],2,74,96,244.5,y)

    # board fixture
    n=part('io_board_bracket',box(216,20,54.2,34,75,2.2),aqua,'右侧 IO 托架与四柱')
    for x,y in IO:
        parts[n]=add(parts[n],rod(2,56,x,y,7.6,2.2))
        if (x,y)==(234,88):
            w=part('io_washer',rod(2,59.8,x,y,8,1.6),aqua,'小板沉头垫片')
            joint('IO 四柱与小板',[w,n,'insulator_R'],2,61.4,51,x,y,12,'沉头')
        else:
            joint('IO 四柱与小板',[n,'insulator_R'],2,59.8,51,x,y,seat=7.2)
    # detachable cable clamp over outboard tongue
    parts[n]=add(parts[n],box(193.5,37,54.2,23.5,35,3.7))
    k=part('fpc_clamp',box(193.5,37,58.5,12,35,2.8),accent,'FPC 压线桥')
    for y in [42,67]:
        parts[n]=add(parts[n],box(193.5,y-4,57.7,12,8,.8))
        joint('FPC 夹',[k,n,'insulator_R'],2,61.3,51,199.5,y)
    for x,y in MB:
        lr='L' if x<120 else 'R'
        name='insulator_'+lr
        parts[name]=add(parts[name],rod(2,54,x,y,8,4.2))
        joint('主板固定',[name],2,59.8,51,x,y,8 if x in (178,17) else 12,seat=4.1 if x in (178,17) else 7.2)


def duct():
    # The independent inlet uses the deck as its roof.
    # duct floor sits above board components. Removable compression ring over impeller inlet.
    n=part('mobo_fan_duct_shroud',add(box(43,97,67,101,61,2),box(43,97,74,101,61,2),
        box(43,97,68,3,61,7),box(43,97,68,101,3,7),box(43,155,68,101,3,7)),aqua,'冷风导罩与压框','-X')
    # transition to a separate straight extension at x=144
    if not BIG:parts[n]=sub(parts[n],box(110.8,90,72.7,23.4,75,5))
    parts[n]=add(parts[n],box(45,99,68,5,5,7),box(141,98,68,3,16,7),box(141,148,68,3,8,7))
    cut(n,rod(2,66,78,127,46,4))
    e=part('duct_extension',add(box(144 if BIG else 144.2,112.5,67,107 if BIG else 106.8,38.5,2),box(144 if BIG else 144.2,112.5,68,107 if BIG else 106.8,2,8),box(144 if BIG else 144.2,149,68,107 if BIG else 106.8,2,8)),aqua,'右侧进风延长段','Z')
    for i,(x,y) in enumerate([(50,104),(105,150),(152,119),(229,145)]):
        p=e if i>=2 else n
        parts[p]=add(parts[p],rod(2,66.8,x,y,10.4,9.2))
        # countersunk from above through GPU deck
        joint('导罩与层板',['deck_'+('L' if x<120 else 'R'),p],2,79.2,66.8,x,y,12,'沉头')
    # side walls to radiator with short closed rectangular exit
    parts[n]=add(parts[n],box(42,156,55.5,2,25,15),box(112,156,55.5,2,25,15),box(43,157,70,70,24,2),box(43,158,54.5,70,23,1.5))

def build():
    walls();build_frame();layers();lower();upper();duct()
    for script in ('features','hardware','fasteners','delivery','exporting'):
        path=SOURCE/(script+'.py')
        exec(compile(path.read_text(encoding='utf-8-sig'),str(path),'exec'),globals())

if __name__=='__main__':build()
