import itertools,json,runpy,sys,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from astropy.io import fits
p,filters=map(Path,sys.argv[1:])
model=runpy.run_path(str(filters/'modello.py'))
local=runpy.run_path(str(p/'misura.py'))['local']
labels=('ha','nii6583','nii6548')
rest=(6562.85,6583.45,6548.05)
curves={}
for band in ('Halpha','r_SDSS'):
    leaf=band+'.xml'
    root=ET.fromstring(model['read'](leaf,model['PINS'][leaf]))
    samples=np.array([[float(x.text) for x in row] for row in root.findall('.//{*}TABLEDATA/{*}TR')])
    x,y=samples.T
    assert np.all(np.diff(x)>0) and np.all(y>=0)
    curves[band]=(x,y)
with fits.open(p/'dap-mirror.fits',memmap=True) as hdus:
    table=hdus['PM_ELINES'].data
    v={wl:{int(row['id'].split('.')[1]):float(row['vel']) for row in table[
                           (table['model']=='eline')&np.isclose(table['wl'],wl,atol=.01,rtol=0)]} for wl in rest}
centers,fluxes=[],[]
with np.load(p/'diretto.npz',allow_pickle=False) as data:
    for k,f,i,m in zip(data['fiber'],data['flux'],data['ivar'],data['mask'],strict=True):
        if not all(k in v[wl] for wl in rest): continue
        wl=[l*(1+v[l][k]/299792.458) for l in rest]
        q=[local(data['wave'],f,i,m,x,2.5) for x in wl]
        if not all(x is not None and x['snrDiagonal']>=10 for x in q): continue
        centers.append(wl)
        fluxes.append([x['flux'] for x in q])
centers,fluxes=np.array(centers),np.array(fluxes)
def passband(band,shift,exp,alpha):
    x,y=curves[band]
    x=x+shift
    grid=np.unique(np.r_[x, np.linspace(x[0],x[-1],4097)])
    c=np.trapezoid(np.interp(grid,x,y)*grid**exp*(grid/6562.85)**alpha,grid)
    line=fluxes*np.interp(centers,x,y,left=0,right=0)*centers**exp
    return c,line
results=[]
for mode,shift,alpha in itertools.product(('photonBoth','nominalSVO'),(-10,0,10),(-2,0,2)):
    c,h=passband('Halpha',shift,1 if mode=='photonBoth' else 0,alpha)
    k,r=passband('r_SDSS',0,1,alpha)
    ha_total=h.sum(axis=1)
    removed=(c/k)*r.sum(axis=1)/ha_total
    n_fraction=h[:,1:].sum(axis=1)/ha_total
    assert np.all((removed>0)&(removed<1)) and np.all((n_fraction>0)&(n_fraction<1))
    results.append(dict(mode=mode,shift=shift,alpha=alpha,removed=np.quantile(removed,[.1,.5,.9]).tolist(),
                        nitrogen=np.quantile(n_fraction,[.1,.5,.9]).tolist()))
print(json.dumps({"fiberCount":len(centers),"scenarios":len(results),"removedMedianRange":[min(r['removed'][1] for r in results),max(r['removed'][1] for r in results)],"nitrogenMedianRange":[min(r['nitrogen'][1] for r in results),max(r['nitrogen'][1] for r in results)],"nominal":[r for r in results if r['shift']==r['alpha']==0]}))
