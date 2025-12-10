# Supro 1690T Simulator

A Python-based simulation of the Supro 1690T "Coronado" tube amplifier. This program processes audio through a DSP pipeline modeling the preamp, tone stack, tremolo, power amp, and speaker cabinet.

## Features
- **Two Modes**: 
  - **File Mode**: Process and test guitar recordings (WAV/MP3)
  - **Live Mode**: Play guitar in real-time through the amp simulator! 🎸
- **Tube Modeling**: Soft clipping and asymmetry simulation (12AX7 / 6L6)
- **Tone Stack**: Bass and Treble controls
- **Tremolo**: Bias-wiggle style amplitude modulation with Speed and Intensity controls
- **Cabinet Simulation**: Impulse Response (IR) convolution (supports external IR files)
- **GUI**: Simple Tkinter interface for tweaking knobs in real-time
- **Low Latency**: Optimized for live playing with adjustable buffer sizes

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

### Quick Start
```bash
uv run main.py
```

### File Mode (Test on recordings)
1. Select **"File Mode"** in the GUI
2. Click **"Load Guitar Track"** to select a dry guitar recording (WAV/MP3)
3. Adjust **Gain**, **Bass**, **Treble**, and **Tremolo** settings
4. Click **"PROCESS AUDIO"**
5. Use **"Play Original"** / **"Play Processed"** to compare
6. Processed file saved as `output.wav`

### Live Mode (Play guitar in real-time) 🎸
1. **Connect your guitar** to an audio interface
2. Select **"Live Mode"** in the GUI
3. Choose your **Input Device** (guitar interface) and **Output Device**
4. Adjust amp settings (Gain, Bass, Treble, Tremolo)
5. Click **"▶ START LIVE"**
6. Play guitar! 🎵
7. Tweak knobs in real-time while playing
8. Click **"⏹ STOP LIVE"** when done

📖 **For detailed live mode setup and troubleshooting, see [LIVE_MODE_GUIDE.md](LIVE_MODE_GUIDE.md)**

## Impulse Response (IR)
The simulator looks for a file named `supro_ir.wav` in the project folder to simulate the 2x10" speakers.
- If found, it uses convolution for realistic speaker tone.
- If NOT found, it falls back to a generic low-pass filter.
- **Tip**: Download a free "Supro 2x10" or "Jensen P10R" IR wav file and rename it to `supro_ir.wav` for best results.

## Requirements
- Python 3.10+
- Dependencies: `numpy`, `scipy`, `librosa`, `sounddevice`, `soundfile`
