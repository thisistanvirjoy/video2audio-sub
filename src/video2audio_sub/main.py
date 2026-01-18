"""Main entry point for the YouTube Audio-Subtitle Extractor application."""

import sys
import tkinter as tk
from pathlib import Path

from .gui.main_window import MainWindow


def main():
    """Main function to start the GUI application."""
    root = tk.Tk()
    app = MainWindow(root)
    
    # Handle window closing
    def on_closing():
        app.cleanup()
        root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        app.cleanup()
        sys.exit(0)


if __name__ == "__main__":
    main()
