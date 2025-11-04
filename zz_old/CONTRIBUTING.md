# Contributing to OpenChamp Admin Tool

Thank you for your interest in improving the OpenChamp Admin Tool! This document provides guidance for developers looking to contribute to the project.

## Development Environment Setup

### Prerequisites

```bash
# Python 3.11+
python --version

# Clone the repository (if you haven't already)
git clone https://github.com/OpenChampionship/openchamppc.git
cd openchamppc/_tools
```

### Installing Development Dependencies

```bash
# Create a virtual environment (optional but recommended)
python -m venv venv
source venv/Scripts/activate  # On Windows: venv\Scripts\activate

# Install development packages
pip install -e .  # Installs the admin_tool package in development mode
```

### Project Structure Quick Reference

```
_tools/
├── admin_tool/
│   ├── __init__.py           # Package exports
│   ├── constants.py          # Configuration constants
│   ├── config.py             # ConfigManager class
│   ├── service_manager.py    # ServiceManager class
│   ├── resource_monitor.py   # ResourceMonitor class
│   ├── ui.py                 # UI components
│   └── main.py               # Application entry point
├── AdminTool.py              # Legacy entry point
└── README.md                 # User documentation
```

## Code Organization

### Module Responsibilities

#### `constants.py`
- **Purpose**: Centralized configuration values
- **Contains**: Colors, timeouts, versions, UI dimensions
- **When to modify**: Adding new timeout values, changing color scheme, updating versions
- **Example addition**:
  ```python
  NEW_TIMEOUT = 300  # Add new timeout constant
  COLORS['new_status'] = '#ffff00'  # Add new color
  ```

#### `config.py`
- **Purpose**: Configuration persistence
- **Class**: `ConfigManager` - handles load/save of settings
- **When to modify**: Adding new persistent settings
- **Example addition**:
  ```python
  def update_new_setting(self, value):
      self.data['new_setting'] = value
      self.save()
  ```

#### `service_manager.py`
- **Purpose**: All service operations
- **Sections**:
  - Setup & Installation
  - Container Management
  - Matchmaking Server
  - Build Operations
- **When to modify**: Adding new operations, fixing service issues
- **Example addition**:
  ```python
  def new_operation(self):
      """Perform a new operation."""
      try:
          # Implementation
          return True, "Success message"
      except Exception as e:
          return False, f"Error: {e}"
  ```

#### `resource_monitor.py`
- **Purpose**: Real-time monitoring
- **Class**: `ResourceMonitor` - gathers container/process stats
- **When to modify**: Adding new monitoring metrics
- **Example addition**:
  ```python
  def get_disk_usage(self):
      """Get disk usage information."""
      return psutil.disk_usage(str(self.manager.install_dir))
  ```

#### `ui.py`
- **Purpose**: User interface components
- **Contains**: UI classes, event handlers, layout
- **When to modify**: Changing appearance, adding UI elements, fixing layout issues
- **Style**: Uses tkinter with dark theme

## Development Workflow

### 1. Fork and Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/issue-description
```

### 2. Making Changes

Follow these guidelines:

**Naming Conventions:**
- Functions and methods: `lowercase_with_underscores`
- Classes: `PascalCase`
- Constants: `UPPERCASE_WITH_UNDERSCORES`
- Private methods/variables: `_leading_underscore`

**Code Style:**
- Follow PEP 8 conventions
- Maximum line length: 100 characters (soft), 120 (hard)
- Use type hints where practical
- Add docstrings to all public methods

**Example method:**
```python
def process_data(self, input_value: str) -> bool:
    """
    Process the input data.
    
    Args:
        input_value: The input string to process
    
    Returns:
        bool: True if processing succeeded, False otherwise
    """
    try:
        result = self._internal_process(input_value)
        return True
    except ValueError as e:
        logger.error(f"Processing failed: {e}")
        return False
```

### 3. Testing Your Changes

```bash
# Run the application
python AdminTool.py

# Test specific workflow:
# 1. First-time setup (delete ~/.openchamp_admin_config.json first)
# 2. Database container operations
# 3. Matchmaking server operations
# 4. Settings dialog
# 5. Pull latest workflow
```

### 4. Commit and Push

```bash
git add .
git commit -m "feat: add new feature" 
# or
git commit -m "fix: resolve issue with X"
git push origin feature/your-feature-name
```

### 5. Pull Request

Create a pull request with:
- Clear description of changes
- Motivation and context
- Any breaking changes noted
- Testing checklist completed

## Common Development Tasks

### Adding a New Database Setting

1. **Add to `constants.py`:**
   ```python
   DEFAULT_DB_SETTINGS = {
       # ... existing settings ...
       'new_setting': 'default_value',
   }
   ```

2. **Update `config.py`:**
   ```python
   def update_new_setting(self, value):
       self.data['db_settings']['new_setting'] = value
       self.save()
   ```

3. **Update UI in `ui.py`:**
   - Add entry field to settings window
   - Connect save button to call `update_new_setting()`

4. **Test:** Create settings, modify value, restart app, verify persistence

### Adding a New Service Operation

1. **Add method to `ServiceManager` in `service_manager.py`:**
   ```python
   def new_operation(self) -> tuple[bool, str]:
       """
       Perform new operation.
       
       Returns:
           Tuple of (success: bool, message: str)
       """
       try:
           # Implementation using subprocess.run()
           result = subprocess.run(
               ['command', 'args'],
               capture_output=True,
               text=True,
               timeout=OPERATION_TIMEOUT
           )
           return result.returncode == 0, result.stdout
       except subprocess.TimeoutExpired:
           return False, "Operation timed out"
       except Exception as e:
           return False, f"Error: {e}"
   ```

2. **Add UI button in `ui.py`:**
   ```python
   button = tk.Button(
       frame,
       text="Perform Operation",
       command=self.on_new_operation,
       # ... styling ...
   )
   ```

3. **Add callback in UI class:**
   ```python
   def on_new_operation(self):
       success, msg = self.service_manager.new_operation()
       status = "✓" if success else "✗"
       self.status_label.config(text=f"{status} {msg}")
   ```

### Adding Monitoring Metrics

1. **Add to `ResourceMonitor` in `resource_monitor.py`:**
   ```python
   def get_network_stats(self) -> dict:
       """Get network statistics."""
       stats = psutil.net_if_stats()
       return {name: s._asdict() for name, s in stats.items()}
   ```

2. **Update UI monitoring panel:**
   ```python
   network_info = self.resource_monitor.get_network_stats()
   # Display in UI
   ```

### Adding a New Timeout Value

1. **Add to `constants.py`:**
   ```python
   NEW_OPERATION_TIMEOUT = 120
   ```

2. **Use in `service_manager.py`:**
   ```python
   from .constants import NEW_OPERATION_TIMEOUT
   
   subprocess.run(cmd, timeout=NEW_OPERATION_TIMEOUT)
   ```

## Debugging Tips

### Enable Debug Output

Add to `service_manager.py` or `resource_monitor.py`:

```python
import logging
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)
```

### Check Configuration

```python
# In Python console
from admin_tool import ConfigManager
cm = ConfigManager()
print(cm.data)  # View all settings
print(cm.install_dir)  # View install directory
```

### Test Service Methods

```python
# In Python console
from admin_tool import ServiceManager
sm = ServiceManager()
success, msg = sm.get_podman_containers()
print(success, msg)
```

### Monitor Output in Real-Time

For matchmaking server operations, the output window shows:
- Click the matchmaking output button
- Logs display in real-time
- Useful for debugging startup issues

## Performance Considerations

### Current Timings

| Operation | Timeout | Location |
|-----------|---------|----------|
| Podman stats | 5s | service_manager.py:get_container_stats() |
| Git operations | 60s | constants.py: GIT_TIMEOUT |
| Godot build | 180s | constants.py: GODOT_TIMEOUT |
| Large builds | 240s | constants.py: LARGE_BUILD_TIMEOUT |

### Optimization Guidelines

- Use queue.Queue for thread-safe communication
- Keep UI thread responsive (don't block in callbacks)
- Use `after()` for periodic updates instead of sleep loops
- Cache heavy operations (e.g., podman stats)
- Respect timeout values when adding new operations

## Thread Safety

The application uses threading for monitoring and background operations:

```python
# CORRECT: Use queue for thread-safe communication
self.progress_queue.put(('update', message))

# INCORRECT: Never directly modify UI from background thread
self.status_label.config(text=new_text)  # WRONG!

# Process queue in main thread
def process_queue(self):
    while True:
        try:
            item_type, data = self.progress_queue.get_nowait()
            if item_type == 'update':
                self.status_label.config(text=data)
        except queue.Empty:
            break
```

## Error Handling Patterns

### Service Methods

Always return tuple of (success: bool, message: str):

```python
def operation(self) -> tuple[bool, str]:
    try:
        result = subprocess.run(...)
        if result.returncode == 0:
            return True, "Operation succeeded"
        else:
            return False, f"Operation failed: {result.stderr}"
    except subprocess.TimeoutExpired:
        return False, "Operation timed out"
    except Exception as e:
        return False, f"Unexpected error: {e}"
```

### UI Callbacks

Always check success status:

```python
def on_button_click(self):
    success, msg = self.service_manager.operation()
    if success:
        self.show_success(msg)
    else:
        self.show_error(msg)
```

## Documentation Standards

### Docstring Format

```python
def complex_operation(self, param1: str, param2: int) -> dict:
    """
    Perform a complex operation with multiple parameters.
    
    This method does X, Y, and Z. It uses Podman to manage
    containers and handles errors gracefully.
    
    Args:
        param1: Description of param1
        param2: Description of param2 in integers
    
    Returns:
        dict: Dictionary with keys 'status', 'message', 'data'
    
    Raises:
        ValueError: If param1 is empty
        TimeoutError: If operation exceeds timeout
    
    Example:
        >>> result = obj.complex_operation("input", 42)
        >>> print(result['status'])
        'success'
    """
```

### Inline Comments

```python
# Use comments for WHY, not WHAT
# Good:
if success_rate > 0.95:  # We only trust highly reliable operations
    proceed = True

# Bad:
success_rate = 0.99  # Set success rate to 0.99
```

## Testing Checklist Before PR

- [ ] Code follows PEP 8 style guidelines
- [ ] All new public methods have docstrings
- [ ] No console errors or warnings
- [ ] Tested on relevant Python version
- [ ] UI changes tested in dark theme
- [ ] Configuration changes tested persist
- [ ] Service operations return proper (bool, str) tuples
- [ ] No hardcoded paths (use Path objects)
- [ ] Error cases handled gracefully
- [ ] Timeout values from constants.py
- [ ] No threading issues (use queues)

## Version Bumping

When making a release:

1. Update `__version__` in `admin_tool/__init__.py`
2. Update `GODOT_VERSION` in `constants.py` if applicable
3. Document changes in release notes
4. Tag commit with version: `git tag v1.0.1`

## Getting Help

- **Questions about code**: Open a Discussion
- **Found a bug**: Open an Issue with reproduction steps
- **Want to discuss a feature**: Start a Discussion first
- **Need to refactor something**: Reference the architecture documentation

## Code Review Expectations

When your PR is reviewed:
- We may ask for changes or clarifications
- All feedback aims to improve code quality
- Requested changes usually require approval before merge
- Be prepared to discuss design decisions

## Recognition

Contributors will be:
- Added to `CONTRIBUTORS.md` file
- Thanked in release notes
- Credited for significant features

## License

By contributing, you agree that your contributions will be licensed under the same license as OpenChamp.

---

Thank you for making OpenChamp Admin Tool better! 🎉
