"""Reference components built in chassis coordinates by modular.py."""
steel='B0C0CB';dark='202C39';gold='F2B246';copper='CE7542';pcb='107164';silver='DFE5EC';navy='194566'
def hw(g,key,c,*shapes):
    n=g+'_'+key
    assert n not in parts
    parts[n]=shapes[0] if len(shapes)==1 else pack(shapes)
    assert parts[n].is_valid,n
    colors[n]=c;groups[n]=g
def rotor(x,y,z,r,h,count,axis=2):
    # swept, backward-curved vanes (annular sectors with changing pitch)
    blades=[]
    for i in range(count):
        path=[]
        for k in (0,1):
            for f in np.linspace(0,1,9)[::1 if k==0 else -1]:
                a=2*pi/count*(i+.78*f*f+k*(.76-.52*f))
                rad=r*(.315+.685*f)
                path.append(pt(axis,z,x+rad*cos(a),y+rad*sin(a)))
        blades.append(prism(path,vec(axis,h)))
    return blades+[rod(axis,z,x,y,.625*r,h)]
def ports(g,side,data):
    for i,(y,w,h) in enumerate(data):
        x=3 if not side else 238
        # shell with separate tongue, socket lip and gold contacts
        s=rect(0,x,y,63,w-1,h-.7,13)
        cutout=rect(0,x+(-1 if not side else 3),y,63,w-2.4,h-1.9,11)
        hw(g,('io' if side else 'edge')+str(i),steel,sub(s,cutout))
        hw(g,('tongue' if side else 'insert')+str(i),'328BC8' if (not side and i>=2) else dark,
           rect(0,x+(1 if not side else 3),y,63,w-4,.85,9))
def motherboard():
    g='mobo'
    board=sub(box(4,20,58.2,188,145,1.6),box(40,153,58,76,14,3),box(3,19,58,15,19,3),
        *[rod(2,57,x,y,3.5,5) for x,y in MB],*[box(4,y-w/2,57,13,w,4) for y,w,h in LEFT],
        box(3,141,57,14,12,4),box(162,59,57,20,9,4))
    hw(g,'GD15A',pcb,board)
    hw(g,'daughter','1466B1',sub(box(217,21,58.2,33,73,1.6),*[rod(2,57,x,y,3.5,5) for x,y in IO],
        *[box(237,y-w/2,57,14,w,4) for y,w,h in RIGHT]))
    hw(g,'fpc','E49D40',box(192,47,58,25,15,.4))
    ports(g,False,LEFT);ports(g,True,RIGHT)
    hw(g,'audio',dark,sub(rod(0,3,146.9,63,6.8,13),rod(0,2,146.9,63,3.5,11)))
    hw(g,'barrel',steel,sub(rod(1,165,24,63,9.6,16),rod(1,170,24,63,6,12)))
    hw(g,'cpu',dark,box(119,100,59.8,34,27,1.7),box(86,35,59.8,17,16,1.8))
    hw(g,'spreader',copper,box(119,100,61.5,34,27,1.5))
    # copper elbow around blower, radiators in sealed outlet
    tube=add(box(130,108,63,10,43,3),box(101,144,63,39,7,3),box(100,145,63,8,17,3))
    hw(g,'heatpipe',copper,tube)
    hw(g,'fins',steel,*[box(44.5+1.35*i,162,56,.55,18.9,13.8) for i in range(50)])
    hw(g,'blower',dark,sub(rod(2,59.8,78,127,56,7.2),rod(2,59,78,127,52,9),box(61,146,59,37,14,10)))
    hw(g,'impeller','557385',*rotor(78,127,60,25.5,6.7,31))
    hw(g,'hub',gold,rod(2,66.7,78,127,10,.3))
    for i,y in enumerate((25,70)):
        hw(g,'dimm'+str(i),'268D6D',box(109,y,60,65,24,1.1))
        hw(g,'ram'+str(i),dark,*[box(112+k*7.6,y+5,61.1,6.2,14,1.4) for k in range(8)])
        hw(g,'edge_gold'+str(i),gold,*[box(110+k*1.2,y,61.1,.8,2,.15) for k in range(52)])
        hw(g,'socket'+str(i),steel,box(107,y-2,59.8,67,2,4.3))
    hw(g,'ssd_pad',navy,box(60,31,59.8,20,16,1.2))
    hw(g,'headers',dark,box(166,36,57,20,6,1.2),box(164,61,58.2,14,5,3))
    hw(g,'controllers',dark,*[box(x,y,59.8,7,6,1.5) for x in (23,37,48) for y in (62,78,92)],
       *[box(x,y,59.8,7,6,1.5) for x in (163,177) for y in (102,122,137)])
    hw(g,'passives',steel,*[box(27+3*i,y,59.8,1.4,3,1.6) for i in range(9) for y in (34,44,72,87)])
    hw(g,'io_chip',dark,box(222,55,59.8,11,11,1.8))
def gpu():
    g='gpu'
    plate=add(box(3,31,81.2,1,119,44),*[box(3,150,z-5,12,1,10) for z in EARS])
    ports=[(48,16),(72,16),(96,16),(122,15)]
    hw(g,'bracket',steel,sub(plate,*[rect(0,2,y,EARS[0],w,8,3) for y,w in ports],
        *[rod(1,149,9,z,3.5,4) for z in EARS],*[slot(0,2,y,EARS[1],3.6,13,3) for y in range(39,145,6)]))
    hw(g,'DP_HDMI',silver,*[sub(rect(0,4,y,EARS[0],w+1,9,12),rect(0,3,y,EARS[0],w-1,6,10)) for y,w in ports])
    hw(g,'contacts',gold,*[rect(0,5,y,EARS[0],w-3,1,8) for y,w in ports])
    hw(g,'pcb',navy,box(4,31,86.65,236,118,1.6))
    hw(g,'backplate',dark,box(6,34,81.2,234,114,4))
    hw(g,'edge',gold,*[box(38+i,27,86.65,.78,4,1.6) for i in range(87) if i not in (12,13)])
    hw(g,'sink',steel,*[box(21+i*2.2,38,89,.85,97,18) for i in range(98)])
    hw(g,'pipes',copper,*[rod(0,19,y,98,6,172) for y in [139,146]])
    sh=box(17,32,107,222,118,18)
    hw(g,'shroud','25394A',sub(sh,*[rod(2,106,x,91,99,22) for x in [73,183]]))
    hw(g,'fans','536C7B',*[s for x in [73,183] for s in rotor(x,91,107.5,48,16,11)])
    hw(g,'hub',accent,*[rod(2,123.5,x,91,21,1) for x in [73,183]])
    hw(g,'rings',silver,*[sub(rod(2,125,x,91,104,.2),rod(2,124,x,91,100,2)) for x in [73,183]])
    hw(g,'power8',dark,sub(box(193,137,88.3,22,14,10),*[rect(1,143,x,z,3.5,3.5,9) for x in (196,200,204,208) for z in (91,95)]))
def riser():
    g='riser'
    hw(g,'board','214F78',sub(box(26,24,82,128,2,28),*[rod(1,23,x,87.5,3.5,4) for x in (32,148)]))
    hw(g,'x16',dark,sub(box(35,26,82,95,5,12),box(37,26.8,86.5,89,5,2)),box(130,26,85,5,5,11))
    hw(g,'latch',light,box(131,26,96,7,4,2))
    hw(g,'power4',dark,sub(box(138,10,100.5,15,14,9),*[rect(1,9,x,z,3,3,10) for x in [142,148] for z in [103,107]]))
    hw(g,'caps',silver,*[rod(1,26,x,101,5,4) for x in (39,48,119,128)])
    # shortest centreline and actual 100 mm storage loop. Arcs tangent to lines.
    global route
    shortest=23+10.5+pi*10
    slack_run=(100-(25+6*pi+.5+9*pi))/2
    def path(t):
        pts=[(47,61.5+t)]
        for cy,cz,r,first,last in [(47+slack_run,67.5,6-t,-90,90),(22,81.5,8+t,-90,-180),(24,82,10+t,180,90)]:
            for a in np.linspace(first*pi/180,last*pi/180,49):pts.append((cy+r*cos(a),cz+r*sin(a)))
        return pts
    # offset of a clockwise bend is opposite to that of the preceding return
    pth=path(0)
    route=dict(nominal=100,required_mm=shortest,allowance=100-shortest,installed_polyline_mm=sum(math.dist(a,c) for a,c in zip(pth,pth[1:])),radii=[6,8,10],start=[70,47,61.5],end=[70,24,92])
    assert shortest<85 and abs(route['installed_polyline_mm']-100)<.01
    def tape(x,w):return prism([(x,y,z) for y,z in path(-.45)+path(.45)[::-1]],(w,0,0))
    hw(g,'ribbon','283D54',*[tape(58+4*i,3.85) for i in range(6)])
    hw(g,'stripe',gold,*[tape(61.85+4*i,.15) for i in range(6)])
    hw(g,'M2',navy,box(59,32,61,22,15,1))
def lower_models():
    g='storage'
    hw(g,'flex_1U','697D8B',sub(box(17,99.5,6.5,150,81.5,40.5),rod(1,173,130,26.75,39,9),box(52,172,14.25,34,10,25),
        *[rod(1,175,x,z,3,7) for x in [27,157] for z in [11.5,42]],*[box(161,104+i*5,11,8,3,30) for i in range(14)]))
    hw(g,'C14',dark,sub(box(52,172,14.25,34,9,25),box(55,174,17,28,8,19)))
    hw(g,'pins',silver,*[box(x,174,z,3,6,1.3) for x,z in [(60,23),(75,23),(67,31)]])
    hw(g,'grill',steel,*[sub(rod(1,180,130,26.75,d,1),rod(1,179,130,26.75,d-2,3)) for d in [12,19,26,33,38]])
    hw(g,'rotor',dark,*rotor(130,26.75,174,19,5,7,1))
    hw(g,'battery','2A3546',box(21,3.8,6.5,187,91.5,8.5),*[box(23+46*i,6,15,44,87,1) for i in range(4)])
    hw(g,'label',light,box(44,24,16,60,25,.1),*[box(151+i*2,66,16,1,15,.1) for i in range(21)])
    hw(g,'ssd',steel,sub(box(42,21,27.5,100,70,9.5),*[rod(2,26,x,y,3,6) for x,y in SSD],
        *[rod(1,y,x,30.5,2.65,3.4) for x in [54,130.6] for y in [20,88.6]]))
    hw(g,'badge',navy,box(54,28,37,72,51,.4))
    hw(g,'sata',gold,box(142,40,29,4,24,3),box(142,66,29,4,10,3))
    hw(g,'leads',accent,box(167,37,16,18,4,41),box(165,63,32,12,4,26.2),box(146,66,31,31,3,1),
        box(199,155,20,12,4,68),box(199,151,88,12,8,8),box(205,112,24,6,6,39),
        box(205,19,63,6,99,4),box(205,19,67,6,6,35),box(153,19,102,58,5,5))
    hw(g,'fan_6015',dark,sub(box(178,166,62,60,15,60),rod(1,165,208,92,56,18),
        *[rod(1,165,x,z,3.5,18) for x in [183,233] for z in [67,117]]))
    hw(g,'extractor','568193',*rotor(208,92,169,27,9,9,1))
motherboard();gpu();riser();lower_models()
print(route,flush=True)





