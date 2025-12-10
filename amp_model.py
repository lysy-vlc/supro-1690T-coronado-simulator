import numpy as np
import scipy.signal as signal
import librosa
import soundfile as sf
import os

# Global state for real-time processing
class RealtimeState:
    def __init__(self):
        self.sr = 44100
        self.ir = None
        self.ir_loaded = False
        # Filter states for continuity between buffers
        self.dc_block_state = None
        
    def load_ir(self, ir_path):
        if ir_path and os.path.exists(ir_path) and not self.ir_loaded:
            try:
                self.ir, _ = librosa.load(ir_path, sr=self.sr)
                self.ir = self.ir / np.max(np.abs(self.ir))
                # Trim IR to reasonable length for low latency
                max_ir_len = 2048  # ~46ms at 44.1kHz
                if len(self.ir) > max_ir_len:
                    self.ir = self.ir[:max_ir_len]
                self.ir_loaded = True
                print(f"IR loaded: {len(self.ir)} samples")
            except Exception as e:
                print(f"Error loading IR for realtime: {e}")
                self.ir = None
                
_realtime_state = RealtimeState()

def tube_stage(x, gain, bias=0.0, mix=1.0):
    """
    Simulates a tube gain stage with soft clipping and asymmetry.
    Uses a softer sigmoid function than tanh for less fuzz.
    """
    # Apply gain and bias
    driven = (x + bias) * gain
    
    # Soft clipping using algebraic sigmoid: x / (1 + |x|)
    # This is softer than tanh and preserves more dynamics (less "brickwall")
    out = driven / (1.0 + np.abs(driven))
    
    # Remove the DC offset introduced by the bias
    dc_offset = (bias * gain) / (1.0 + np.abs(bias * gain))
    out = out - dc_offset
    
    if mix < 1.0:
        return (out * mix) + (x * (1.0 - mix))
    return out

def tube_compression(x, threshold=0.3, ratio=3.0, makeup_gain=1.2):
    """
    Simulates natural tube compression (sag) characteristic.
    Uses a fast vectorized approach instead of sample-by-sample processing.
    """
    # Simple static compression curve (no attack/release envelope)
    # This is much faster and still gives the tube "feel"
    
    envelope = np.abs(x)
    gain_reduction = np.ones_like(x)
    
    # Compress signals above threshold
    mask_compress = envelope > threshold
    over = envelope[mask_compress] - threshold
    compressed = threshold + over / ratio
    gain_reduction[mask_compress] = compressed / (envelope[mask_compress] + 1e-10)
    
    # Boost weak signals slightly (upward expansion for sustain)
    mask_boost = envelope < threshold * 0.5
    boost_factor = 1.0 + (1.0 - envelope[mask_boost] / (threshold * 0.5 + 1e-10)) * 0.2
    gain_reduction[mask_boost] = np.clip(boost_factor, 1.0, 1.5)
    
    return x * gain_reduction * makeup_gain

def power_amp_stage(x, drive):
    """
    Simulates a Push-Pull Power Amp (6L6).
    Uses a mix of tanh (for compression) and soft clipping.
    """
    # Drive the signal
    driven = x * drive
    
    # Soft clip but allow some peaks (less compression than preamp)
    # x / (1 + x^2)^0.5 is very smooth
    out = driven / np.sqrt(1.0 + driven**2)
    
    return out

def tone_stack(x, sr, bass_gain, treble_gain):
    """
    Simulates a simple tone stack using shelving filters.
    Enhanced for pick attack clarity and 'crunch' detail.
    """
    nyquist = sr / 2
    
    # Map 0-1 controls to dB gain (-10dB to +10dB approx)
    bass_db = (bass_gain - 0.5) * 20.0
    treble_db = (treble_gain - 0.5) * 20.0
    
    # Bass Low-Shelf Filter (approx 200Hz)
    sos_low = signal.butter(2, 300 / nyquist, btype='low', output='sos')
    lows = signal.sosfilt(sos_low, x)
    
    # Highs (Butterworth Highpass) - lowered cutoff to include more upper mids
    sos_high = signal.butter(2, 1500 / nyquist, btype='high', output='sos')
    highs = signal.sosfilt(sos_high, x)
    
    # Mids (Subtraction)
    mids = x - lows - highs
    
    # Apply gains
    g_bass = 10 ** (bass_db / 20.0)
    g_treble = 10 ** (treble_db / 20.0)
    
    # Mids presence for clarity and definition (vintage presence)
    g_mid = 1.6 
    
    y = (lows * g_bass) + (mids * g_mid) + (highs * g_treble)
    
    # Add presence boost (3-5kHz) for pick attack 'crunch'
    # This is where string scrape and pick texture lives
    sos_presence = signal.butter(2, [2500 / nyquist, 5500 / nyquist], btype='band', output='sos')
    presence_band = signal.sosfilt(sos_presence, y)
    y = y + (presence_band * 0.4)  # Boost presence by 40%
    
    # Add bass harmonics for "grit" and "chop" in low end (80-200Hz)
    # This gives the characteristic "chunky" rhythm tone
    bass_band = lows * 1.5  # Boost low end signal
    bass_driven = bass_band / (1.0 + np.abs(bass_band) * 0.7)  # Soft clip bass for grit
    y = y + (bass_driven * 0.25)  # Mix in gritty bass
    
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

def dc_block(x, sr, hz=10.0):
    """
    Simulates coupling capacitors between stages (High-pass filter).
    Prevents DC bias accumulation which can cause 'gating' or silence
    when the signal is heavily distorted/asymmetric.
    Uses a very low cutoff to minimize phase distortion.
    """
    nyquist = sr / 2
    # 1st order butterworth highpass with very low cutoff (10Hz instead of 20Hz)
    # This is gentler and reduces phase artifacts
    sos = signal.butter(1, hz / nyquist, btype='high', output='sos')
    return signal.sosfilt(sos, x)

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
    # LOW gain at first to preserve dynamics
    # Map user_gain (1-10) to input level (0.5 to 3.0)
    input_level = 0.5 + (user_gain - 1.0) * 0.28
    x = x * input_level
    x = tube_stage(x, gain=2.5, bias=0.05)  # Reduced gain and bias
    
    # Stage 2: Second Gain Stage (driven by Volume knob)
    # Map user gain (1-10) to a drive factor
    # At gain=1, drive should be minimal (~1.5)
    # At gain=10, drive should be higher (~5.0)
    drive_stage_2 = 1.0 + (user_gain * 0.44)
    x = tube_stage(x, gain=drive_stage_2, bias=0.1)  # Reduced bias
    
    # Apply tube compression (natural sag and sustain)
    # LIGHTER compression for more clarity and pick attack
    x = tube_compression(x, threshold=0.35, ratio=2.0, makeup_gain=1.05)
    
    # DC block ONCE after cascaded gain stages (not after each stage)
    x = dc_block(x, sr)
    
    # --- Tone Stack ---
    # Tone stack usually causes signal loss (insertion loss), so we might need makeup gain after
    bass = params.get('bass', 0.5)
    treble = params.get('treble', 0.5)
    x = tone_stack(x, sr, bass, treble)
    
    # Makeup gain after tone stack (reduced for clarity)
    x = x * 1.2
    
    # --- Tremolo ---
    tremolo_enabled = params.get('tremolo_enabled', False)
    speed = params.get('speed', 5.0)
    depth = params.get('depth', 0.0)
    
    if tremolo_enabled and depth > 0.01:
        x = tremolo(x, sr, speed, depth)
        
    # --- Power Amp Stage (6L6 Push-Pull) ---
    # The user wants "overdriven power amp" sound.
    # We need to drive this stage HARD if the gain is high.
    # We simulate the Phase Inverter + Power Tubes here.
    # Push-pull is more symmetric.
    
    # Drive factor depends on user gain too (master volume concept)
    # At low gain, power amp should be clean
    power_drive = 1.0 + (user_gain * 0.25)
    x = power_amp_stage(x, drive=power_drive)
    
    # Final DC block (simulating output transformer)
    x = dc_block(x, sr)
    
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

def process_audio_realtime(buffer, params):
    """
    Real-time processing for live guitar input.
    Optimized for low latency with small buffer sizes.
    
    Args:
        buffer: Input audio buffer (numpy array, mono)
        params: Dictionary of amp parameters
        
    Returns:
        Processed audio buffer (same length as input)
    """
    global _realtime_state
    
    # Load IR if not already loaded
    if not _realtime_state.ir_loaded:
        ir_path = params.get('ir_path', 'supro_ir.wav')
        _realtime_state.load_ir(ir_path)
    
    x = buffer.copy()
    sr = _realtime_state.sr
    
    # --- Gain Staging (same as offline) ---
    user_gain = params.get('gain', 5.0)
    
    # Stage 1: Input Preamp
    input_level = 0.5 + (user_gain - 1.0) * 0.28
    x = x * input_level
    x = tube_stage(x, gain=2.5, bias=0.05)
    
    # Stage 2: Second Gain Stage
    drive_stage_2 = 1.0 + (user_gain * 0.44)
    x = tube_stage(x, gain=drive_stage_2, bias=0.1)
    
    # Tube compression
    x = tube_compression(x, threshold=0.35, ratio=2.0, makeup_gain=1.05)
    
    # DC block (simplified for realtime - use stateful filter in production)
    nyquist = sr / 2
    sos = signal.butter(1, 10.0 / nyquist, btype='high', output='sos')
    x = signal.sosfilt(sos, x)
    
    # --- Tone Stack ---
    bass = params.get('bass', 0.5)
    treble = params.get('treble', 0.5)
    x = tone_stack(x, sr, bass, treble)
    x = x * 1.2  # Makeup gain
    
    # --- Tremolo ---
    tremolo_enabled = params.get('tremolo_enabled', False)
    speed = params.get('speed', 5.0)
    depth = params.get('depth', 0.0)
    
    if tremolo_enabled and depth > 0.01:
        x = tremolo(x, sr, speed, depth)
    
    # --- Power Amp ---
    power_drive = 1.0 + (user_gain * 0.25)
    x = power_amp_stage(x, drive=power_drive)
    
    # Final DC block
    x = signal.sosfilt(sos, x)
    
    # --- Cabinet Simulation (optimized) ---
    if _realtime_state.ir is not None:
        # Use overlap-add convolution for real-time
        # For simplicity, just convolve (will add some latency)
        x = signal.fftconvolve(x, _realtime_state.ir, mode='same')
    else:
        # Fallback lowpass
        b, a = signal.butter(4, 5000 / nyquist, btype='low')
        x = signal.lfilter(b, a, x)
    
    # --- Output limiting (prevent clipping) ---
    max_val = np.max(np.abs(x))
    if max_val > 0.89:
        x = x / max_val * 0.89
    
    return x.astype(np.float32)
