# TKWii — Claude Instructions

## Project
Mario Kart Wii imitation learning bot (PyTorch + Dolphin emulator).
Based on Kevin Hughes' [TensorKart](https://github.com/kevinhughes27/TensorKart).
macOS-only (uses AppKit, Quartz, AppleScript for window management).

## Environment
- Package manager: `uv` (not pip, not poetry)
- Python version: see `.python-version`
- Run scripts: `uv run python <script>.py`
- Install deps: `uv add <package>`

## Project Structure
```
tkwii/
├── controller.py     # DolphinController — sends inputs via FIFO pipe
├── play.py           # Passthrough: physical controller → Dolphin pipe
├── record.py         # Data collection: screenshots + controller state
├── util.py           # Shared utilities (focus window, get bounds, read controller)
├── record_gui.py     # GUI recorder — do not modify unless asked
├── data/
│   ├── images/       # Recorded screenshots (PNG)
│   └── out.json      # Map of screenshot path → controller state
└── misc/
    └── decode.py     # Decodes binary Dolphin TAS files to text
```

## Key Conventions
- Dolphin pipe path: `~/Library/Application Support/Dolphin/Pipes/pipe`
- Dolphin window target size: 935×540 (no black bars)
- Screenshot region: full window minus 28px top (title bar)
- Stick/trigger values sent to pipe are in [0, 1]; neutral stick = 0.5
- Raw pygame joystick axes are in [-1, 1] and must be normalized

## Pipeline (TensorKart-based)
1. **Record** (`record.py`): capture (screenshot, controller state) pairs while playing
2. **Prepare**: resize/normalize images, save as numpy arrays for training
3. **Train**: CNN maps screenshot → controller outputs
4. **Play**: model inference → `DolphinController` inputs in real time

## Current Progress
- [x] `controller.py` — Dolphin pipe interface complete
- [x] `play.py` — physical controller passthrough complete
- [x] `record.py` — basic recording exists (100 frames hardcoded, needs improvement)
- [ ] `prepare.py` — data preprocessing (not started)
- [ ] `model.py` — CNN model definition (not started)
- [ ] `train.py` — training loop (not started)
- [ ] `agent.py` — inference + playback loop (not started)

## Notes
- `data/out.json` is currently empty; no training data has been collected yet
- `util.py` contains refactored versions of helpers that are still duplicated in `record.py`
- Ignore `record_gui.py` unless the user explicitly asks about it
