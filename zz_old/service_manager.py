"""
Simplified Service Manager for OpenChamp Admin Tool
Orchestrates container management, build operations, and process execution
"""

import subprocess
import os
import sys
import queue
import psutil
from pathlib import Path
from typing import Dict, Optional, Tuple

from config import ConfigManager
from container_manager import ContainerManager
from build_manager import BuildManager
from setup_manager import SetupManager
from constants import MM_SERVER_BUILD_NAME


class ServiceManager:
    """Simplified service manager that delegates to specialized managers"""
    
    def __init__(self):
        self.config = ConfigManager()
        self.install_dir = self.config.install_dir
        self.db_settings = self.config.db_settings
        
        # Initialize specialized managers
        self.container_manager = ContainerManager(self.db_settings)
        self.build_manager = BuildManager(self.install_dir, self.container_manager)
        self.setup_manager = SetupManager(self.install_dir, self.build_manager)
        
        # Process management
        self.processes: Dict[str, subprocess.Popen] = {}
        self.process_output_queues: Dict[str, queue.Queue] = {}
    
    def update_install_dir(self, new_path: str):
        """Update installation directory across all managers"""
        self.config.update_install_dir(new_path)
        self.install_dir = Path(new_path)
        
        self.build_manager.update_install_dir(self.install_dir)
        self.setup_manager.update_install_dir(self.install_dir)
    
    def update_db_settings(self, settings: Dict[str, str]):
        """Update database settings across managers"""
        self.config.update_db_settings(settings)
        self.db_settings = self.config.db_settings
        self.container_manager.update_db_settings(self.db_settings)
    
    # ======================== Setup & Installation ========================
    
    def first_time_setup(self, progress_queue=None) -> Tuple[bool, str]:
        """Delegate to SetupManager"""
        success, message = self.setup_manager.first_time_setup(progress_queue)
        if success:
            self.config.save()
        return success, message
    
    def download_and_extract_godot(self, progress_queue=None) -> Tuple[bool, str]:
        """Delegate to BuildManager"""
        return self.build_manager.download_and_extract_godot(progress_queue)
    
    # ======================== Container Management ========================
    
    def get_podman_containers(self):
        """Delegate to ContainerManager"""
        return self.container_manager.get_containers()
    
    def get_container_stats(self, container_id: str):
        """Delegate to ContainerManager"""
        return self.container_manager.get_container_stats(container_id)
    
    def start_database_container(self) -> Tuple[bool, str]:
        """Delegate to ContainerManager"""
        return self.container_manager.start_database_container()
    
    def stop_database_container(self) -> Tuple[bool, str]:
        """Delegate to ContainerManager"""
        return self.container_manager.stop_database_container()
    
    # ======================== Matchmaking Server ========================
    
    def start_matchmaking_server(self) -> Tuple[bool, str]:
        """Start the matchmaking server binary"""
        try:
            server_binary = self.install_dir / "openchampps" / "server"
            if sys.platform == "win32":
                server_binary = server_binary.with_suffix('.exe')
            
            if not server_binary.exists():
                return False, f"Matchmaking server binary not found. Run 'Pull Latest' first."
            
            self.process_output_queues['matchmaking'] = queue.Queue()
            
            self.processes['matchmaking'] = subprocess.Popen(
                [str(server_binary)],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=str(self.install_dir / "openchampps"),
                env={
                    **os.environ,
                    "DB_HOST": self.db_settings['database_host'],
                    "DB_PORT": self.db_settings['database_port'],
                    "DB_USER": self.db_settings['database_user'],
                    "DB_PASSWORD": self.db_settings['database_password'],
                    "DB_NAME": self.db_settings['database_name'],
                }
            )
            return True, "Matchmaking server started"
            
        except Exception as e:
            return False, str(e)
    
    def read_matchmaking_output(self):
        """Read output from matchmaking process"""
        if 'matchmaking' not in self.processes:
            return
        
        proc = self.processes['matchmaking']
        output_queue = self.process_output_queues.get('matchmaking')
        
        if not output_queue or not proc.stdout:
            return
        
        try:
            while proc.poll() is None:
                line = proc.stdout.readline()
                if line:
                    output_queue.put(('output', line.rstrip()))
            
            remaining = proc.stdout.read()
            if remaining:
                for line in remaining.split('\n'):
                    if line.strip():
                        output_queue.put(('output', line.rstrip()))
            
            output_queue.put(('end', None))
        except Exception as e:
            output_queue.put(('error', str(e)))
            output_queue.put(('end', None))
    
    def stop_matchmaking_server(self) -> Tuple[bool, str]:
        """Stop the matchmaking server"""
        try:
            if 'matchmaking' in self.processes:
                proc = self.processes['matchmaking']
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                del self.processes['matchmaking']
                
                if 'matchmaking' in self.process_output_queues:
                    del self.process_output_queues['matchmaking']
                
                return True, "Matchmaking server stopped"
            return False, "Matchmaking server not running"
            
        except Exception as e:
            return False, str(e)
    
    def get_matchmaking_process_info(self) -> Optional[Dict]:
        """Get info about matchmaking process"""
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    if 'matchmaking' in ' '.join(proc.info['cmdline'] or []).lower():
                        with proc.oneshot():
                            return {
                                'pid': proc.pid,
                                'name': proc.name(),
                                'cpu_percent': proc.cpu_percent(interval=0.1),
                                'memory_mb': proc.memory_info().rss / 1024 / 1024,
                                'status': proc.status()
                            }
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            return None
            
        except Exception:
            return None
    
    # ======================== Build Operations ========================
    
    def pull_latest_versions(self, progress_queue=None) -> Tuple[bool, str]:
        """Delegate to BuildManager"""
        return self.build_manager.pull_latest_versions(progress_queue)