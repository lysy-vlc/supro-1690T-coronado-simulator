import tkinter as tk
from tkinter import filedialog, messagebox
import sounddevice as sd
import soundfile as sf
import threading
import os
import sys
import numpy as np
from amp_model import process_audio

class AmpGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Supro 1690T Simulator")
        self.root.geometry("600x750")
        
        self.input_path = None
        self.output_path = "output.wav"
        self.is_playing = False
        self.playback_stream = None
        self.audio_data = None
        self.fs = 44100
        self.current_frame = 0
        
        # Parameters
        self.params = {
            'gain': tk.DoubleVar(value=5.0),
            'bass': tk.DoubleVar(value=0.5),
            'treble': tk.DoubleVar(value=0.5),
            'speed': tk.DoubleVar(value=5.0),
            'depth': tk.DoubleVar(value=0.0),
            'ir_path': "supro_ir.wav"
        }
        
        self.create_widgets()
        
    def create_widgets(self):
        # Header
        lbl_title = tk.Label(self.root, text="Supro 1690T 'Coronado' Simulator", font=("Helvetica", 16, "bold"))
        lbl_title.pack(pady=10)
        
        # File I/O Section
        frame_file = tk.LabelFrame(self.root, text="1. Input Signal", padx=10, pady=10)
        frame_file.pack(fill="x", padx=15, pady=5)
        
        btn_load = tk.Button(frame_file, text="Load Guitar Track (WAV/MP3)", command=self.load_file)
        btn_load.pack(fill="x")
        
        self.lbl_file = tk.Label(frame_file, text="No file loaded", fg="gray", wraplength=500)
        self.lbl_file.pack(pady=5)
        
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
        
        # Seek Slider
        self.seek_var = tk.DoubleVar(value=0.0)
        self.seek_slider = tk.Scale(frame_actions, variable=self.seek_var, from_=0.0, to=100.0, 
                                    orient=tk.HORIZONTAL, label="Seek (%)", command=self.on_seek)
        self.seek_slider.pack(fill="x", pady=5)
        
        # Status Bar
        self.lbl_status = tk.Label(self.root, text="Ready", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.lbl_status.pack(side=tk.BOTTOM, fill="x")

    def add_slider(self, parent, label, variable, min_val, max_val):
        frame = tk.Frame(parent)
        frame.pack(fill="x", pady=2)
        lbl = tk.Label(frame, text=label, width=15, anchor="w")
        lbl.pack(side="left")
        scale = tk.Scale(frame, variable=variable, from_=min_val, to=max_val, orient=tk.HORIZONTAL, resolution=0.1)
        scale.pack(side="right", expand=True, fill="x")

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
        p = {k: v.get() for k, v in self.params.items() if k != 'ir_path'}
        p['ir_path'] = self.params['ir_path']
        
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
        # If playing, we might want to restart from new position
        # For simplicity, we just update the start position for the next Play click
        # or if playing, we stop and restart.
        if self.is_playing and self.audio_data is not None:
            self.stop_audio()
            # Calculate new frame
            percent = float(value)
            total_frames = len(self.audio_data)
            self.current_frame = int((percent / 100.0) * total_frames)
            self.start_playback_stream()

    def start_playback_stream(self):
        if self.audio_data is None:
            return

        self.is_playing = True
        
        def callback(outdata, frames, time, status):
            if status:
                print(status)
            
            chunk_size = len(outdata)
            end_frame = self.current_frame + chunk_size
            
            if self.current_frame >= len(self.audio_data):
                raise sd.CallbackStop()
                
            chunk = self.audio_data[self.current_frame:end_frame]
            
            # If chunk is smaller than buffer (end of file), pad with zeros
            if len(chunk) < chunk_size:
                outdata[:len(chunk)] = chunk
                outdata[len(chunk):] = 0
                raise sd.CallbackStop()
            else:
                outdata[:] = chunk
                
            self.current_frame += chunk_size
            
            # Update slider (thread safe call)
            progress = (self.current_frame / len(self.audio_data)) * 100.0
            self.root.after(0, lambda: self.seek_var.set(progress))

        self.playback_stream = sd.OutputStream(
            samplerate=self.fs, 
            channels=self.audio_data.shape[1] if len(self.audio_data.shape) > 1 else 1,
            callback=callback
        )
        self.playback_stream.start()

    def play_original(self):
        if self.input_path:
            self.stop_audio()
            data, fs = sf.read(self.input_path, always_2d=True)
            self.audio_data = data
            self.fs = fs
            self.current_frame = 0
            self.start_playback_stream()

    def play_processed(self):
        if os.path.exists(self.output_path):
            self.stop_audio()
            data, fs = sf.read(self.output_path, always_2d=True)
            self.audio_data = data
            self.fs = fs
            self.current_frame = 0
            self.start_playback_stream()
        else:
            messagebox.showinfo("Info", "Process audio first.")

    def stop_audio(self):
        self.is_playing = False
        if self.playback_stream:
            self.playback_stream.stop()
            self.playback_stream.close()
            self.playback_stream = None

if __name__ == "__main__":
    root = tk.Tk()
    app = AmpGUI(root)
    root.mainloop()
