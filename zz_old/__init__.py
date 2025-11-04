"""
OpenChamp Admin Tool - Service and Container Management
A modern dark-themed tkinter application for managing services and monitoring resource usage.
"""

from constants import GODOT_VERSION, COLORS
from config import ConfigManager
from service_manager import ServiceManager
from resource_monitor import ResourceMonitor
from ui import AdminToolUI
from main import main

__version__ = "1.0.0"
__all__ = [
    'GODOT_VERSION',
    'COLORS',
    'ConfigManager',
    'ServiceManager',
    'ResourceMonitor',
    'AdminToolUI',
    'main',
]
