"""Replay frozen initial states; no new geometry or seeds are introduced."""
import gzip
import json
import os
import pickle
import random
import time
from pathlib import Path

for key, value in {'SDL_VIDEODRIVER':'dummy','SDL_AUDIODRIVER':'dummy','PYGAME_HIDE_SUPPORT_PROMPT':'1','MPLBACKEND':'Agg'}.items():
    os.environ.setdefault(key, value)
import numpy as np
from abstract_forest_simulation import RobotSimulation
from forest_pledge import ForestPledgeAgent
from feedback_rules import FeedbackRule
from heading_gated import HeadingGatedRule

ROOT = Path(__file__).resolve().parents[1]


def case_directory(seed):
    for folder in ['data/demo','data/full']:
        candidate = ROOT / folder / f'seed_{seed}'
        if candidate.exists(): return candidate
    raise FileNotFoundError(f'Frozen scenario {seed} is missing. Run python download_assets.py first.')


def restore(seed):
    directory = case_directory(seed)
    geometry = json.loads((directory/'geometry.json').read_text())
    metrics = json.loads((directory/'source_baseline_metrics.json').read_text())
    with gzip.open(directory/'source_checkpoints.pkl.gz','rb') as stream:
        state = pickle.load(stream)[0]
    assert state['iteration'] == 0
    random.seed(int(metrics['noise_seed'])); np.random.seed(int(metrics['noise_seed']))
    sim = RobotSimulation(image_path=str(directory/'map.png'),render=False)
    assert json.loads(json.dumps(sim.random_obstacles)) == geometry['trees']
    for key,value in state['sim'].items(): setattr(sim,key,value)
    sim.trajectory=[]
    random.setstate(state['python_rng']); np.random.set_state(state['numpy_rng'])
    return sim,state,metrics


def run_case(seed, method):
    sim,state,expected = restore(seed)
    if method == 'fixed_30': agent = ForestPledgeAgent(sim)
    elif method == 'heading_gated_25': agent = HeadingGatedRule(sim)
    else: agent = FeedbackRule(sim,method)
    for key,value in state['agent'].items(): setattr(agent,key,value)
    trajectory=[(sim.robot_x,sim.robot_y)]
    start=time.perf_counter(); termination='iteration_limit'
    for cycle in range(8100):
        agent.ForestPledge()
        trajectory.append((sim.robot_x,sim.robot_y))
        if sim.robot_y < 0: termination='destination_line'; break
        if sim.robot_x < 0 or sim.robot_x > sim.WIDTH or sim.robot_y > sim.HEIGHT:
            termination='boundary_exit'; break
        if sim.get_path_length() > 20000: termination='path_cap'; break
    escape=termination in ['destination_line','boundary_exit']
    adjustment=max(0,int(sim.robot_y)) if termination=='boundary_exit' else 0
    row=dict(seed=seed,method=method,completed=escape,termination=termination,
        path_length_m=(int(sim.path_length)+adjustment)*.05 if escape else None,
        raw_path_length_m=sim.path_length*.05,control_cycles=cycle+1,
        final_x=sim.robot_x,final_y=sim.robot_y,computer_runtime_s=time.perf_counter()-start)
    if method=='fixed_30':
        assert row['termination']==expected['termination']
        assert row['control_cycles']==int(expected['iterations'])
        assert abs(sim.path_length-float(expected['raw_travel_px']))<1e-9
    return row,trajectory,getattr(agent,'angle_decisions',[])
