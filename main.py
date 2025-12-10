import sys
import os

import sys
import os
import tkinter as tk
import gui

if __name__ == "__main__":
    print("Starting Supro 1690T Simulator...")
    
    # Check for IR file
    if not os.path.exists("supro_ir.wav"):
        print("Warning: 'supro_ir.wav' not found. The simulator will use a fallback filter.")
        print("For better results, place a Cabinet Impulse Response WAV file named 'supro_ir.wav' in this folder.")
        
    try:
        root = tk.Tk()
        app = gui.AmpGUI(root)
        root.mainloop()
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
