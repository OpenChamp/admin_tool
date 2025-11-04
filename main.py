"""
OpenChamp Admin Tool - Main entry point
A modern dark-themed tkinter application for managing services and monitoring resource usage.
"""

import tkinter as tk
from pathlib import Path
import sys


def main():
    """Main entry point for the application"""
    current_dir = Path(__file__).parent
    sys.path.insert(0, str(current_dir.parent))

    from ui import AdminToolUI
    root = tk.Tk()
    app = AdminToolUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
