# RPO locomanipulation policy, model_9999 (taller stance + level forearms)

Task `LearningRL-RPO-LocoManipulation-v0`, branch [`student/cody-rpo-locomanip`](https://github.com/mark-helwig/LearningRL/tree/student/cody-rpo-locomanip) at [`deb44df`](https://github.com/mark-helwig/LearningRL/commit/deb44dfef8e2fe6ae4e43f1420599e5abdfd8728)
(run `2026-11-30_19-00-29_student_cody-rpo-locomanip-deb44df`, checkpoint `model_9999.pt`). Same base as
`locomanip_walkv1_7999` (Mark's `b20dbac`, Walk-v1) plus two reward changes:

- `190bb9a`: pelvis height target 0.73 m (weight -10), 9 cm swing height (was 15 cm), light
  hip-pitch/knee/ankle deviation penalty (-0.05)
- `deb44df`: `forearm_level` reward, elbow at wrist height while a hand has a target, ramped 0 -> 1.0

Same interface as `locomanip_walkv1_7999`: input `obs` [1, 86], output `actions` [1, 23]. Weights are in
`policy.onnx.data`; keep it next to `policy.onnx`. `rl-video-step-0.gif` is the training-side playback video (Isaac Lab).

Measured in our MuJoCo sim (2026-12-01, `docs/EXPERIMENT_LOG.md` #20): stands at 0.745-0.75 m (model_7999:
0.68-0.71 m). Its velocity response differs from model_7999, so it has its own entry in
`navigation.policy_command_map`.
