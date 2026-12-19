"""Reconstruct Tables 2–3 and fixed-angle comparisons from saved per-trial data."""
import csv
import json
import os
from pathlib import Path
import numpy as np
os.environ.setdefault('MPLBACKEND','Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent
REF=ROOT/'results/reference'
OUT=ROOT/'results/reproduced'

def rows(path):
    with path.open(newline='') as stream: return list(csv.DictReader(stream))

def escaped(row): return row['termination'] in ['destination_line','boundary_exit']
def arrived(row): return row['termination']=='destination_line'

def write_csv(path,data):
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(data[0]));writer.writeheader();writer.writerows(data)

def interval(pairs,seed,reps,paired_frame=False):
    """Layout bootstrap, retaining unsuccessful pairs in the sampling frame."""
    groups={}
    for base,rule in pairs:
        if paired_frame and not (escaped(base) and escaped(rule)): continue
        values=groups.setdefault(int(base['source_layout']),[])
        if escaped(base) and escaped(rule): values.append(float(rule['path_length_m'])-float(base['path_length_m']))
    totals=np.asarray([[sum(v),len(v)] for _,v in sorted(groups.items())],float)
    rng=np.random.default_rng(seed)
    sample=rng.integers(0,len(totals),size=(reps,len(totals)))
    draws=totals[sample].sum(axis=1)
    return np.quantile(draws[:,0]/draws[:,1],[.025,.975]).tolist()

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    base={int(r['seed']):r for r in rows(REF/'fixed_30.csv')}
    mapping=json.loads((ROOT/'configs/identifier_mapping.json').read_text())['rules']
    order=['clockwise_10_50','repeated_10','repeated_25','heading_gated_25','counterclockwise_10_50','cyclic_30_10_10']
    names={r['id']:r['name'] for r in mapping}
    expected={
        'clockwise_10_50':(997,970,1,4.02,2.78,5.31,58.1),
        'repeated_10':(997,979,0,1.69,.58,2.85,32.2),
        'repeated_25':(996,970,1,.10,-.76,.98,3.9),
        'heading_gated_25':(997,967,1,-.04,-.38,.34,-.4),
        'counterclockwise_10_50':(69,68,31,30.26,16.40,44.98,1247.),
        'cyclic_30_10_10':(100,99,0,1.35,-2.24,5.59,29.5)}
    results=[];checks=[]
    for key in order:
        data=rows(REF/f'{key}.csv');pairs=[(base[int(r['seed'])],r) for r in data]
        both=[(b,r) for b,r in pairs if escaped(b) and escaped(r)]
        saved=json.loads((REF/f'{key}_uncertainty.json').read_text())
        # The heading-gated analysis sampled the paired-escape frame; the other
        # five analyses retained every original layout in the sampling frame.
        ci=interval(pairs,saved['bootstrap_seed'],saved['bootstrap_samples'],key=='heading_gated_25')
        row=dict(rule=names[key],trials=len(data),escapes=sum(map(escaped,data)),arrivals=sum(map(arrived,data)),
            new_failures=sum(escaped(b) and not escaped(r) for b,r in pairs),paired_escapes=len(both),
            path_change_m=float(np.mean([float(r['path_length_m'])-float(b['path_length_m']) for b,r in both])),
            path_ci_low_m=ci[0],path_ci_high_m=ci[1],
            cycle_change=float(np.mean([int(r['control_cycles'])-int(b['control_cycles']) for b,r in both])))
        values=(row['escapes'],row['arrivals'],row['new_failures'],round(row['path_change_m'],2),round(ci[0],2),round(ci[1],2),round(row['cycle_change'],1))
        matched=values==expected[key]
        checks.append(dict(item=names[key],report_matched=matched,computed=values,report=expected[key],
            saved_interval_matches=bool(np.allclose(ci,saved['mean_paired_path_change_95_percent_ci_m'],rtol=0,atol=1e-10))))
        results.append(row)
    write_csv(OUT/'table_3.csv',results)
    fixed=[]
    directory=REF/'fixed_angle_sensitivity'
    baseline=json.loads((directory/'fixed30.json').read_text())
    bykey={(r['layout_id'],r['trial']):r for r in baseline}
    for path in sorted(directory.glob('fixed*.json')):
        data=json.loads(path.read_text());pairs=[(bykey[(r['layout_id'],r['trial'])],r) for r in data]
        both=[(b,r) for b,r in pairs if b['destination_success'] and r['destination_success']]
        fixed.append(dict(angle=int(path.stem[5:]),trials=len(data),escapes=sum(r['success'] for r in data),
            arrivals=sum(r['destination_success'] for r in data),
            new_escape_failures=sum(b['success'] and not r['success'] for b,r in pairs),paired_arrivals=len(both),
            path_change_m=float(np.mean([(r['raw_path_px']-b['raw_path_px'])*.05 for b,r in both])),
            cycle_change=float(np.mean([r['control_cycles']-b['control_cycles'] for b,r in both]))))
    write_csv(OUT/'fixed_angle_sensitivity.csv',fixed)
    fig,axes=plt.subplots(1,2,figsize=(11,4.5))
    labels=[r['rule'] for r in results]
    means=np.array([r['path_change_m'] for r in results]);lo=np.array([r['path_ci_low_m'] for r in results]);hi=np.array([r['path_ci_high_m'] for r in results])
    axes[0].errorbar(means,np.arange(6),xerr=[means-lo,hi-means],fmt='o',capsize=3)
    axes[0].set_yticks(np.arange(6),labels);axes[0].invert_yaxis();axes[0].axvline(0,color='grey',lw=1)
    axes[0].set_xlabel('Path change on paired escapes (m)\n95% layout bootstrap interval')
    axes[1].plot([r['angle'] for r in fixed],[r['cycle_change'] for r in fixed],'o-')
    axes[1].axhline(0,color='grey',lw=1);axes[1].set_xlabel('Fixed recovery angle (degrees)');axes[1].set_ylabel('Cycle change on paired arrivals')
    fig.tight_layout();fig.savefig(ROOT/'figures/feedback_comparison.png',dpi=180);plt.close(fig)
    (OUT/'verification.json').write_text(json.dumps(checks,indent=2,ensure_ascii=False))
    text=['| Rule | Escapes | Arrivals | New failures | Path change (m), 95% CI | Cycle change |','|---|---:|---:|---:|---:|---:|']
    for r in results:text.append(f"| {r['rule']} | {r['escapes']}/{r['trials']} | {r['arrivals']} | {r['new_failures']} | {r['path_change_m']:+.2f} [{r['path_ci_low_m']:.2f}, {r['path_ci_high_m']:.2f}] | {r['cycle_change']:+.1f} |")
    (OUT/'table_3.md').write_text('\n'.join(text)+'\n')
    if not all(c['report_matched'] and c['saved_interval_matches'] for c in checks):
        raise AssertionError('A report or saved-output discrepancy was found; see results/reproduced/verification.json.')
    print('Table 3: all six rule rows and confidence intervals matched. Fixed-angle results and figure regenerated.')

if __name__=='__main__':main()
