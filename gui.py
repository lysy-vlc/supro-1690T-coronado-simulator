import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import sounddevice as sd
import soundfile as sf
import threading
import os
import sys
import numpy as np
from amp_model import process_audio, process_audio_realtime

class AmpGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Supro 1690T Simulator")
        self.root.geometry("600x750")
        
        self.input_path = None
        self.output_path = "output.wav"
        self.is_playing = False
        
        # Live mode state
        self.mode = tk.StringVar(value="file")  # "file" or "live"
        self.live_stream = None
        self.is_live_active = False
        self.input_device = None
        self.output_device = None
        
        # Parameters
        self.params = {
            'gain': tk.DoubleVar(value=5.0),
            'bass': tk.DoubleVar(value=0.5),
            'treble': tk.DoubleVar(value=0.65),
            'speed': tk.DoubleVar(value=5.0),
            'depth': tk.DoubleVar(value=0.0),
            'tremolo_enabled': tk.BooleanVar(value=False),
            'ir_path': "supro_ir.wav"
        }
        
        self.create_widgets()
        
    def create_widgets(self):
        # Header
        lbl_title = tk.Label(self.root, text="Supro 1690T 'Coronado' Simulator", font=("Helvetica", 16, "bold"))
        lbl_title.pack(pady=10)
        
        # Mode Selection
        frame_mode = tk.LabelFrame(self.root, text="Mode", padx=10, pady=10)
        frame_mode.pack(fill="x", padx=15, pady=5)
        
        rb_file = tk.Radiobutton(frame_mode, text="File Mode (Test on recordings)", 
                                 variable=self.mode, value="file", command=self.switch_mode)
        rb_file.pack(anchor="w")
        
        rb_live = tk.Radiobutton(frame_mode, text="Live Mode (Play guitar)", 
                                 variable=self.mode, value="live", command=self.switch_mode)
        rb_live.pack(anchor="w")
        
        # File I/O Section
        self.frame_file = tk.LabelFrame(self.root, text="1. Input Signal (File Mode)", padx=10, pady=10)
        self.frame_file.pack(fill="x", padx=15, pady=5)
        
        btn_load = tk.Button(self.frame_file, text="Load Guitar Track (WAV/MP3)", command=self.load_file)
        btn_load.pack(fill="x")
        
        self.lbl_file = tk.Label(self.frame_file, text="No file loaded", fg="gray", wraplength=500)
        self.lbl_file.pack(pady=5)
        
        # Live Mode Section
        self.frame_live = tk.LabelFrame(self.root, text="1. Audio Devices (Live Mode)", padx=10, pady=10)
        self.frame_live.pack(fill="x", padx=15, pady=5)
        self.frame_live.pack_forget()  # Hidden by default
        
        # Input device selection
        lbl_input = tk.Label(self.frame_live, text="Input Device (Guitar Interface):")
        lbl_input.pack(anchor="w", pady=(5,0))
        
        self.combo_input = ttk.Combobox(self.frame_live, state="readonly")
        self.combo_input.pack(fill="x", pady=(0,10))
        
        # Output device selection
        lbl_output = tk.Label(self.frame_live, text="Output Device:")
        lbl_output.pack(anchor="w", pady=(5,0))
        
        self.combo_output = ttk.Combobox(self.frame_live, state="readonly")
        self.combo_output.pack(fill="x", pady=(0,10))
        
        # Refresh devices button
        btn_refresh = tk.Button(self.frame_live, text="🔄 Refresh Devices", command=self.refresh_devices)
        btn_refresh.pack(fill="x", pady=5)
        
        # Live control buttons
        frame_live_ctrl = tk.Frame(self.frame_live)
        frame_live_ctrl.pack(fill="x", pady=5)
        
        self.btn_start_live = tk.Button(frame_live_ctrl, text="▶ START LIVE", command=self.start_live,
                                        bg="#4CAF50", fg="black", font=("Helvetica", 12, "bold"))
        self.btn_start_live.pack(side="left", expand=True, fill="x", padx=2)
        
        self.btn_stop_live = tk.Button(frame_live_ctrl, text="⏹ STOP LIVE", command=self.stop_live,
                                       bg="#f44336", fg="white", font=("Helvetica", 12, "bold"), state="disabled")
        self.btn_stop_live.pack(side="left", expand=True, fill="x", padx=2)
        
        # Controls Section
        frame_controls = tk.LabelFrame(self.root, text="2. Amp Settings", padx=10, pady=10)
        frame_controls.pack(fill="x", padx=15, pady=5)
        
        # Preamp
        self.add_slider(frame_controls, "Volume (Gain)", self.params['gain'], 1.0, 10.0)
        
        # Tone
        self.add_slider(frame_controls, "Bass", self.params['bass'], 0.0, 1.0)
        self.add_slider(frame_controls, "Treble", self.params['treble'], 0.0, 1.0)
        
        # Tremolo Section
        frame_trem = tk.LabelFrame(self.root, text="3. Tremolo", padx=10, pady=10)
        frame_trem.pack(fill="x", padx=15, pady=5)
        
        # Tremolo ON/OFF switch
        tremolo_check = tk.Checkbutton(frame_trem, text="Enable Tremolo", 
                                       variable=self.params['tremolo_enabled'],
                                       command=self.toggle_tremolo_controls)
        tremolo_check.pack(anchor="w", pady=5)
        
        self.add_slider(frame_trem, "Speed (Hz)", self.params['speed'], 1.0, 10.0)
        self.add_slider(frame_trem, "Intensity (Depth)", self.params['depth'], 0.0, 1.0)
        
        # Processing Section
        frame_actions = tk.LabelFrame(self.root, text="4. Process & Play", padx=10, pady=10)
        frame_actions.pack(fill="x", padx=15, pady=5)
        
        btn_process = tk.Button(frame_actions, text="PROCESS AUDIO", command=self.run_processing, 
                                bg="#4CAF50", fg="black", font=("Helvetica", 12, "bold"), height=2)
        btn_process.pack(fill="x", pady=5)
        
        # Playback Controls
        frame_playback = tk.Frame(frame_actions)
        frame_playback.pack(fill="x", pady=5)
        
        btn_play_orig = tk.Button(frame_playback, text="▶ Play Original", command=self.play_original)
        btn_play_orig.pack(side="left", expand=True, fill="x", padx=2)
        
        btn_play_proc = tk.Button(frame_playback, text="▶ Play Processed", command=self.play_processed)
        btn_play_proc.pack(side="left", expand=True, fill="x", padx=2)
        
        btn_stop = tk.Button(frame_playback, text="⏹ Stop", command=self.stop_audio)
        btn_stop.pack(side="left", expand=True, fill="x", padx=2)
        
        # Status Bar
        self.lbl_status = tk.Label(self.root, text="Ready", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.lbl_status.pack(side=tk.BOTTOM, fill="x")
        
        # Populate devices on startup (after status bar is created)
        self.refresh_devices()

    def add_slider(self, parent, label, variable, min_val, max_val):
        frame = tk.Frame(parent)
        frame.pack(fill="x", pady=2)
        lbl = tk.Label(frame, text=label, width=15, anchor="w")
        lbl.pack(side="left")
        scale = tk.Scale(frame, variable=variable, from_=min_val, to=max_val, orient=tk.HORIZONTAL, resolution=0.1)
        scale.pack(side="right", expand=True, fill="x")

    def toggle_tremolo_controls(self):
        # This function can be used to enable/disable sliders when tremolo is off
        # For now, the checkbox alone is sufficient
        pass
    
    def switch_mode(self):
        """Switch between file and live mode"""
        mode = self.mode.get()
        if mode == "file":
            self.frame_file.pack(fill="x", padx=15, pady=5, before=self.frame_live)
            self.frame_live.pack_forget()
            self.stop_live()  # Stop live if running
        else:  # live
            self.frame_live.pack(fill="x", padx=15, pady=5, before=self.frame_file)
            self.frame_file.pack_forget()
            self.stop_audio()  # Stop file playback if running
    
    def refresh_devices(self):
        """Refresh and populate audio device lists"""
        try:
            devices = sd.query_devices()
            
            # Get input devices (with input channels)
            input_devices = [(i, d['name']) for i, d in enumerate(devices) 
                           if d['max_input_channels'] > 0]
            
            # Get output devices (with output channels)
            output_devices = [(i, d['name']) for i, d in enumerate(devices) 
                            if d['max_output_channels'] > 0]
            
            # Populate comboboxes
            if input_devices:
                self.combo_input['values'] = [f"{idx}: {name}" for idx, name in input_devices]
                self.combo_input.current(0)
            
            if output_devices:
                self.combo_output['values'] = [f"{idx}: {name}" for idx, name in output_devices]
                # Try to set default output device
                default_output = sd.default.device[1]
                for i, (idx, name) in enumerate(output_devices):
                    if idx == default_output:
                        self.combo_output.current(i)
                        break
                else:
                    self.combo_output.current(0)
                    
            self.lbl_status.config(text="Audio devices refreshed")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to query audio devices: {e}")
    
    def start_live(self):
        """Start live processing"""
        try:
            # Get selected devices
            input_idx = int(self.combo_input.get().split(':')[0])
            output_idx = int(self.combo_output.get().split(':')[0])
            
            # Get current parameters
            params = {k: v.get() if hasattr(v, 'get') else v for k, v in self.params.items()}
            
            # Start audio stream
            self.is_live_active = True
            
            # Create callback that captures current params
            def audio_callback(indata, outdata, frames, time, status):
                if status:
                    print(f"Audio status: {status}")
                
                if self.is_live_active:
                    # Get fresh params (in case user changes knobs)
                    current_params = {k: v.get() if hasattr(v, 'get') else v 
                                    for k, v in self.params.items()}
                    
                    # Process audio in real-time
                    processed = process_audio_realtime(indata[:, 0], current_params)
                    
                    # Output (mono to stereo if needed)
                    if outdata.shape[1] == 2:
                        outdata[:, 0] = processed
                        outdata[:, 1] = processed
                    else:
                        outdata[:, 0] = processed
                else:
                    outdata.fill(0)
            
            # Open stream with low latency settings
            self.live_stream = sd.Stream(
                device=(input_idx, output_idx),
                samplerate=44100,
                blocksize=512,  # Lower = less latency, but more CPU
                channels=(1, 2),  # Mono input, stereo output
                callback=audio_callback,
                dtype='float32'
            )
            
            self.live_stream.start()
            
            # Update UI
            self.btn_start_live.config(state="disabled")
            self.btn_stop_live.config(state="normal")
            self.lbl_status.config(text="🎸 LIVE MODE ACTIVE - Playing through amp simulator!")
            
        except Exception as e:
            self.is_live_active = False
            messagebox.showerror("Error", f"Failed to start live mode: {e}")
            self.lbl_status.config(text="Error starting live mode")
    
    def stop_live(self):
        """Stop live processing"""
        self.is_live_active = False
        
        if self.live_stream:
            try:
                self.live_stream.stop()
                self.live_stream.close()
                self.live_stream = None
            except:
                pass
        
        # Update UI
        self.btn_start_live.config(state="normal")
        self.btn_stop_live.config(state="disabled")
        self.lbl_status.config(text="Live mode stopped")

    def load_file(self):
        path = filedialog.askopenfilename(filetypes=[("Audio Files", "*.wav *.mp3 *.flac *.ogg")])
        if path:
            self.input_path = path
            self.lbl_file.config(text=os.path.basename(path), fg="black")
            self.lbl_status.config(text="File loaded.")

    def run_processing(self):
        if not self.input_path:
            messagebox.showwarning("Warning", "Please load a file first.")
            return
        
        self.lbl_status.config(text="Processing... please wait.")
        self.root.update()
        
        # Gather params
        p = {k: v.get() if hasattr(v, 'get') else v for k, v in self.params.items()}
        
        # Run in a separate thread to keep GUI responsive
        threading.Thread(target=self._process_thread, args=(p,), daemon=True).start()

    def _process_thread(self, params):
        try:
            process_audio(self.input_path, self.output_path, params)
            self.root.after(0, lambda: self.lbl_status.config(text=f"Done! Saved to {self.output_path}"))
            self.root.after(0, lambda: messagebox.showinfo("Success", "Processing complete!"))
        except Exception as e:
            self.root.after(0, lambda: self.lbl_status.config(text="Error processing file."))
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))

    def on_seek(self, value):
        # Seeking is disabled during playback to avoid issues
        pass

    def play_audio_file(self, path):
        """Simple blocking playback without streaming callback"""
        try:
            data, fs = sf.read(path)
            sd.play(data, fs, blocksize=4096)
            self.is_playing = True
            # Don't wait here - let it play in background
        except Exception as e:
            print(f"Playback error: {e}")
            self.is_playing = False

    def play_original(self):
        if self.input_path:
            self.stop_audio()
            self.play_audio_file(self.input_path)

    def play_processed(self):
        if os.path.exists(self.output_path):
            self.stop_audio()
            self.play_audio_file(self.output_path)
        else:
            messagebox.showinfo("Info", "Process audio first.")

    def stop_audio(self):
        sd.stop()
        self.is_playing = False

if __name__ == "__main__":
    root = tk.Tk()
    app = AmpGUI(root)
    root.mainloop()
