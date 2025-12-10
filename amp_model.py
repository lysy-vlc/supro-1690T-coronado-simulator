import numpy as np
import scipy.signal as signal
import librosa
import soundfile as sf
import os

def tube_stage(x, gain, bias=0.0, mix=1.0):
    """
    Simulates a tube gain stage with soft clipping and asymmetry.
    
    Args:
        x: Input signal array.
        gain: Input gain factor (drive).
        bias: DC bias offset to introduce even harmonics (asymmetry).
        mix: Wet/Dry mix (1.0 is full wet).
    """
    # Apply gain and bias
    # We add a slight pre-gain boost to ensure we hit the rails if needed
    driven = (x + bias) * gain
    
    # Soft clipping using tanh (hyperbolic tangent)
    # This mimics the saturation curve of a vacuum tube
    # To reduce "fuzziness" (hard clipping), we can use a softer curve or just ensure we don't hit the flat top too hard too fast.
    # However, tanh is the standard model. The "fuzz" usually comes from too much gain in one stage.
    out = np.tanh(driven)
    
    # Remove the DC offset introduced by the bias
    dc_offset = np.tanh(bias * gain)
    out = out - dc_offset
    
    if mix < 1.0:
        return (out * mix) + (x * (1.0 - mix))
    return out

def power_amp_stage(x, drive):
    """
    Simulates a Push-Pull Power Amp (6L6).
    Push-pull cancels even harmonics, so it's more symmetric.
    It has a 'sag' or compression feel.
    """
    # Harder drive, but symmetric
    # We use a slightly different curve for power tubes: x / (1 + |x|) is softer than tanh
    # But let's stick to tanh for consistency, just driven differently.
    
    # Drive the signal
    driven = x * drive
    
    # Soft clip
    out = np.tanh(driven)
    
    # Add a bit of "sag" or dynamic compression? 
    # For now, let's keep it simple but ensure it's loud.
    return out

def tone_stack(x, sr, bass_gain, treble_gain):
    """
    Simulates a simple tone stack using shelving filters.
    
    Args:
        x: Input signal.
        sr: Sampling rate.
        bass_gain: 0.0 to 1.0 (0.5 is flat-ish).
        treble_gain: 0.0 to 1.0.
    """
    nyquist = sr / 2
    
    # Map 0-1 controls to dB gain (-10dB to +10dB approx)
    # 0.5 -> 0dB
    bass_db = (bass_gain - 0.5) * 20.0
    treble_db = (treble_gain - 0.5) * 20.0
    
    # Bass Low-Shelf Filter (approx 200Hz)
    # We use a biquad implementation for a low shelf
    # Since scipy doesn't have a direct 'lowshelf' in butter, we can use a parametric EQ design
    # or simply split bands. Let's use a simple band-splitting approach for robustness.
    
    # 1. Lows (Butterworth Lowpass)
    sos_low = signal.butter(2, 300 / nyquist, btype='low', output='sos')
    lows = signal.sosfilt(sos_low, x)
    
    # 2. Highs (Butterworth Highpass)
    sos_high = signal.butter(2, 2000 / nyquist, btype='high', output='sos')
    highs = signal.sosfilt(sos_high, x)
    
    # 3. Mids (Subtraction)
    mids = x - lows - highs
    
    # Apply gains
    # Convert dB to linear
    g_bass = 10 ** (bass_db / 20.0)
    g_treble = 10 ** (treble_db / 20.0)
    g_mid = 1.0 # Mids stay constant
    
    y = (lows * g_bass) + (mids * g_mid) + (highs * g_treble)
    return y

def tremolo(x, sr, speed_hz, depth):
    """
    Simulates bias-wiggle tremolo (Amplitude Modulation).
    """
    t = np.arange(len(x)) / sr
    # LFO oscillates between (1-depth) and 1
    # depth 0 -> lfo = 1
    # depth 1 -> lfo goes 0..1
    lfo = 1.0 - (depth * 0.5 * (1.0 + np.sin(2 * np.pi * speed_hz * t)))
    return x * lfo

def cabinet_sim(x, sr, ir_path=None):
    """
    Simulates a speaker cabinet using Impulse Response (IR) convolution.
    If IR file is missing, falls back to a low-pass filter.
    """
    if ir_path and os.path.exists(ir_path):
        try:
            # Load IR
            ir, ir_sr = librosa.load(ir_path, sr=sr)
            # Normalize IR energy
            ir = ir / np.max(np.abs(ir))
            # Convolve (using FFT for speed)
            y = signal.fftconvolve(x, ir, mode='same')
            return y
        except Exception as e:
            print(f"Error loading IR: {e}. Using fallback.")
            
    # Fallback: 4th order Lowpass at 5kHz (typical guitar speaker rolloff)
    nyquist = sr / 2
    b, a = signal.butter(4, 5000 / nyquist, btype='low')
    return signal.lfilter(b, a, x)

def dc_block(x, sr, hz=20.0):
    """
    Simulates coupling capacitors between stages (High-pass filter).
    Prevents DC bias accumulation which can cause 'gating' or silence
    when the signal is heavily distorted/asymmetric.
    """
    nyquist = sr / 2
    # 1st order butterworth highpass
    b, a = signal.butter(1, hz / nyquist, btype='high')
    return signal.lfilter(b, a, x)

def process_audio(input_path, output_path, params):
    """
    Main processing pipeline.
    """
    print(f"Loading {input_path}...")
    # Load audio
    # We force 44.1kHz for consistency
    target_sr = 44100
    x, sr = librosa.load(input_path, sr=target_sr)
    
    # --- Gain Staging ---
    # The Supro 1690T has two channels that can be jumped.
    # We simulate a cascaded gain structure to get more "meat" before the power amp.
    
    user_gain = params.get('gain', 5.0)
    
    # Stage 1: Input Preamp (12AX7)
    # Moderate gain, slightly asymmetric (warmth)
    # We boost the input signal first to ensure we have enough level to drive the tube
    x = x * 2.0 
    x = tube_stage(x, gain=5.0, bias=0.1)
    x = dc_block(x, sr) # Block DC after Stage 1
    
    # Stage 2: Second Gain Stage (driven by Volume knob)
    # This is where the "crunch" starts building up.
    # Map user gain (1-10) to a drive factor (1.0 to 10.0)
    drive_stage_2 = 1.0 + (user_gain * 1.5)
    x = tube_stage(x, gain=drive_stage_2, bias=0.2)
    x = dc_block(x, sr) # Block DC after Stage 2
    
    # --- Tone Stack ---
    # Tone stack usually causes signal loss (insertion loss), so we might need makeup gain after
    bass = params.get('bass', 0.5)
    treble = params.get('treble', 0.5)
    x = tone_stack(x, sr, bass, treble)
    
    # Makeup gain after tone stack
    x = x * 2.0
    
    # --- Tremolo ---
    # Block DC before tremolo to avoid LFO thumping
    x = dc_block(x, sr)
    
    speed = params.get('speed', 5.0)
    depth = params.get('depth', 0.0)
    if depth > 0.01:
        x = tremolo(x, sr, speed, depth)
        
    # --- Power Amp Stage (6L6 Push-Pull) ---
    # The user wants "overdriven power amp" sound.
    # We need to drive this stage HARD if the gain is high.
    # We simulate the Phase Inverter + Power Tubes here.
    # Push-pull is more symmetric.
    
    # Drive factor depends on user gain too (master volume concept)
    # But let's say the amp is cranked.
    power_drive = 2.0 + (user_gain * 0.5)
    x = power_amp_stage(x, drive=power_drive)
    x = dc_block(x, sr) # Block DC after Power Amp (Output Transformer)
    
    # --- Cabinet Simulation ---
    ir_path = params.get('ir_path', 'supro_ir.wav')
    x = cabinet_sim(x, sr, ir_path)
    
    # --- Output Normalization ---
    # Ensure we don't clip the digital file hard
    max_val = np.max(np.abs(x))
    if max_val > 0:
        # Normalize to -1dB
        x = x / max_val * 0.89
        
    print(f"Saving to {output_path}...")
    sf.write(output_path, x, sr)
    return output_path
    
    # --- 3. Tremolo ---
    speed = params.get('speed', 5.0)
    depth = params.get('depth', 0.0)
    if depth > 0.01:
        x = tremolo(x, sr, speed, depth)
        
    # --- 4. Power Amp Stage (6L6 Push-Pull) ---
    # The 1690T is a loud amp. We simulate the power section driving hard.
    # Less asymmetry for push-pull (cancellation of even harmonics), but still some saturation.
    x = tube_stage(x, gain=2.0, bias=0.0)
    
    # --- 5. Cabinet Simulation ---
    ir_path = params.get('ir_path', 'supro_ir.wav')
    x = cabinet_sim(x, sr, ir_path)
    
    # --- 6. Output Normalization ---
    # Ensure we don't clip the digital file hard
    max_val = np.max(np.abs(x))
    if max_val > 0:
        # Normalize to -1dB
        x = x / max_val * 0.89
        
    print(f"Saving to {output_path}...")
    sf.write(output_path, x, sr)
    return output_path
