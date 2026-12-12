# PG-14 environment card

- **Environment:** `PokegenesisEnv`, pipeline `pg14-gymnasium-v1`.
- **API:** Gymnasium `reset(seed, options) -> observation, info`; `step(action) -> observation, reward, terminated, truncated, info`; RGB8 Box `(160, 240, 3)`, uint8; discrete action IDs mapped to one GBA button/no-op; fixed `action_frames`.
- **Dependency:** local `requirements-pg14.lock`; Gymnasium 1.4.0 and transitive pins installed only under ignored `.venv/`.
- **Recreate the local environment:** `python -m venv .venv`, then `.venv\Scripts\python -m pip install -r requirements-pg14.lock` on Windows.
- **Access mode:** `VISION_ONLY`. Agent receives RGB pixels and action/task timing metadata. `info` omits episode/run/action IDs, seeds, ROM title/hash/path, game code, emulator debug, reference atlas, oracle and memory data. IDs are created by the private rollout recorder outside the agent payload.
- **Lifecycle:** first reset opens adapter if needed and resets it; each call advances fixed frames. Task success only occurs when a caller supplies a human-reviewed, threshold-validated visual template and the resulting frame matches it. With no task, `terminated` stays false; an episode ends via budget `truncated`.
- **Seed semantics:** Gymnasium's `np_random` seeds opaque episode identifiers; `RandomPolicy` separately resets its NumPy generator per seed. This does not seed the game's internal RNG or make a real emulator deterministic.
- **Testing backend:** `SyntheticEmulatorAdapter` only. The visual task test uses a generated template and does not represent a FireRed state.
- **Real tasks:** movement, room exit, exploration, interactions, menus, and battles are NOT_REGISTERED/BLOCKED until private checkpoints, terminal visual rules, and evaluation labels are reviewed.
- **Render/audio:** no render or audio interface exposed by this environment.
- **Thread/process risk:** the Gym wrapper enforces API-level allowlists, not OS sandboxing. It assumes the supplied adapter does not disclose privileged state through frame pixels or exceptions.
