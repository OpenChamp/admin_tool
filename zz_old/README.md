# OpenChamp Admin Tool

An application for managing OpenChamp services, containers, and build operations. This tool provides a comprehensive interface for controlling database containers, matchmaking servers, and coordinating the build pipeline. It's primary purpose is emulating the network architecture on a local machine.

## Features

✨ **Service Management**
- Start/Stop database containers with persistent storage options
- Start/Stop matchmaking server with real-time output monitoring
- Single-click toggles with visual status indicators

🐳 **Container Monitoring**
- Real-time resource monitoring (CPU, Memory, Uptime)
- Color-coded status (Green=Running, Red=Stopped)
- Detailed container information display

🛠️ **Build Automation**
- Automated Godot game server builds
- Go binary compilation for matchmaking server
- Podman container image building
- Coordinated build pipeline with progress tracking

⚙️ **Configuration**
- Persistent database settings
- Custom database image support
- Configurable container names and ports
- Easy-to-use settings interface

## Project Structure

```
_tools/
├── admin_tool/                 # Main package directory
│   ├── __init__.py            # Package initialization
│   ├── constants.py           # Color scheme, versions, timeouts
│   ├── config.py              # Configuration persistence
│   ├── service_manager.py     # Service operations (containers, builds, processes)
│   ├── resource_monitor.py    # Container and process monitoring
│   ├── ui.py                  # UI components (original AdminTool.py code)
│   └── main.py                # Application entry point
├── AdminTool.py               # Legacy wrapper for backward compatibility
├── README.md                  # This file
└── CONTRIBUTING.md            # Development guidelines
```

## Installation & Setup

### Requirements

- Python 3.11+
- tkinter (usually comes with Python)
- Podman (for container management)
- Git (for repository cloning)
- Go (for matchmaking server builds)
- Godot 4.5.1+ (downloaded automatically)

### First Run

Run the tool for the first time:

```bash
python _tools/AdminTool.py
```

The application will:
1. Show an installation wizard
2. Ask for installation directory (defaults to `~/OpenChamp`)
3. Clone both repositories (openchampps, openchamppc)
4. Download and extract Godot 4.5.1
5. Create configuration file at `~/.openchamp_admin_config.json`

### Subsequent Runs

Simply run:

```bash
python _tools/AdminTool.py
```

## Module Documentation

### `constants.py`

Centralized configuration for the application:

```python
# Color scheme for dark theme
COLORS = {
    'bg': '#1e1e1e',              # Main background
    'fg': '#e0e0e0',              # Foreground text
    'accent': '#0d47a1',          # Primary accent color
    'accent_light': '#1565c0',    # Lighter accent for hover
    'success': '#4caf50',         # Success color (green)
    'error': '#f44336',           # Error color (red)
    # ...
}

# Godot version to download
GODOT_VERSION = "4.5.1"

# Timeout values (in seconds)
SUBPROCESS_TIMEOUT = 10
GIT_TIMEOUT = 60
GODOT_TIMEOUT = 180
BUILD_TIMEOUT = 180
LARGE_BUILD_TIMEOUT = 240
```

### `config.py` - ConfigManager

Handles persistent configuration storage and retrieval:

```python
manager = ConfigManager()

# Access configuration
manager.install_dir      # Installation directory (Path)
manager.db_settings      # Database settings (Dict)

# Update configuration
manager.update_install_dir('/new/path')
manager.update_db_settings({'database_port': '5433'})

# Save to file
manager.save()
```

**Config File Location:** `~/.openchamp_admin_config.json`

**Default Database Settings:**
- container_name: 'openchamp-db'
- database_host: '127.0.0.1'
- database_name: 'openchamp'
- database_user: 'openchamp'
- database_password: 'openchamp'
- database_port: '5432'
- persistent_database: True
- custom_image: False
- custom_image_tag: 'postgres:latest'

### `service_manager.py` - ServiceManager

Core service operations including container management, process execution, and builds:

#### Container Management

```python
manager = ServiceManager()

# Database Container
success, msg = manager.start_database_container()
success, msg = manager.stop_database_container()

# Matchmaking Server
success, msg = manager.start_matchmaking_server()
success, msg = manager.stop_matchmaking_server()

# Get info
containers = manager.get_podman_containers()
stats = manager.get_container_stats(container_id)
```

#### Build Operations

```python
# Orchestrated build pipeline
progress_queue = queue.Queue()
success, msg = manager.pull_latest_versions(progress_queue)

# Individual builds
success, msg = manager.download_and_extract_godot(progress_queue)
success, msg = manager._build_godot_server()
success, msg = manager._build_matchmaking_binary()
```

#### Configuration Management

```python
# Update settings
manager.update_install_dir('/new/path')
manager.update_db_settings({
    'database_port': '5433',
    'persistent_database': False
})
```

### `resource_monitor.py` - ResourceMonitor

Real-time monitoring of containers and processes:

```python
monitor = ResourceMonitor(service_manager)

# Get container information
containers = monitor.get_container_info()
# Returns: List[Dict] with name, state, status, cpu, memory, uptime

# Get matchmaking process info
info = monitor.get_matchmaking_info()
# Returns: Dict with pid, name, cpu_percent, memory_mb, status
```

### `ui.py` - AdminToolUI

The user interface layer (imported from original AdminTool.py). Includes:

- Main application window with header
- Control panel for database and matchmaking server management
- Monitoring panel with container tree view and matchmaking info
- Settings window for database configuration
- Matchmaking output window for real-time server logs
- Pull Latest progress window for build operations

## Usage Workflows

### Starting Services

1. Click "Start/Stop" for Database Container
   - Status indicator changes from red → green
   - Container appears in monitoring table with green background
   
2. Click "Start/Stop" for Matchmaking Server
   - Server binary starts from `openchampps/server`
   - Output window opens showing real-time logs
   - Status indicator changes from red → green
   - Process appears in matchmaking info

### Configuring Database

1. Click "Settings" button
2. Modify settings:
   - Container Name
   - Database Name, User, Password
   - Port mapping
   - Persistent storage toggle
   - Custom image options
3. Click "Save Settings"
4. Settings persist to config file

### Building and Updating

1. Click "Pull Latest"
2. Progress window opens showing:
   - Git repository updates
   - Container image pulls
   - Godot game server build
   - GameServer container build
   - MatchMaking binary build
   - MatchMaking container build
3. Binaries placed at `openchampps/server`
4. Images built and tagged with `:latest`

### Monitoring

The monitoring panel auto-updates every 2 seconds showing:
- All running containers
- CPU and memory usage
- Container uptime
- Color-coded status (green/red)
- Matchmaking process info

## Architecture

### Threading Model

- **Main Thread**: UI and user interaction
- **Monitoring Thread**: Polls containers every 2 seconds
- **Process Output Thread**: Reads matchmaking server output
- **Operation Threads**: Builds, downloads, git operations

### Queue-Based Communication

All background thread operations use queues for thread-safe communication with the UI:

```python
progress_queue = queue.Queue()
# Background thread puts updates
progress_queue.put(('message', 'Operation started'))
progress_queue.put(('update', 'Step completed'))
progress_queue.put(('complete', None))

# Main thread processes periodically
self.root.after(100, self.process_output_queue)
```

### Environment Variables

Matchmaking server receives database configuration via environment variables:

```python
env = {
    "DB_HOST": "127.0.0.1",
    "DB_PORT": "5432",
    "DB_USER": "openchamp",
    "DB_PASSWORD": "openchamp",
    "DB_NAME": "openchamp",
}
```

## Troubleshooting

### Database Container Won't Start

- Check if Podman is installed: `podman --version`
- Check if container already exists: `podman ps -a | grep openchamp-db`
- Check port availability: `netstat -an | grep 5432`
- Review settings in Settings dialog

### Matchmaking Server Won't Start

- Ensure "Pull Latest" has been run first
- Check if binary exists: `ls ~/OpenChamp/openchampps/server`
- Check output window for error messages
- Verify database is running

### Godot Build Fails

- Ensure Godot was downloaded: `ls ~/OpenChamp/godot`
- Check Godot is executable: `chmod +x ~/OpenChamp/godot/Godot*`
- Verify export preset exists in openchamppc project
- Check free disk space

### Podman Commands Fail

- Verify Podman service is running: `systemctl status podman`
- For rootless Podman: Ensure user namespace is configured
- Check Podman socket permissions

## Configuration File

Located at `~/.openchamp_admin_config.json`:

```json
{
  "install_dir": "/home/user/OpenChamp",
  "db_settings": {
    "container_name": "openchamp-db",
    "database_host": "127.0.0.1",
    "database_name": "openchamp",
    "database_user": "openchamp",
    "database_password": "openchamp",
    "database_port": "5432",
    "persistent_database": true,
    "custom_image": false,
    "custom_image_tag": "postgres:latest"
  }
}
```

## Color Scheme

The UI uses a professional dark theme:

| Element | Color | Hex |
|---------|-------|-----|
| Background | Dark Gray | #1e1e1e |
| Text | Light Gray | #e0e0e0 |
| Accent | Deep Blue | #0d47a1 |
| Accent Hover | Blue | #1565c0 |
| Success | Green | #4caf50 |
| Error | Red | #f44336 |
| Panels | Darker Gray | #2d2d2d |

## Performance Considerations

- Monitoring updates every 2 seconds (configurable in constants.py)
- Queue processing every 500ms
- Output processing every 100ms
- Podman stats timeout is 5 seconds
- Large builds timeout after 240 seconds

## Future Enhancements

- [ ] Log persistence to file
- [ ] Scheduled operations
- [ ] Multiple environment profiles
- [ ] Web dashboard interface
- [ ] Systemd service integration
- [ ] Health checks and auto-recovery
- [ ] Performance graphs and history

## License

Part of the OpenChamp project

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review application output window
3. Check `~/.openchamp_admin_config.json`
4. Verify all prerequisites are installed
