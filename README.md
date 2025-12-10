# Supro 1690T Simulator

A Python-based simulation of the Supro 1690T "Coronado" tube amplifier. This program processes audio files (guitar tracks) through a DSP pipeline modeling the preamp, tone stack, tremolo, power amp, and speaker cabinet.

## Features
- **Tube Modeling**: Soft clipping and asymmetry simulation (12AX7 / 6L6).
- **Tone Stack**: Bass and Treble controls.
- **Tremolo**: Bias-wiggle style amplitude modulation with Speed and Intensity controls.
- **Cabinet Simulation**: Impulse Response (IR) convolution (supports external IR files).
- **GUI**: Simple Tkinter interface for loading files and tweaking knobs.

## Installation

This project uses `uv` for fast dependency management.

1.  **Install dependencies**:
    ```bash
    uv sync
    ```
    This command will automatically create a virtual environment (`.venv`) and install all dependencies defined in `pyproject.toml`.

2.  **Activate the environment** (optional, if you want to run python directly):
    ```bash
    source .venv/bin/activate  # On Windows: .venv\Scripts\activate
    ```
    Alternatively, you can run commands through `uv run`:
    ```bash
    uv run main.py
    ```

## Usage

1.  **Run the program**:
    ```bash
    uv run main.py
    ```

## Usage

1. **Run the program**:
   ```bash
   python main.py
   ```

2. **In the GUI**:
   - Click **"Load Guitar Track"** to select a dry guitar recording (WAV/MP3).
   - Adjust **Gain**, **Bass**, **Treble**, and **Tremolo** settings.
   - Click **"PROCESS AUDIO"**.
   - Use **"Play Original"** / **"Play Processed"** to compare.

## Impulse Response (IR)
The simulator looks for a file named `supro_ir.wav` in the project folder to simulate the 2x10" speakers.
- If found, it uses convolution for realistic speaker tone.
- If NOT found, it falls back to a generic low-pass filter.
- **Tip**: Download a free "Supro 2x10" or "Jensen P10R" IR wav file and rename it to `supro_ir.wav` for best results.

## Requirements
- Python 3.10+
- Dependencies: `numpy`, `scipy`, `librosa`, `sounddevice`, `soundfile`
