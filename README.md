# SantaBot: a humanoid gift-transfer display in MuJoCo

A trained whole-body policy drives the **RoboParty Roboto Origin** (23 DoF humanoid) through a holiday display:

1. Start at home and walk to the left table.
2. Squeeze a gift between the forearms (the Origin has no hands), back away, turn, and carry it to the
   mirror-image spot on the right table.
3. Return for the second gift and repeat.
4. Walk home and deactivate.

Everything runs in full-physics MuJoCo: the policy balances and walks, and the gifts move only through forearm
contact and friction. **No hardware trial has been run.**

![Final policy, unassisted, nominal trial (8x speed)](videos/2026-12-01_1820_eval-nominal-both-placed.gif)

## Results

Final evaluation of `exports/locomanip_v2_9999`, the trained policy driving all 23 joints with no assistance
(`python run_eval.py --policy exports/locomanip_v2_9999`, Python 3.12, MuJoCo 4.0.1):

| | Trials | Pass | Small gift error | Large gift error | Falls |
|---|---|---|---|---|---|
| Nominal (deterministic: one rollout, repeated) | 5 | 5 | 3.4 cm | 2.1 cm | 0 |
| Variation (each gift start moved up to ±2 cm, controller not told) | 5 | 3 | 1.7–8.9 cm | 1.3–3.4 cm | 0 |

**Pass** means both gifts end within 5 cm of their mirrored spot, upright and on the table, and the robot is home
and deactivated. Both failures are the small gift, from two different causes (`docs/EXPERIMENT_LOG.md` #35):
- **Variation 1:** the gift slid about 5 cm forward in the arms at the lift, and the place stop ended 9.6 cm off.
- **Variation 3:** the gift was released 4.5 cm off, then the robot's back-off turned in place repeatedly and
  pushed it to 8.9 cm.

Ten trials are a course requirement, not a statistical robustness claim. GIFs of every trial and of each
development step are in [`videos/`](videos/README.md).

## Quick start

Python 3.12, Windows or Linux.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux/macOS: source .venv/bin/activate
pip install -r requirements.lock        # exact tested versions (requirements.txt has the loose bounds)
pip install --no-deps "LearningRLsim @ git+https://github.com/mark-helwig/LearningRL#subdirectory=LearningRLsim"
python tools/fetch_assets.py            # the Origin model, pinned to rpo_description @ 37aac9c, into vendor/
pytest -q tests

python run_trial.py --policy exports/locomanip_v2_9999 --viewer   # watch the final policy live
python run_trial.py --policy exports/locomanip_v2_9999 --video    # record runs/<time>/trial.mp4
python run_eval.py  --policy exports/locomanip_v2_9999            # 5 nominal + 5 variation trials
```

`LearningRLsim` (the TA's loader for exported policies) is installed with `--no-deps` because it pins
`mujoco<4`; only its pure-Python config, observation, action and ONNX modules are used. If `import mujoco` fails
on Windows with "An Application Control policy has blocked this file", Windows Smart App Control is blocking the
DLL; that is a system security setting, so change it only if you own the machine.

Every run writes to `runs/` (scratch, gitignored): the result JSON, a full state trace (`.npz`) and any video.

### Three modes

Every result, video and log entry says which mode it came from:

| Mode | Command | What moves the robot |
|---|---|---|
| **Policy, unassisted** (the real test) | `--policy exports/<name>` | The trained policy drives all 23 joints and must balance. |
| **Policy, pelvis assisted** (bring-up) | `--policy exports/<name> --assist full` | The policy drives all joints; a soft weld holds the pelvis up. |
| **Assisted** (no policy) | no `--policy` | A soft weld carries the pelvis, the legs are scripted, the arms use IK. |

## How it works

```
 high-level controller (this repo)                       whole-body policy (trained in Isaac Lab)
 ─────────────────────────────────                       ────────────────────────────────────────
 pose estimate ─► MissionController ─► command map ── vx, vy, wz ──► base_velocity ─┐
                  │  GoTo / ArmMove / Hold                                          ├► policy.onnx ─► 23 joint targets
                  └─ wrist planner ─────────────── hand_track (wrist targets) ─────┘   (legs AND arms)      │
                                                                                                             ▼
                                                                                          PD → MuJoCo (or the robot)
```

### The mission controller (`santabot/mission.py`)

A fixed sequence of primitives. For each gift: `approach` (stop 0.40 m from the table), `ready arms`, `step in`,
`reach`, `squeeze`, `settle`, `lift`, `back off` (reverse 0.30 m), `carry` (turn and walk to the mirrored spot),
`step in place`, `lower`, `release`, `retract`, `back off`, arms home. Then `return home`, `settle`, `deactivated`.

- **`GoTo`** is unicycle navigation: turn in place above 0.35 rad of heading error, otherwise walk forward or
  reverse with heading feedback, then turn to the final yaw. Within 0.20 m of a stop it stops steering at the
  point and turns the short way, so it never spins around a passed goal.
- **Travel never side-steps.** Small sideways steps are used only to line up when stepping in to a table and
  while holding position.
- **Station-keeping** walks the body back to its spot (beyond 4 cm) while the arms work, and the wrist path
  pauses while the pelvis is more than 6 cm off, so the targets stay inside the policy's trained range.
- **The wrist planner** turns the gift geometry into min-jerk wrist paths (open, squeeze, lift, lower), sent to
  the policy as `hand_track`. The wrists are commanded 5 cm *inside* the gift faces: the PD error is the squeeze.
- **Inputs are only the pelvis pose and the known table layout.** There is no object sensing.

### The command map (calibration per export)

A trained policy does not track every velocity command 1:1. Both exports ignore forward commands under about
0.12–0.15 m/s, undershoot yaw (73–78 %) and drift while turning in place. `navigation.policy_command_map` in
`config/santabot.yaml` holds one entry per export directory, measured with `tools/velocity_sweep.py`: it lifts
wanted speeds out of the dead zone and adds counter-commands for the drift while turning. An export without an
entry runs uncalibrated, with a warning.

### The policy adapter (`santabot/locomotion.py`)

- Runs the TA's **LearningRLsim** on the export's `config.yaml`: the same observation assembly, action terms and
  ONNX session as `learningrl-sim`, so the policy sees exactly what it saw in training playback.
- Joint order, default pose, PD gains, armature, friction, `sim_dt` (5 ms) and decimation (50 Hz policy) all come
  from the export.
- `base_velocity` is the calibrated `(vx, vy, wz)`; `hand_track` is `[1, 1, left_wrist_xyz, right_wrist_xyz]` in
  the pelvis frame, at a point 0.135 m along each forearm, clamped to the trained ranges. Outside an arm sequence
  it is all zeros ("no hand target") and the policy holds its own arms.

## The trained policies

| Export | Base | Notes |
|---|---|---|
| `exports/locomanip_v2_9999` (final) | Walk-v1 + taller stance + level forearms | Stands at 0.745–0.75 m. Used for every final result. |
| `exports/locomanip_walkv1_7999` | Walk-v1 | First trained policy. Crouches (pelvis 0.68–0.71 m). Includes the training `agent.yaml` / `env.yaml`. |

Each export holds `config.yaml` (observation/action terms, scaling, joint order, gains), `policy.onnx` and
`policy.onnx.data` (the weights; keep it next to the `.onnx`). Input `obs` is [1, 86], output `actions` [1, 23].

**Training code:** task `LearningRL-RPO-LocoManipulation-v0` on branch
[`student/cody-rpo-locomanip`](https://github.com/mark-helwig/LearningRL/tree/student/cody-rpo-locomanip) of the TA's repo
[github.com/mark-helwig/LearningRL](https://github.com/mark-helwig/LearningRL); the final export was trained at
commit [`deb44df`](https://github.com/mark-helwig/LearningRL/commit/deb44dfef8e2fe6ae4e43f1420599e5abdfd8728). It is the TA's
`LearningRL-G1-LocoManipulation-v0` with the Origin swapped in:

- Same rewards, hand-tracking weight ramp (0 → 2 over 5000 PPO iterations), terminations and PPO settings.
- Tracked points are the wrists: 0.135 m along each forearm (`<side>_elbow_yaw_link`), in the G1's 8-value
  command format, so LearningRLsim replays it unchanged.
- Target ranges sized to the Origin's arm: x 0–0.40 m, each side 0–0.35 m, z −0.15–0.35 m.
- 0–0.3 kg added to each forearm at startup, so it learns to balance holding a light gift.
- v2 ([`deb44df`](https://github.com/mark-helwig/LearningRL/commit/deb44dfef8e2fe6ae4e43f1420599e5abdfd8728)): pelvis height target 0.73 m, 9 cm swing height, a light hip-pitch/knee/ankle deviation
  penalty, and a `forearm_level` reward (elbow at wrist height while a hand has a target).

Train and export from `/workspace/isaaclab` in the TA's container:

```bash
./isaaclab.sh -p source/LearningRLlab/scripts/train.py --task LearningRL-RPO-LocoManipulation-v0 --viz kit --enable_cameras physics=newton_mjwarp
./isaaclab.sh -p source/LearningRLlab/scripts/play.py  --task LearningRL-RPO-LocoManipulation-v0-PLAY --viz kit --enable_cameras physics=newton_mjwarp --video
```

### Bringing in a new export

1. Copy the exported run directory (`config.yaml`, `policy.onnx`, `policy.onnx.data`) to `exports/<name>/`.
2. `python run_trial.py --policy exports/<name> --assist full`: check the plumbing with the pelvis held.
3. `python tools/velocity_sweep.py exports/<name>`: measure its velocity response, then add its
   `navigation.policy_command_map` entry.
4. `python run_trial.py --policy exports/<name> --viewer`, then `python run_eval.py --policy exports/<name>`.

`python tools/make_test_export.py exports/_test_locomanip --hands` writes a stand-in export (zero actions) to test
the plumbing without a trained policy.

## Scene, and the interpretations made

All dimensions are in `config/santabot.yaml`, in inches where the brief gave inches.

| Brief | Model |
|---|---|
| Two 60" × 24" tables, touching | End to end; front edges on y = 0, seam at x = 0. |
| Table height at the Origin's waist | 29.5" (0.749 m); the pelvis stands at 0.75 m. |
| 8" and 12" empty gifts | Cubes of 0.20 kg and 0.45 kg (assumed; measure real boxes). |
| Small gift 6" from the closest side | Its seam-side face 6" from the seam. |
| Large gift to the left of the small one | 9" gap between their faces, to fit the tree between the placed gifts. |
| Gift depth on the table | Not given. Front faces 1" from the front edge: 1" passed 4/6 trials, 2" passed 1/6 (log #31). |
| Home 1 ft from the touching edges | Pelvis 12" in front of the seam, facing the tables. |
| Tree between the mirrored spots | On the destination table, between the placed gifts, 17" back. |
| No end effectors | A capsule pad on each forearm; wrists 5 cm inside the gift faces; elbows 2 cm wider than the wrists. |

**Reach check:** the pelvis cannot get closer than about 5 cm to the table edge, which leaves the gifts'
mid-depth about 0.43 m from the shoulder, roughly the full arm. With a 6" setback the 8" gift's centre is out of
reach; `tests/test_santabot.py` checks the reach for the configured layout.

**Simulation settings:** MuJoCo 4.0.1, 5 ms step, elliptic friction cone with `impratio` 10 (the default
pyramidal cone let the large gift creep 10.6 cm through the grip; log #4–6), forearm pads μ 1.2, gifts μ 0.9.

## Known limits and the gap to hardware

- **Grip force is not trained.** The policy is rewarded for wrist *position*; how hard it squeezes depends on how
  far inside the gift faces the targets sit (`manipulation.squeeze_inset_m`). Carry grip in simulation: 13–30 N.
- **State estimation.** The simulation uses the true pelvis pose; hardware needs odometry or external tracking.
- **Simulator transfer.** In MuJoCo the first export crouched (knee 0.76 vs 0.67 rad target) compared with Isaac
  Lab; the v2 retrain with a height reward fixed the stance. Velocity tracking differs per export (see above).
- **Assumed physical values:** gift masses, friction and pad material.
- **Table contact:** the forearms and, briefly, the body touch the table edge while reaching (0.4–0.7 s per
  trial). Slower reaches (`manipulation.reach_time_s` 3.0) remove it but passed fewer trials (log #32–33).
- **Hardware interface.** Joint order, units, gains and limits come from the export's `config.yaml`; verify them
  on the assembled robot, and have simulation gains reviewed before any supervised trial.

The full record of every change, with the command and measured result, is in
[`docs/EXPERIMENT_LOG.md`](docs/EXPERIMENT_LOG.md).

## Repository

```
santabot/              mission controller, policy adapter, wrist planner/IK, scene, trial loop, rendering
config/santabot.yaml   every tunable number and the scene, in the brief's units
exports/               trained policy exports (ONNX + config); one directory each
run_trial.py           one trial (viewer, video, any mode)
run_eval.py            5 nominal + 5 variation trials, metrics table and plots
tools/                 fetch_assets, velocity_sweep, diagnose, save_video, video_to_gif, make_test_export
tests/                 pytest
videos/                GIF log of each development step and of the final evaluation
docs/EXPERIMENT_LOG.md dated record of every change and its measured effect
requirements.lock      exact tested versions (requirements.txt: loose bounds)
DEVELOPMENT.md         commands and working rules for changing the project
```

## Credits

- **Training pipeline and loader:** the TA's [LearningRL](https://github.com/mark-helwig/LearningRL) (G1
  locomanipulation task, Isaac Lab training, LearningRLsim). Policies trained by the TA from our task branch, [`student/cody-rpo-locomanip`](https://github.com/mark-helwig/LearningRL/tree/student/cody-rpo-locomanip).
- **Robot model:** RoboParty [rpo_description](https://github.com/Roboparty/rpo_description) @ 37aac9c
  (CERN-OHL-W-2.0), fetched into `vendor/`, not redistributed here; joint gains from RoboParty's RPO_CFG.
- **Implementation:** written with Claude Code (Claude Opus 5.5); every result was run, measured and reviewed by
  the team.

## License

The code in this repository is released under the [MIT License](LICENSE).

- The policy exports in `exports/` were trained by the TA with the
  [LearningRL](https://github.com/mark-helwig/LearningRL) pipeline; they are included so the results can be
  reproduced. LearningRLsim and the training code are the TA's and are not part of this repository.
- The Roboto Origin model (`rpo_description`) is not redistributed here: `tools/fetch_assets.py` downloads it under
  its own license (CERN-OHL-W-2.0).
