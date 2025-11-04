"""
Constants for the OpenChamp Admin Tool
"""

# Version info
GODOT_VERSION = "4.5.1"

# Color scheme for dark theme
COLORS = {
    'bg': '#1e1e1e',
    'fg': '#e0e0e0',
    'accent': '#0d47a1',
    'accent_light': '#1565c0',
    'success': '#4caf50',
    'warning': '#ff9800',
    'error': '#f44336',
    'panel_bg': '#2d2d2d',
    'border': '#404040'
}

# Default database settings
DEFAULT_DB_SETTINGS = {
    'container_name': 'openchamp-db',
    'database_host': '127.0.0.1',
    'database_name': 'openchamp',
    'database_user': 'openchamp',
    'database_password': 'openchamp',
    'database_port': '5432',
    'persistent_database': True,
    'custom_image': False,
    'custom_image_tag': 'postgres:latest'
}

# File paths
LOG_FILE_NAME = "openchamp_admin_tool.log"
MM_SERVER_BUILD_NAME = "oc_matchmaking_server.exe"
DS_SERVER_BUILD_NAME = "oc_dedicated_server.exe"

# UI Dimensions
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 700
INIT_WINDOW_WIDTH = 600
INIT_WINDOW_HEIGHT = 500
OUTPUT_WINDOW_WIDTH = 800
OUTPUT_WINDOW_HEIGHT = 500
SETTINGS_WINDOW_WIDTH = 600
SETTINGS_WINDOW_HEIGHT = 650

# Monitoring intervals (milliseconds)
MONITORING_UPDATE_INTERVAL = 2000  # 2 seconds
QUEUE_PROCESS_INTERVAL = 500  # 500ms
OUTPUT_PROCESS_INTERVAL = 100  # 100ms

# Timeouts (seconds)
SUBPROCESS_TIMEOUT = 10
GIT_TIMEOUT = 60
BUILD_TIMEOUT = 180
LARGE_BUILD_TIMEOUT = 240
GODOT_TIMEOUT = 180
DOWNLOAD_TIMEOUT = 120
