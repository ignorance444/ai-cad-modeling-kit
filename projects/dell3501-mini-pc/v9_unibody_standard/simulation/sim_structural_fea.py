"""Simply supported Kirchhoff plate, curvature-energy finite differences in SI."""
import sys
import json
import os
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
from tempfile import TemporaryDirectory
_cache = TemporaryDirectory(dir=HERE)
os.environ['MPLCONFIGDIR'] = _cache.name
os.environ['MPLBACKEND'] = 'Agg'
os.environ['OPENBLAS_NUM_THREADS'] = '1'
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

MATERIALS = {'PETG':(2.1,20), 'ABS':(2.3,22), 'ASA':(2.1,20)}
LOAD = .85*9.81*1.5
NU = .35
INK, SLATE, GOLD, TEAL = '#152e42','#486176','#efa431','#087c83'
CM = LinearSegmentedColormap.from_list('deflection',['#f0f6f8','#abd9db','#208e9a','#164666','#102436'])
plt.rcParams.update({'font.size':11,'text.color':INK,'axes.labelcolor':SLATE,
                     'axes.titleweight':'bold','axes.titlecolor':INK,'axes.spines.top':False,
                     'axes.spines.right':False,'axes.edgecolor':'#a2b5c0',
                     'xtick.color':SLATE,'ytick.color':SLATE,'font.family':'DejaVu Sans'})

def inputs():
    return {v:json.loads((HERE.parents[1]/folder/'verification.json').read_bytes())
            for v,folder in [('v8','v8_a1mini_refined'),('v9','v9_unibody_standard')]}

def derivatives(n,h):
    # Boundary displacement zero. Edge rotations free (natural moment condition).
    L = sp.diags([1.,-2.,1.],[-1,0,1],shape=(n-1,n-1))/h**2
    G = sp.diags([1.,-1.],[0,-1],shape=(n,n-1))/h
    return L,G

def plate(d,eta,nx=94,ny=66):
    s = d['structural_summary']
    support = np.asarray(s['supports_xyz_mm'])
    lx,ly = np.ptp(support,axis=0)*.001
    t = s['panel_thickness_mm']*.001
    hx,hy = lx/nx,ly/ny
    x,y = np.arange(nx+1)*hx,np.arange(ny+1)*hy
    seam = d['seam_audit']['seams'].get('deck')
    def fraction(u):
        if not seam:
            return np.ones_like(u)
        left = (seam['origin'][0]-support[:,0].min())*.001
        right = left+seam['lap_mm']*.001
        overlap = np.clip(np.minimum(u+hx/2,right)-np.maximum(u-hx/2,left),0,hx)
        return 1-(1-eta)*overlap/hx
    # D, nu and twisting terms included in the discrete bending energy.
    Lx,Gx = derivatives(nx,hx)
    Ly,Gy = derivatives(ny,hy)
    X = sp.kron(sp.eye(ny-1),Lx,format='csr')
    Y = sp.kron(Ly,sp.eye(nx-1),format='csr')
    B = sp.kron(Gy,Gx,format='csr')
    D0 = 2.1e9*t**3/(12*(1-NU**2))
    D = D0*np.tile(fraction(x[1:-1]),ny-1)
    Dc = D0*np.tile(fraction(x[:-1]+hx/2),ny)
    K = (X.T@sp.diags(D)@(X+NU*Y)+Y.T@sp.diags(D)@(Y+NU*X)
         +2*(1-NU)*B.T@sp.diags(Dc)@B).tocsc()
    # Uniform pressure over the projected GPU footprint clipped to the span.
    def width(u,h,lo,hi):
        return np.maximum(0,np.minimum(u[1:-1]+h/2,hi)-np.maximum(u[1:-1]-h/2,lo))
    a,b = np.array(d['hardware']['gpu_pcb'])[:,:2]
    center = ((a+b)/2-support.min(0))*.001
    half = np.array(d['GPU_max'][:2])*.0005
    w = np.outer(width(y,hy,center[1]-half[1],center[1]+half[1]),
                 width(x,hx,center[0]-half[0],center[0]+half[0])).ravel()
    pressure = w/w.sum()*LOAD/(hx*hy)
    u = spsolve(K,pressure)
    assert np.linalg.norm(K@u-pressure)/np.linalg.norm(pressure)<1e-6
    disp = np.pad(u.reshape(ny-1,nx-1),1)*1000
    sx = -6*D*((X+NU*Y)@u)/t**2
    sy = -6*D*((Y+NU*X)@u)/t**2
    # Average cell twists at interior nodes. Include the corner twisting limit.
    twist = (-6*(1-NU)*Dc*(B@u)/t**2).reshape(ny,nx)
    tau = sum(twist[j:j+ny-1,i:i+nx-1] for i in range(2) for j in range(2)).ravel()/4
    vm = max(np.sqrt(sx*sx+sy*sy-sx*sy+3*tau*tau).max(),np.sqrt(3)*abs(twist).max())
    return disp,dict(mm=disp.max(),bending_MPa=max(abs(sx).max(),abs(sy).max())/1e6,
                     von_Mises_MPa=vm/1e6,stiffness_N_mm=LOAD/disp.max())

def calculate(ds):
    fields,results = {},{}
    for v,d in ds.items():
        s = d['structural_summary']
        assert len(s['supports_xyz_mm'])==4
        fields[v],base = plate(d,.45)
        fine = plate(d,.45,141,99)[1]
        sensitivity = {str(e):plate(d,e)[1] for e in [.25,.70]} if v=='v8' else {}
        mats = {}
        # Geometry and Poisson ratio fixed: compliance scales as 1/E, stress is invariant.
        for m,(E,allow) in MATERIALS.items():
            pcr = np.pi**2*(E*1000)*(.5*13**4/12)/(s['case_mm'][2]-2*s['panel_thickness_mm'])**2
            mats[m] = dict(base,E_GPa=E,mm=base['mm']*2.1/E,
                           stiffness_N_mm=base['stiffness_N_mm']*E/2.1,
                           allowable_MPa=allow,SF=allow/base['von_Mises_MPa'],
                           Euler_N_per_post=pcr,Euler_SF=pcr/(LOAD/4))
        joints = [j for j in d['joints'] if j['use']=='隔板与侧板' and
                  any('deck' in n for n in j['parts'])]
        assert len(joints)==4
        pair = min(j['engagement_mm'] for j in joints)
        shear_area = .5*np.pi*2.46*pair
        force = LOAD/len(joints)
        results[v] = dict(materials=mats,PETG_refined=fine,PETG_seam_sweep=sensitivity,
                          deck_bolts=len(joints),load_N_per_bolt=force,engagement_mm=pair,
                          thread_area_mm2=shear_area,thread_SF=60*shear_area/force,
                          single_nut_SF=60*shear_area/force/2,bolt_shear_SF=60*5.03/force)
    def gain(r):
        return 100*(r['mm']/results['v9']['materials']['PETG']['mm']-1)
    results['gain_percent'] = {e:gain(r) for e,r in results['v8']['PETG_seam_sweep'].items()}
    results['gain_percent']['0.45'] = gain(results['v8']['materials']['PETG'])
    results['GPU_design_load_N'] = LOAD
    return results,fields

def plot(ds,r,fields):
    fig = plt.figure(figsize=(16,10),facecolor='#f7f9fa')
    fig.text(.055,.926,'03   /   GPU deck bending',size=26,weight='bold')
    fig.text(.056,.882,'Kirchhoff plate   /   finite differences     •     0.85 kg × 1.5 g     •     PETG maps     •     simply supported edges',color=SLATE,size=13)
    fig.text(.95,.927,f"+{r['gain_percent']['0.45']:.1f}%   stiffness",ha='right',size=20,color=TEAL,weight='bold')
    for i,v in enumerate(ds):
        ax = fig.add_axes([.055+.447*i,.447,.407,.354])
        lx,ly = np.ptp(ds[v]['structural_summary']['supports_xyz_mm'],axis=0)
        im = ax.imshow(fields[v],extent=(0,lx,0,ly),origin='lower',vmin=0,
                       vmax=max(u.max() for u in fields.values()),cmap=CM,aspect='auto')
        ax.contour(np.linspace(0,lx,fields[v].shape[1]),np.linspace(0,ly,fields[v].shape[0]),
                   fields[v],levels=7,colors='white',linewidths=.6,alpha=.6)
        if i==0:
            ax.axvspan(119.9-9.5,133.8-9.5,alpha=.21,color=GOLD)
        ax.set_title(['V8    /    45% rigidity in lap','V9    /    continuous'][i],loc='left',pad=10)
        ax.set_title(f"{fields[v].max():.4f} mm",loc='right',pad=10,color=TEAL)
        ax.set(xlabel='Span X (mm)',ylabel='Y (mm)')
    fig.colorbar(im,cax=fig.add_axes([.93,.447,.012,.354]),label='mm')
    for j,(key,title) in enumerate([('mm','Peak deflection   /   mm'),('bending_MPa','Normal bending stress   /   MPa'),('SF','Equivalent stress safety factor')]):
        ax = fig.add_axes([.057+.313*j,.105,.26,.196])
        for i,v in enumerate(ds):
            vals = [m[key] for m in r[v]['materials'].values()]
            bars = ax.bar(np.arange(3)+.35*(i-.5),vals,width=.33,color=[GOLD,TEAL][i])
            ax.bar_label(bars,fmt='%.3f' if j<2 else '%.1f',padding=3,fontsize=10)
        ax.set_xticks(np.arange(3),MATERIALS.keys())
        ax.set_ylim(0,ax.get_ylim()[1]*1.2)
        ax.set_title(title,loc='left',fontsize=13)
    fig.text(.06,.035,'V8   /   lap',color='#ac6500',weight='bold')
    fig.text(.16,.035,'V9   /   solid',color=TEAL,weight='bold')
    fig.text(.94,.035,'Reduced-order comparison only    /    no creep, holes or local bearing',ha='right',color=SLATE)
    with (HERE/'sim_structural_comparison.png').open('wb') as f:
        fig.savefig(f,format='png',dpi=180)
    plt.close(fig)

if __name__=='__main__':
    ds = inputs()
    results,fields = calculate(ds)
    plot(ds,results,fields)
    print(json.dumps(results,indent=2))
