"""
OpenChamp Admin Tool - Main entry point
A modern dark-themed tkinter application for managing services and monitoring resource usage.
"""

import tkinter as tk
from pathlib import Path
import sys


def main():
    """Main entry point for the application"""
    # Add parent directory to path for imports
    current_dir = Path(__file__).parent
    sys.path.insert(0, str(current_dir.parent))

    # Import UI after path is set
    from ui import AdminToolUI

    # Create root window
    root = tk.Tk()

    # Initialize the UI
    app = AdminToolUI(root)

    # Set window close handler
    root.protocol("WM_DELETE_WINDOW", app.on_closing)

    # Start the application
    root.mainloop()


if __name__ == "__main__":
    main()
