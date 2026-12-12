# PG-14 reward specification

## Version `pg14-reward-v1`

### Default `neutral`

Returns `visual_novelty=0.0` and `repeated_frame_penalty=0.0`. This is the default because no valid gameplay objective or reward calibration exists. It cannot train useful game behavior and is a contract smoke only.

### Optional `visual_novelty`

- `visual_novelty`: mean absolute RGB8 pixel difference between previous/current observations, normalized by 255, multiplied by `novelty_scale` and capped by `component_cap`.
- `repeated_frame_penalty`: applies after `repeat_threshold` consecutive identical full-frame SHA-256 hashes, capped by `component_cap`.
- Each component and total are returned separately from observation and recorded in action info.
- Provenance: `intrinsic_visual`, derived solely from pixels. No reference/oracle/mission labels enter the formula.

This is a software baseline, not an accepted game reward. Scrolling, sprite animation, dialogue, fades, or noise can be rewarded as novelty; static screens can receive loop penalty even when waiting is correct. Reward can be exploited, is not calibrated to progress, and must not be used as an RL objective until a real task/reward protocol is reviewed. No privileged reward channel is implemented by PG-14.

### Terminal and time limits

`terminated=true` only when a caller-supplied validated visual template for a declared `VisualTask.success_state` matches the returned frame. `truncated=true` only at `max_episode_steps` (or the baseline runner's explicit external budget). If no template is provided, task success is never inferred. Both flags are never true together.
