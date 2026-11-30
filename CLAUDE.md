# TKWii — Claude Instructions

## Project
Mario Kart Wii imitation learning bot (PyTorch + Dolphin emulator).
Based on Kevin Hughes' [TensorKart](https://github.com/kevinhughes27/TensorKart).
macOS-only (uses AppKit, Quartz, AppleScript for window management).

## Environment
- Package manager: `uv` (not pip, not poetry)
- Python version: see `.python-version`
- Run scripts from the repo root: `uv run python tkwii/<script>.py`
- Install deps: `uv add <package>`

## Project Structure
```
tkwii/                  # Repo root
├── tkwii/              # All source code (flat imports, not a package)
│   ├── controller.py   # DolphinController — sends inputs via FIFO pipe
│   ├── play.py         # Passthrough: physical controller → Dolphin pipe
│   ├── record.py       # Recorder — Select starts and stops recording an episode
│   ├── episode.py      # Episode — the only code that reads or writes the episode format
│   ├── window.py       # DolphinWindow — focus, visibility checks, and screenshots
│   ├── view_episode.py # Viewer — plays back an episode, or validates it with --check
│   ├── util.py         # Stateless helpers (focus window, read controller, notify)
│   └── record_gui.py   # GUI recorder — do not modify unless asked
└── data/
    ├── episodes/       # One folder per episode: frames/*.jpg and out.jsonl
    └── images/         # Old unlabeled screenshots
```

## Key Conventions
- Dolphin pipe path: `~/Library/Application Support/Dolphin/Pipes/pipe`. It must be a FIFO
  (`mkfifo`), not a regular file, and is only needed to send inputs, not to record.
- Dolphin window target size: 935×540 (no black bars)
- Screenshot region: full window minus 28px top (title bar)
- Stick/trigger values sent to pipe are in [0, 1]; neutral stick = 0.5
- Raw pygame joystick axes are in [-1, 1]. Episodes store them raw, so normalize them before sending
  them to the pipe
- Controls are named by GameCube button. Dolphin has Xbox A/B and X/Y swapped, so Xbox B (button 1)
  is GameCube A
- Xbox RT is the GameCube R analog trigger (drift), and Select is button 4
- Recording needs Screen Recording and Accessibility permissions for the terminal

## Pipeline (TensorKart-based)
1. **Record** (`record.py`): capture episodes at 15 fps while playing, with every input change
2. **Prepare**: resize/normalize images, save as numpy arrays for training
3. **Train**: CNN maps screenshot → controller outputs
4. **Play**: model inference → `DolphinController` inputs in real time

## Current Progress
- [x] `controller.py` — Dolphin pipe interface complete
- [ ] `play.py` — physical controller passthrough (does not apply the A/B and X/Y swap)
- [x] `record.py`, `episode.py`, `window.py` — recording
- [x] `view_episode.py` — playback and validation
- [ ] `prepare.py` — data preprocessing (not started)
- [ ] `model.py` — CNN model definition (not started)
- [ ] `train.py` — training loop (not started)
- [ ] `agent.py` — inference + playback loop (not started)

## Notes
- Ignore `record_gui.py` unless the user explicitly asks about it
