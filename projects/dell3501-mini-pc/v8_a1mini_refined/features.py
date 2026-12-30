"""Print-specific construction, run in the common chassis namespace before hardware."""
grille='fan_6015_grille'
blank='fan_6015_blank_cover'
seams={}
def key_pair(layer,axis,origin,size):
    # A rectangular tenon extends the inner edge of the lap into the mating skin.
    l,r=layer+'_L',layer+'_R'
    parts[l]=add(parts[l],box(*origin,*size))
    cut(r,box(*(np.array(origin)-.2),*(np.array(size)+.4)))
    seams[layer]=dict(key_xyz_mm=size,origin=origin,lap_mm=13.9 if axis==2 else 4,
                      clearance_mm=.2)
def laps():
    for layer,z,y in [('floor',0,46),('insulator',51,103),('deck',76,82),('lid',128.8,82)]:
        # Relieve the right skin 0.20 at the contact face. Keep full stock under the key.
        lo=layer=='floor'
        cut(layer+'_R',box(119.9,5,z+3 if lo else z-.1,14.3,176,.3))
        key_pair(layer,2,[119.9,y-4,z],[4,8,3.2])
    for layer,x,y,t,z,h,k in [('front',126.9,0,5,0,132,56),('partition',110.8,95.6,3.5,7,40,19)]:
        l,r=layer+'_L',layer+'_R'
        half=(t-.2)/2
        parts[l]=add(parts[l],box(x,y,z,4.2,half,h))
        cut(r,box(x,y-.1,z-.2,4.4,half+.3,h+.4))
        key_pair(layer,1,[x,y+half,k],[4.2,t-half,8])

def unite(name,ns,desc,up,extra=()):
    # Keep a single BRep and rebind every fastener to the finished part.
    body=add(parts[ns[0]],*[parts[n] for n in ns[1:]],*extra)
    for j in bolts:
        j['parts']=list(dict.fromkeys(name if n in ns else n for n in j['parts']))
    for n in ns:
        for table in (parts,labels,colors,groups,orient):del table[n]
    part(name,body,shell,desc,up)
def rounded(z,h):
    s=box(0,0,z,254,186,h)
    return s.fillet(4,s.edges().filter_by(b.Axis.Z))
def unify():
    # Full outline extends under/over the removable walls. Trim the latter consistently.
    mask=rounded(3.2,125.6)
    for n in set(sum(side.values(),[])+sum(back.values(),[])+['front_L','front_R']):
        parts[n]=parts[n].intersect(mask)[0]
    for name,z in [('floor',0),('lid',128.8)]:
        rim=sub(rounded(z,3.2),box(3,5.1,z-1,248,175.8,6))
        ns=[name+'_L',name+'_R']
        if name=='floor':
            ns+=['partition_L','partition_R']+[n for n in parts if n.startswith('corner_')]
            unite('unibody_base_tub',ns,'R4 底壳、四柱与隔仓墙','Z',[rim])
        else:unite('unibody_lid',ns,'R4 蜂窝盖','-Z',[rim])
    for name,label in [('insulator','隔热中板'),('deck','显卡层板')]:
        unite('unibody_'+name,[name+'_L',name+'_R'],label,'-Z')
    unite('unibody_front',['front_L','front_R','beam_F'],'R4 前板与上梁','Y')
    unite('rear_vent_beam',['gpu_rear_vent','beam_B'],'后排风板与上梁','-Y')
    unite('duct',['mobo_fan_duct_shroud','duct_extension'],'一体导风罩','Z')
    unite('tail_slide',['tail_keeper_87','tail_keeper_107'],'尾撑滑座','Z',[box(240,91,74,9,12,2)])
    unite('fan_clamp',['fan_nuts_67','fan_nuts_117'],'风扇压框','Y',
          [box(x,162,69,4,4,47) for x in (178,234)])

def covers():
    # Common screw pattern passes through the panel into two deep nut channels.
    s=add(rod(1,186,208,92,61,2.2),*[box(192,186,z,41,2.2,15) for z in (53,116)])
    outer=[e for e in s.edges() if abs(bb(e)[0,1]-188.2)<1e-5]
    s=s.chamfer(.55,None,outer)
    part(grille,s,accent,'6015 蜂窝防指罩','Y')
    part(blank,s,accent,'无风扇细缝通风盖','Y')
    cuts[blank]=cuts[grille].copy()
    aperture=rod(1,185,208,92,55.6,5)
    pitch=7.5
    for i,j in itertools.product(range(-5,6),repeat=2):
        x=i*pitch*sqrt(3)/2
        z=(j+.5*(i%2))*pitch
        if math.hypot(x,z)>30:continue
        tool=hexagon(1,185,208+x,92+z,6.55,5)
        if math.hypot(x,z)>24:tool=tool.intersect(aperture)[0]
        cut(grille,tool)
    for i in range(-7,8):
        dx=i*3.5
        cut(blank,slot(1,185,208+dx,92,1.9,2*sqrt(26**2-dx**2),5))

covers()
if not BIG:laps()
for n,s in list(parts.items()):
    if cuts[n]:parts[n]=sub(s,*cuts[n])
    print('cut',n,flush=True)
if BIG:unify()
WHITE='F4F4EF'
YELLOW='FFBE16'
for n,s in parts.items():
    dims=bb(s)[1]-bb(s)[0]
    print('solid',n,len(s.solids()),dims,flush=True)
    assert s.is_valid and len(s.solids())==1 and max(dims)<=LIMIT+1e-6,n
    colors[n]=WHITE if n.startswith(('front_','floor_','insulator_','deck_','lid_','partition_','unibody_','beam_')) else YELLOW
