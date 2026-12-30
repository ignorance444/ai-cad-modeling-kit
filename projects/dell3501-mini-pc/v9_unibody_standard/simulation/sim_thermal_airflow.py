"""Four steady cases. Pressure network, heat balance and a projected flux map."""
import sys
sys.dont_write_bytecode = True
from sim_structural_fea import (HERE, inputs, calculate, np, sp, spsolve, json,
                                plt, INK, SLATE, GOLD, TEAL)
from scipy.optimize import brentq
from scipy.linalg import solve

RHO, CP, CFM = 1.184, 1006., .00047194745
AMBIENT = 25.
CASES = {'A':(20,55,10,0),'B':(20,55,10,14),'C':(28,100,17,0),'D':(28,100,17,18)}
NODES = ['CPU','GPU','PSU','Battery','SATA','Shell']
LIMITS = {'Battery':45,'SATA':55,'PLA':[55,60],'PETG':[70,80],'ABS_ASA':[90,98]}

def airflow(d,rating):
    a = {k:v*1e-6 for k,v in d['vent_areas_mm2'].items()}
    q = {}
    vent_loss = {}
    def loss(area,k=8):
        return RHO*k/(2*area**2)
    # Independent parallel compartments; common pressure on the GPU inlet plenum.
    def branch(inlets,out,head):
        area = sum(a[k] for k in inlets)
        flow = np.sqrt(head/(loss(area)+loss(a[out])))
        for k in inlets:
            q[k] = flow*a[k]/area
        q[out] = -flow
        return flow
    cpu = branch(['io_shield_right','front_lower'],'cpu_rear',45)
    psu = branch(['lower_right_psu_inlet'],'psu_rear',32)
    low = branch(['floor'],'lower_left_vent_panel',.12)
    cover = 'fan_6015_grille' if rating else 'fan_6015_blank_cover'
    outlets = ['gpu_rear','upper_right_exhaust']
    inlet = a['lid']+a['front_upper']
    head = .75
    stall = 32*(rating/18)**2
    # Series opening + cover, with a quadratic 6015 pressure curve when present.
    rc = loss(a['rear_6015'])+loss(a[cover])
    def exhaust(p):
        fan = np.sqrt((p+stall)/(rc+(stall/(rating*CFM)**2 if rating else 0)))
        return [np.sqrt(p/loss(a[k])) for k in outlets]+[fan]
    p = brentq(lambda x:sum(exhaust(x))-np.sqrt((head-x)/loss(inlet)),0,head)
    gpu = sum(exhaust(p))
    for k in ['lid','front_upper']:
        q[k] = gpu*a[k]/inlet
    for k,f in zip(outlets+[cover],exhaust(p)):
        q[k] = -f
    assert abs(sum(q.values()))<1e-10
    q['rear_6015'] = q[cover]  # Same stream, never summed twice.
    for k,f in q.items():
        vent_loss[k] = loss(a[k])*f*f
    total = cpu+gpu+psu+low
    volume = np.prod(d['structural_summary']['case_mm'])*1e-9
    return dict(total_CFM=total/CFM,ACH=total*3600/volume,cover=cover,
                cover_CFM=-q[cover]/CFM,GPU_plenum_Pa=p,
                rear_path_Pa=rc*q[cover]**2,fan_rise_Pa=rc*q[cover]**2-p,
                flow_m3_s=dict(CPU=cpu,GPU=gpu,PSU=psu,lower=low),
                signed_inlet_m3_s=q,vent_loss_Pa=vent_loss,
                signed_inlet_m_s={k:f/a[k] for k,f in q.items()})

def temperatures(d,flow,load,opened=()):
    cpu,gpu,psu,_ = load
    s = d['structural_summary']
    t = s['panel_thickness_mm']*.001
    # Through-wall conduction with two air films. Overlap proxies from the CAD envelopes.
    width,depth,_ = np.diff(d['hardware']['storage_battery'],axis=0)[0]*.001
    wall = width*.0478
    board = width*depth
    def conduct(area,thickness):
        return area/(2/8+thickness/.2)
    # Removing a barrier adds 1 CFM bidirectional mixing in its place.
    mix = RHO*CP*CFM
    gw = mix if 'wall' in opened else conduct(wall,.0035)
    gb = mix if 'board' in opened else conduct(board,t)
    q = flow['flow_m3_s']
    air = np.array([q['CPU'],q['GPU'],q['PSU'],q['lower']*.6,q['lower']*.4,0])
    outside = air*RHO*CP+np.array([.08,.12,.08,.08,.05,.16])
    K = np.diag(outside)
    def link(i,j,g):
        K[i,i] += g
        K[j,j] += g
        K[i,j] -= g
        K[j,i] -= g
    link(0,1,conduct(.035,t))
    link(0,2,conduct(.012,t))
    link(2,3,gw*.65)
    link(2,4,gw*.35)
    link(0,3,gb*.45)
    link(0,4,gb*.55)
    link(3,4,.14)
    link(1,5,.35)
    # Local shell hot spot beside GPU. Redirect, never add, 6% of GPU power.
    source = [cpu,gpu*.94,psu,0,0,gpu*.06]
    dt = solve(K,source,assume_a='pos')
    assert abs(dt@outside-sum(source))<1e-8
    return dict(zip(NODES,dt+AMBIENT))

def simulate(d):
    out = {}
    for code,load in CASES.items():
        flow = airflow(d,load[3])
        t = temperatures(d,flow,load)
        control = {k:temperatures(d,flow,load,k.split('+'))['Battery']
                   for k in ['wall','board','wall+board']}
        margins = {k:(lim-t[k] if k in t else [l-t['Shell'] for l in lim])
                   for k,lim in LIMITS.items()}
        out[code] = dict(W=load[:3],rated_CFM=load[3],air=flow,T_C=t,
                         battery_open_C=control,isolation_delta_C=control['wall+board']-t['Battery'],
                         margin_C=margins)
    return out

def field(d,air):
    # Depth-averaged potential flow: solve graph Laplacian with balanced port fluxes.
    nx,ny = 127,93
    L,W,H = np.asarray(d['structural_summary']['case_mm'])*.001
    dx = L/nx
    assert abs(W/ny-dx)<1e-10
    x,y = (np.arange(nx)+.5)*dx,(np.arange(ny)+.5)*dx
    X,Y = np.meshgrid(x,y)
    rhs = np.zeros_like(X)
    def port(key,mask):
        rhs[mask] += air['signed_inlet_m3_s'][key]/mask.sum()
    port('lid',(Y>.021)&(Y<.158)&(((X>.014)&(X<.112))|((X>.138)&(X<.243))))
    port('front_upper',(Y<dx)&(((X>.022)&(X<.114))|((X>.14)&(X<.235))))
    port('gpu_rear',(Y>W-dx)&(X>.021)&(X<.156))
    port('upper_right_exhaust',(X>L-dx)&(Y>.021)&(Y<.165))
    port('rear_6015',(Y>W-dx)&(abs(X-.208)<.028))
    assert abs(rhs.sum())<1e-10
    def lap(n):
        diff = sp.diags([-1.,1.],[0,1],shape=(n-1,n))
        return diff.T@diff
    A = sp.kronsum(lap(nx),lap(ny),format='csc')
    pot = np.r_[0,spsolve(A[1:,1:],rhs.ravel()[1:])].reshape(ny,nx)
    vy,vx = np.gradient(-pot/(H-.0792-.0032),dx)
    return x*1000,y*1000,vx,vy

def plot(ds,res):
    d = ds['v9']
    assert ds['v8']['vent_areas_mm2']==d['vent_areas_mm2'] and res['v8']==res['v9']
    rows = res['v9']
    fig = plt.figure(figsize=(18,13),facecolor='#f7f9fa')
    def note(x,y,s,size=11,color=INK,weight='normal',align='left'):
        fig.text(x,y,s,fontsize=size,color=color,weight=weight,ha=align)
    note(.05,.94,'01   /   Air exchange',25,weight='bold')
    note(.05,.902,'GPU bay   /   depth-averaged velocity (m/s)     •     projected lid intake, front at bottom     •     reduced model, no CFD certification',13,SLATE)
    note(.95,.94,'V8  =  V9     /     identical vent geometry',14,TEAL,'bold','right')
    fields = {c:field(d,rows[c]['air']) for c in 'CD'}
    vmax = max(np.hypot(u,v).max() for x,y,u,v in fields.values())
    for i,(c,(x,y,u,v)) in enumerate(fields.items()):
        ax = fig.add_axes([.055+.312*i,.562,.277,.272])
        im = ax.imshow(np.hypot(u,v),origin='lower',extent=[0,254,0,186],cmap='viridis',
                       vmin=0,vmax=vmax,aspect='auto')
        ax.streamplot(x,y,u,v,color='#f6fbff',linewidth=.75,density=.93,arrowsize=1.1)
        ax.set(xlabel='X (mm)',ylabel='Y (mm)',xlim=(0,254),ylim=(0,186))
        ax.set_title(['C    /    slotted cover','D    /    18 CFM rating'][i],loc='left',pad=10)
        ax.set_title(f"{rows[c]['air']['rear_path_Pa']:.2f} Pa rear",loc='right',pad=10,color=TEAL,fontsize=11)
    fig.colorbar(im,cax=fig.add_axes([.66,.562,.009,.272]))
    names = ['Lower left out','PSU right in','GPU right out','I/O right in','Floor in','Lid in',
             'Front lower in','Front upper in','GPU rear out','CPU rear out','PSU rear out','6015 bore','Grille (B, D)','Slots (A, C)']
    keys = ['lower_left_vent_panel','lower_right_psu_inlet','upper_right_exhaust','io_shield_right',
            'floor','lid','front_lower','front_upper','gpu_rear','cpu_rear','psu_rear','rear_6015',
            'fan_6015_grille','fan_6015_blank_cover']
    note(.728,.85,'VENT',11,SLATE,'bold')
    note(.90,.85,'mm²',11,SLATE,'bold','right')
    note(.963,.85,'D   m/s',11,SLATE,'bold','right')
    for i,(k,n) in enumerate(zip(keys,names)):
        y = .826-i*.022
        note(.728,y,n)
        note(.90,y,f"{d['vent_areas_mm2'][k]:,.1f}",align='right')
        speed = rows['D']['air']['signed_inlet_m_s'].get(k)
        note(.963,y,'–' if speed is None else f'{abs(speed):.2f}',color=TEAL,align='right')
    note(.05,.45,'02   /   Steady temperatures',23,weight='bold')
    note(.05,.412,'Air nodes + local shell estimate     /     25 °C ambient     /     dashed lines apply to the indicated nodes only',12,SLATE)
    ax = fig.add_axes([.057,.092,.604,.278])
    ax.set_facecolor('#f7f9fa')
    colors = ['#ae6812','#368c8e','#d95936','#153e5c']
    for i,(c,row) in enumerate(rows.items()):
        bars = ax.bar(np.arange(6)+.216*(i-1.5),list(row['T_C'].values()),width=.207,color=colors[i])
        ax.bar_label(bars,fmt='%.1f',fontsize=9,padding=3)
    for h in [45,55,70,90]:
        ax.axhline(h,color='#788c99',lw=.95,ls='--',zorder=0)
    ax.set_xticks(np.arange(6),['CPU / board','GPU','1U PSU','Battery','SATA','Shell peak'])
    ax.set(ylim=(20,100),yticks=[25,35,45,55,70,80,90,100],ylabel='Temperature (°C)',xlim=(-.52,5.52))
    for i,(x,text) in enumerate(zip([.704,.826,.893,.967],['CASE','REAR*','TOTAL*','ACH'])):
        note(x,.368,text,11,SLATE,'bold','right' if i else 'left')
    for i,(c,row) in enumerate(rows.items()):
        y = .335-.034*i
        note(.704,y,f"{c}   {sum(row['W'])} W",12,colors[i],'bold')
        air = row['air']
        for x,k,fmt in [(.826,'cover_CFM','.1f'),(.893,'total_CFM','.1f'),(.967,'ACH',',.0f')]:
            note(x,y,format(air[k],fmt),12,align='right')
    note(.704,.194,'* CFM    /    A, C passive    •    B 14    •    D 18 rated',10,SLATE)
    note(.704,.145,'PROJECT SCREENING LIMITS    /    °C',11,TEAL,'bold')
    note(.704,.115,'Battery   45       HDD   55       PLA   55–60',12)
    note(.704,.086,'PETG   70–80       ABS / ASA   90–98',12)
    note(.055,.032,'ACH uses gross case volume. Rear bore and selected cover are in series. Air temperatures do not predict cell, disk or chip temperatures.',11,SLATE)
    with (HERE/'sim_thermal_airflow.png').open('wb') as f:
        fig.savefig(f,format='png',dpi=180)
    plt.close(fig)

if __name__=='__main__':
    ds = inputs()
    thermal = {v:simulate(d) for v,d in ds.items()}
    structural,_ = calculate(ds)
    out = dict(model='Python / SciPy reduced-order, not certified CFD or structural validation',
               ambient_C=AMBIENT,screening_C=LIMITS,power_order=['CPU','GPU','PSU'],
               inputs={v:{k:d[k] for k in ('vent_areas_mm2','structural_summary')} for v,d in ds.items()},
               thermal=thermal,structural=structural)
    plot(ds,thermal)
    (HERE/'simulation_results.json').write_text(json.dumps(out,indent=2,allow_nan=False),encoding='utf-8')
    for k,row in thermal['v9'].items():
        a = row['air']
        print(k,row['T_C'],row['battery_open_C'],a['total_CFM'],a['ACH'],a['cover_CFM'],a['rear_path_Pa'])
