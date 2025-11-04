"""
Configuration management
"""

import json
from pathlib import Path
from typing import Dict, Any

from constants import DEFAULT_DB_SETTINGS


class ConfigManager:
    """Manages application configuration persistence"""
    
    def __init__(self):
        self.install_dir = Path.home() / "OpenChamp"
        self.config_file = Path.home() / ".openchamp_admin_config.json"
        self.db_settings = DEFAULT_DB_SETTINGS.copy()
        self.load()
    
    def load(self):
        """Load configuration from file"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.install_dir = Path(config.get('install_dir', self.install_dir))
                    # Load database settings
                    db_settings = config.get('db_settings', {})
                    self.db_settings.update(db_settings)
            except Exception as e:
                print(f"Error loading config: {e}")
    
    def save(self):
        """Save configuration to file"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump({
                    'install_dir': str(self.install_dir),
                    'db_settings': self.db_settings
                }, f, indent=2)
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def update_install_dir(self, new_path: str):
        """Update installation directory"""
        self.install_dir = Path(new_path)
        self.save()
    
    def update_db_settings(self, settings: Dict[str, Any]):
        """Update database settings"""
        self.db_settings.update(settings)
        self.save()
    
    def get_db_setting(self, key: str, default: Any = None) -> Any:
        """Get a specific database setting"""
        return self.db_settings.get(key, default)
