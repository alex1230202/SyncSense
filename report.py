"""Build the README figure and an offline paired-trial viewer."""
import csv
import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np


def read(name):
    with Path('results',name+'.csv').open() as f:
        return list(csv.DictReader(f))


def main():
    summary = read('summary')
    trials = read('trials')
    replay = read('replay')
    plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,
                         'axes.edgecolor':'#ced8de','text.color':'#122d44',
                         'axes.labelcolor':'#122d44','font.size':10})
    fig,(a,b) = plt.subplots(1,2,figsize=(11,4.7))
    fig.subplots_adjust(left=.08,right=.97,wspace=.28,bottom=.17,top=.73)
    fig.text(.08,.90,'SyncSense   /   When timing dominates bandwidth',fontsize=18,weight='bold')
    fig.text(.08,.82,'6 receivers    •    16-QAM    •    22 dB    •    120 paired positions per condition',color='#48667c')
    for scene,color,title in [('clean','#00877c','Aligned'),('clock10','#4167b8','+10 ns'),('clock50','#d3572e','+50 ns')]:
        group = [r for r in summary if r['scene']==scene and r['solver']=='LS']
        a.semilogy([10,20,40],[float(r['p95']) for r in group],'o-',color=color,lw=2,label=title)
    a.set(xticks=[10,20,40],xlabel='Occupied bandwidth (MHz)',ylabel='P95 position error (m)  /  LS',ylim=(.02,15))
    a.legend(frameon=False,loc='center right')
    for solver,color in [('LS','#d3572e'),('robust','#00877c')]:
        errors = sorted(float(r['error_m']) for r in trials if r['solver']==solver and r['scene']=='clock50' and r['mhz']=='20')
        b.step(errors,np.arange(1,121)/120,where='post',lw=2,color=color,label=solver)
    b.axhline(.95,ls=':',color='#617485')
    b.set(xlabel='Position error (m)  /  20 MHz, +50 ns',ylabel='Cumulative fraction',ylim=(0,1.04),xlim=(0,10))
    b.legend(frameon=False,loc='lower right')
    for ax in (a,b):
        ax.grid(alpha=.2)
    fig.savefig('results/overview.png',dpi=155)
    data = [[r['scene'],int(r['mhz']),r['solver'],*[round(float(r[k]),5) for k in
            ('x','y','xhat','yhat','error_m','bit_errors','offset_ns')]] for r in trials+replay]
    page = Path('template.html').read_text(encoding='utf8')
    Path('SyncSense.html').write_text(page.replace('/*DATA*/',json.dumps(data,separators=(',',':'))),encoding='utf8')


if __name__=='__main__':
    main()
