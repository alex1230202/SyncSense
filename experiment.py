"""Paired Monte Carlo experiments. Run from repository root."""
import csv
from pathlib import Path
import numpy as np
from radio import locate, receive

OUT = Path('results')
OUT.mkdir(exist_ok=True)


def write(name,rows):
    with (OUT/name).open('w',newline='') as f:
        w = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def sample(seed,xy,bw,scene,ns,packet,robust):
    t,errors,bits,evm = packet
    stamps = t.copy()
    stamps[1] += ns*1e-9
    pos = locate(stamps,robust)
    return dict(seed=seed,scene=scene,mhz=bw,solver='robust' if robust else 'LS',
                offset_ns=ns,x=xy[0],y=xy[1],xhat=pos[0],yhat=pos[1],
                error_m=np.linalg.norm(pos-xy),bit_errors=errors,bits=bits,evm=evm,
                **{f'rx{i}_ns':t*1e9 for i,t in enumerate(stamps)})


def main():
    rows = []
    for seed in range(1001,1121):
        xy = np.random.default_rng(seed+70000).uniform([5,5],[75,55])
        for bw in (10,20,40):
            for channel in ('los','echo','nlos','mixed'):
                packet = receive(seed,xy,bw,channel)
                cases = [('clean',0),('clock10',10),('clock50',50)] if channel=='los' else [(channel,50 if channel=='mixed' else 0)]
                for scene,ns in cases:
                    for robust in (False,True):
                        rows.append(sample(seed,xy,bw,scene,ns,packet,robust))
    write('trials.csv',rows)
    summary = []
    for s,b,m in dict.fromkeys((r['scene'],r['mhz'],r['solver']) for r in rows):
        group = [r for r in rows if (r['scene'],r['mhz'],r['solver'])==(s,b,m)]
        e = np.array([r['error_m'] for r in group])
        summary.append(dict(scene=s,mhz=b,solver=m,n=len(e),
                            ber=sum(r['bit_errors'] for r in group)/sum(r['bits'] for r in group),
                            p50=np.median(e),p95=np.percentile(e,95),
                            rmse=np.mean(e**2)**.5,over5=np.mean(e>5)))
    write('summary.csv',summary)
    replay = []
    xy = np.array([29.,36.])
    for i,(t,ns) in enumerate(np.loadtxt('clocks.csv',delimiter=',',skiprows=1)):
        packet = receive(5000+i,xy,20)
        for robust in (False,True):
            replay.append(dict(time_s=t,**sample(5000+i,xy,20,'PTP',ns,packet,robust)))
    write('replay.csv',replay)


if __name__=='__main__':
    main()
