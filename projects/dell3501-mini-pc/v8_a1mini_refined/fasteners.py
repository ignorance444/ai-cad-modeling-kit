
"""Physical fastener envelopes. All lengths under head except flush heads."""
from nanocct.BRepPrimAPI import BRepPrimAPI_MakeCone
fasteners={}
def make_bolts():
    for i,j in enumerate(bolts,1):
        a='XYZ'.index(j['axis'])
        t=j['entry'][a];e=j['end'];sgn=1 if e>t else -1
        u,v=[x for r,x in enumerate(j['entry']) if r!=a]
        L=j['length']; n='M3_%03d'%i
        p=pt(a,t,u,v)
        def shaft(k,l,d):return rod(a,min(t+k*sgn,t+l*sgn),u,v,d,l-k)
        if j['head']=='沉头':
            head=b.Solid(BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(*p),gp_Dir(*vec(a,sgn))),3,1.5,1.5).Shape())
            start=1.45
        else:
            d,h=j['head_dh']
            head=shaft(-h,0,d);start=-.03
        bolt=add(head,shaft(start,L,3.))
        fasteners[n]=bolt
        j['id']=n
        assert bolt.is_valid and len(bolt.solids())==1
        if j['nut']:
            seat=j['nut_seat']
            # Nominal clocking gap, < one sixth of the 0.5 mm pitch.
            engagement=0.
            for k,offset in enumerate((0,THIN+.05)):
                base=seat+sgn*offset-(THIN if sgn<0 else 0)
                h=hexagon(a,base,u,v,5.5,THIN)
                if j['sidefeed']:h=h.rotate(b.Axis((u,v,0),(0,0,1)),90)
                fasteners[n+'_nut'+str(k)]=sub(h,rod(a,base-.1,u,v,3.1,THIN+.2))
                engagement+=min(THIN,max(0,L-abs(seat-t)-offset))
            assert L-abs(seat-t)>=2*THIN+.5/6
        else:
            engagement=L-abs(e-t)
            assert 2.5<=engagement<=3.5
        j['engagement_mm']=round(engagement,3)
        assert engagement>=2.5
def slide_test():
    # Sweep of conservative cuboids incl. the two rows of bottom socket heads; disconnect leads first.
    shapes=[box(-160,18.6,17.4,266,11.4,9.0),box(-160,18.6,24,320,76.6,3),*[box(-160,y-5,19.5,296,10,8) for y in (25.14,86.86)],box(-160,18.6,27,308,74.7,10.5)]
    exclude={'storage_ssd','storage_sata','storage_badge','storage_leads','sata_caddy','lower_left_vent_panel'}
    for j in bolts:
        if any(k in exclude for k in j['parts']):exclude.update([j['id'],j['id']+'_nut0',j['id']+'_nut1'])
    test={}; 
    for n,s in {**parts,**fasteners}.items():
        if n in exclude:continue
        v=0
        for m in shapes:
            p,q=bb(m),bb(s)
            if not np.all(np.minimum(p[1],q[1])-np.maximum(p[0],q[0])>1.e-6):continue
            hits=s.intersect(m)
            if hits is not None:
                if not isinstance(hits,(list,tuple,b.ShapeList)):hits=[hits]
                v+=sum(abs(sol.volume) for h in hits for sol in h.solids())
        if v>1e-7:print('SLIDE',n,v,flush=True)
        test[n]=round(v,7)
    return test
make_bolts()
