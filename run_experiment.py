"""Evaluate the six saved feedback-rule protocols, with frozen geometry and seeds."""
import argparse
import csv
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from upstream import ensure_upstream

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--quick',action='store_true')
    modes.add_argument('--full',action='store_true')
    args=parser.parse_args()
    ensure_upstream()
    from replay import run_case
    config=json.loads((ROOT/'configs/experiment.json').read_text())
    output=ROOT/'results/reruns'/('quick' if args.quick else 'full')
    output.mkdir(parents=True,exist_ok=True)
    rows=[]; checked=0
    counts={'fixed_30':1000,**config['trials']}
    for method,n in counts.items():
        reference={int(r['seed']):r for r in csv.DictReader((ROOT/'results/reference'/f'{method}.csv').open())}
        seeds=([0] if n==100 else [0,353,837]) if args.quick else range(n)
        for seed in seeds:
            record,_,decisions=run_case(seed,method)
            saved=reference[seed]
            for field in ['termination','control_cycles','raw_path_length_m','final_x','final_y']:
                actual=record[field]
                match=actual==saved[field] if isinstance(actual,str) else abs(actual-float(saved[field]))<1e-9
                if not match: raise AssertionError(f'{method}, trial {seed}, {field}: {actual} != {saved[field]}')
            checked+=1; rows.append(record)
        print(f'{method}: {len(seeds)} saved trials replayed exactly.',flush=True)
    (output/'verification.json').write_text(json.dumps({'exact_saved_replays':checked,'mode':'quick' if args.quick else 'full','results':rows},indent=2))
    print(f'All {checked} checks passed. Results: {output.relative_to(ROOT)}')

if __name__=='__main__':
    main()
    import subprocess
    command=[sys.executable,str(ROOT/'src/angle_sensitivity/run.py')]
    if '--quick' in sys.argv:command.append('--quick')
    subprocess.run(command,check=True)
