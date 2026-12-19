"""Replay fixed-angle sensitivity on its own frozen 4,000-trial protocol."""
import argparse,json,shutil,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from engine import layouts,run_episode,Constant,atomic_json
from upstream import ensure_upstream
def job(args):
 spec,trial,angle=args
 return run_episode(spec,trial,Constant(angle))
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--quick',action='store_true');parser.add_argument('--workers',type=int,default=4);args=parser.parse_args();ensure_upstream()
 if args.quick:
  for p in (ROOT/'data/angle_demo').iterdir():shutil.copytree(p,ROOT/'results/environments'/p.name,dirs_exist_ok=True)
 specs=[s for s in layouts('final') if not args.quick or s['index']==0]
 if any(not (ROOT/'results/environments'/s['layout_id']/'metadata.json').exists() for s in specs):raise SystemExit('Install frozen inputs using download_assets.py')
 checks=[]
 with ProcessPoolExecutor(max_workers=args.workers) as pool:
  for angle in range(10,51,5):
   saved={(r['layout_id'],r['trial']):r for r in json.loads((ROOT/'results/reference/fixed_angle_sensitivity'/('fixed%d.json'%angle)).read_text())}
   rows=list(pool.map(job,[(s,t,angle) for s in specs for t in ([0] if args.quick else range(4))]))
   for row in rows:
    ref=saved[(row['layout_id'],row['trial'])]
    for field in ['success','destination_success','termination','control_cycles','raw_path_px','final_x','final_y']:assert row[field]==ref[field],(angle,field,row,ref)
   atomic_json(ROOT/'results/reruns/fixed_angle_sensitivity'/('fixed%d.json'%angle),rows);checks.append(dict(angle=angle,exact_replays=len(rows)))
 atomic_json(ROOT/'results/reruns/fixed_angle_sensitivity/verification.json',checks);print('All fixed-angle replays matched.',flush=True)
if __name__=='__main__':main()
