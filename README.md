# Blind-Wayfarer: feedback rules

## 1. Research question

Can feedback from previous recovery attempts improve turning decisions?

## 2. Motivation

Test simple angle-selection rules before introducing a learned controller. Preserve the baseline recovery mechanics and report failures alongside efficiency.

## 3. Experimental setup

The four 1,000-trial rules reuse all main reproduction trials; the counterclockwise and cyclic rules use only trials 0–99. Trial `s` maps to layout `s % 500` and noise trial `s // 500`. Every pair restores the same saved geometry, initial state and Python/NumPy random states.

**Escape:** crossing the destination line or another boundary. **Destination success (arrival):** crossing the goal line, y < 0. **Wrong-boundary exit:** leaving through a side or the bottom; an escape, but not an arrival. **Timeout:** reaching 8,100 controller iterations; the separate 20,000-pixel path cap is also a failure. **Control cycle:** one controller iteration, not measured physical time. Larger recovery angles cost no extra cycles in this simulator. **Paired comparison:** same forest and trial seed; efficiency includes only pairs satisfying the success criterion stated below. A new failure is a trial the baseline completed but the candidate did not.

Table 3 compares paired escapes and uses the boundary-adjusted path convention from the reproduction. The separate nine-angle sensitivity test uses 4,000 full-journey learning-study scenarios and actual travel on paired arrivals; it is not pooled with Table 3.

## 4. Methods and controller logic

At a new blockage, choose an angle and retain it throughout that recovery. Count clear forward-command cycles after recovery. Let `retry` count consecutive blockages after fewer than 12 such cycles; reset it after at least 12. The first blockage uses 30° clockwise.

```text
Clockwise 10°–50°:        retry 0 -> 30°; retry 1 -> 10°; later -> 50° CW
Counterclockwise 10°–50°: retry 0 -> 30° CW; retry 1 -> 10° CCW; later -> 50° CCW
Repeated 10°:            retry 0 -> 30°; every short-progress retry -> 10° CW
Repeated 25°:            retry 0 -> 30°; every short-progress retry -> 25° CW
Cyclic 30°–10°–10°:       after first 30°, cycle 10°, 10°, 30° across short retries
Heading-gated 25°:       first -> 30° CW
                         short progress AND heading error <=30° AND unused -> 25° CW
                         subsequent short blockage -> 30°; disable 25°
                         reset only after >=12 clear forward cycles AND error <=5°
```

Heading-gated 25° permits one 25° attempt per sequence. All other direction, reversal, waypoint and turn-counter operations remain as recorded. No selector reads a map, position or future outcome.

## 5. Installation

Tested on Linux with Python 3.12.3. Dependencies are pinned in `requirements.txt`.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
unset PYTHONPATH PYTHONHOME  # prevent unrelated ROS/system packages entering this environment
python -m pip install -r requirements.txt
```

The quick demonstration uses included frozen inputs. On its first run it downloads four unchanged simulator files from the pinned upstream commit and checks their SHA-256 hashes. Numerical table regeneration needs no upstream download. Full simulations use the release asset:

```bash
python download_assets.py
# Alternatively, download frozen-inputs.zip from Releases, then:
python download_assets.py --archive /path/to/frozen-inputs.zip
```

Automatic private-release downloading uses an authenticated GitHub CLI (`gh`); manual download needs only your browser. Both routes check the archive and every extracted file against `configs/assets.json`. No original workspace or sibling repository is required.

## 6. Quick start

```bash
python run_experiment.py --quick
```

This verifies 17 saved outcomes across the baseline and all six rules, including trials 353 and 837, plus 45 fixed-angle outcomes on five frozen forest families.

## 7. Reproducing the reported results

```bash
python reproduce_results.py
python run_experiment.py --full
```

| Report item | Input | Output in `results/reproduced/` |
|---|---|---|
| Table 2 | `src/feedback_rules.py`, `src/heading_gated.py` | README pseudocode |
| Table 3 | `results/reference/*.csv`, `*_uncertainty.json` | `table_3.csv`, `table_3.md` |
| Fixed-angle comparison | `results/reference/fixed_angle_sensitivity/` | `fixed_angle_sensitivity.csv` |

Confidence intervals retain each layout’s trials together, using 20,000 bootstrap resamples and the archived seeds. `--full` reruns the six handwritten-rule protocols and their baseline. The nine-angle study uses an included copy of the exact learning-study simulator interface and its own frozen inputs; all nine angles also run under `--full`. No sibling checkout is required.

## 8. Main quantitative results

| Rule | Escapes | Arrivals | New failures | Path change (m), 95% CI | Cycle change |
|---|---:|---:|---:|---:|---:|
| Clockwise 10°–50° | 997/1000 | 970 | 1 | +4.02 [2.78, 5.31] | +58.1 |
| Repeated 10° | 997/1000 | 979 | 0 | +1.69 [0.58, 2.85] | +32.2 |
| Repeated 25° | 996/1000 | 970 | 1 | +0.10 [-0.76, 0.98] | +3.9 |
| Heading-gated 25° | 997/1000 | 967 | 1 | -0.04 [-0.38, 0.34] | -0.4 |
| Counterclockwise 10°–50° | 69/100 | 68 | 31 | +30.26 [16.40, 44.98] | +1247.0 |
| Cyclic 30°–10°–10° | 100/100 | 99 | 0 | +1.35 [-2.24, 5.59] | +29.5 |

Fixed 30°: 997 escapes and 967 arrivals over 1,000 trials; 100 escapes and 98 arrivals in the first 100. No handwritten rule reduced both mean path and cycles while preserving every baseline escape.

## 9. Representative figures

![Feedback rules and fixed-angle sensitivity](figures/feedback_comparison.png)

## 10. Limitations and known discrepancies

The authors’ original seeds and trial-level results were unavailable. “Original” layouts here mean the saved local reproduction layouts, not verified published scenarios. The 8×8-pixel rover represents 0.4×0.4 m at 0.05 m/pixel. The simulator’s point-based collision checks do not certify whole-body clearance. No result establishes a universal reliability guarantee or a reduction in measured robot travel time.

Equal starting random states do not keep noise draws identical after different trajectories. Heading-gated 25° originally bootstrapped the paired-escape subset; the other five rules retained all original layouts in the sampling frame. This difference is preserved and documented, not silently standardised. The historical 20° predecessor is not the report’s Repeated 25° rule.

## 11. Repository structure

`src/` contains controllers and analysis; `configs/` contains protocols, seeds and provenance; `results/reference/` contains frozen evidence and models; `results/reproduced/` contains regenerated summaries; `figures/` contains plots; `data/` contains small frozen demonstrations. Fresh simulations write to ignored `results/reruns/`. Virtual environments, runtime caches and full input assets are excluded from Git.

## 12. References and acknowledgements

Xu, Y., Zauner, K.-P. and Tarapore, D. (2025). *Blind-Wayfarer: A Minimalist, Probing-Driven Framework for Resilient Navigation in Perception-Degraded Environments.* [Paper](https://arxiv.org/abs/2503.07492); [upstream simulator](https://github.com/Xu-Yanran/blind_wayfarer), commit `ecd1764bcbc4888c280a1c62b4cf1b4c4bb1ab62`.

Research and report: Khushi Mhamane, *Adaptive Recovery Turning in Blind-Wayfarer*, December 2026. Upstream attribution and the unresolved licensing status are recorded in `NOTICE.md` and `LICENSE`. `configs/source_manifest.json` maps archived source files to this package; `configs/identifier_mapping.json` preserves historical experiment names.

## 13. Related experiment repositories

- [Blind-wayfarer-reproduction](https://github.com/Ishwaltz/Blind-wayfarer-reproduction)
- [Blind-wayfarer-feedback-rules](https://github.com/Ishwaltz/Blind-wayfarer-feedback-rules)
- [Blind-wayfarer-adaptation-analysis](https://github.com/Ishwaltz/Blind-wayfarer-adaptation-analysis)
- [Blind-wayfarer-evolved-turning](https://github.com/Ishwaltz/Blind-wayfarer-evolved-turning)
