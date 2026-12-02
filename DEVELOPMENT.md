# Development

Commands and working rules for changing SantaBot. See README.md for setup and how the system works.

## Commands

```bash
pytest -q tests                                                     # run before every commit
python run_trial.py --policy exports/<name>                          # trained policy, unassisted (final: locomanip_v2_9999)
python run_trial.py --policy exports/<name> --assist full            # policy limbs, pelvis held (bring-up)
python run_trial.py                                                  # assisted mode (no policy)
python run_trial.py --policy exports/<name> --viewer                 # interactive MuJoCo viewer, real time
python run_trial.py --policy exports/<name> --config my_copy.yaml    # try a config variant
python run_eval.py --policy exports/<name> [--video]                 # 5 nominal + 5 variation trials
python run_eval.py --policy exports/<name> --nominal 1 --variation 5 --config my_copy.yaml   # quick comparison
python tools/velocity_sweep.py exports/<name>                        # how the policy tracks velocity commands
python tools/diagnose.py                                             # reproduce the Stage 2 controlled iterations
python tools/video_to_gif.py runs/<dir>/trial.mp4 out.gif            # sped-up GIF of a recorded run
python tools/make_test_export.py exports/_test_locomanip --hands     # stand-in export for plumbing tests
```

`run_trial.py` options: `--video`, `--gif`, `--follow` (camera follows the robot), `--view` (overview,
three_quarter, top, grasp_left, grasp_right), `--perturb '{"small_gift": [0.02, -0.01]}'` (metres),
`--max-time`, `--out`.

## Working rules

### 1. Log every tested change

Each change that is tested gets a numbered row in `docs/EXPERIMENT_LOG.md`, under a `## YYYY-MM-DD` heading:
Goal | Change | Command | Observation | Decision. Record failures and the exact numbers, including changes that
made things worse, and update "Open items" at the bottom.

### 2. Save a video after a change that moves the results

```bash
python run_trial.py --policy exports/<name> --follow --save-video "short factual description"
python tools/save_video.py runs/<dir>/trial.mp4 "short factual description"    # for a run already recorded
```

This saves `videos/YYYY-MM-DD_HHMM_<description>.gif` (8x speed; committed) plus the full-resolution `.mp4`
beside it (local only; `videos/*.mp4` is gitignored) and adds a row to `videos/README.md` with the mode and
results. Commit the GIF, the log and the code together.

### 3. Always state the mode

Assisted, policy with pelvis assisted, or policy unassisted (see README). Videos carry it in their banner; logs
and write-ups must say it too. Never present an assisted result as a trained-policy result.

### 4. Calibrate every new export

Run `tools/velocity_sweep.py` on it, add its entry under `navigation.policy_command_map` (keyed by the export
directory name), and log it.

## Environment

- Python 3.12; `pip install -r requirements.lock`; LearningRLsim with `--no-deps` (it pins `mujoco<4`).
- `python tools/fetch_assets.py` fetches the robot model into `vendor/` (gitignored).
- Never commit `runs/`, `.venv/`, `vendor/` or `videos/*.mp4`.
