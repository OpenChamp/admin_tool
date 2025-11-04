"""
Service Manager for OpenChamp Admin Tool
Handles container management, binary execution, and build operations
"""

import subprocess
import json
import os
import sys
import queue
import shutil
import zipfile
import urllib.request
import platform
import psutil
from pathlib import Path
from typing import Dict, List, Optional

from config import ConfigManager
from constants import GODOT_VERSION, MM_SERVER_BUILD_NAME, SUBPROCESS_TIMEOUT, GIT_TIMEOUT, GODOT_TIMEOUT, DOWNLOAD_TIMEOUT, BUILD_TIMEOUT, LARGE_BUILD_TIMEOUT


class ServiceManager:
    """Manages service operations (containers, processes, builds, etc.)"""
    
    def __init__(self):
        self.config = ConfigManager()
        self.install_dir = self.config.install_dir
        self.db_settings = self.config.db_settings
        self.processes: Dict[str, subprocess.Popen] = {}
        self.process_output_queues: Dict[str, queue.Queue] = {}
    
    def update_install_dir(self, new_path: str):
        """Update installation directory"""
        self.config.update_install_dir(new_path)
        self.install_dir = self.config.install_dir
    
    def update_db_settings(self, settings: Dict):
        """Update database settings"""
        self.config.update_db_settings(settings)
        self.db_settings = self.config.db_settings
    
    # ======================== Setup & Installation ========================
    
    def first_time_setup(self, progress_queue: Optional[queue.Queue] = None) -> tuple[bool, str]:
        """Perform first-time setup: create install folder and clone repositories"""
        def send_message(msg: str):
            if progress_queue:
                progress_queue.put(('message', msg))
        
        try:
            send_message(f"Setting up installation directory...\n")
            
            if not self.install_dir.exists():
                self.install_dir.mkdir(parents=True, exist_ok=True)
                send_message(f"✓ Created install directory: {self.install_dir}\n")
            else:
                send_message(f"✓ Install directory exists: {self.install_dir}\n")
            
            # Clone openchampps repository
            send_message(f"\nCloning openchampps repository...\n")
            self._clone_or_update_repo('openchampps', send_message)
            
            # Clone openchamppc repository
            send_message(f"\nCloning openchamppc repository...\n")
            self._clone_or_update_repo('openchamppc', send_message)
            
            # Download and extract Godot
            send_message(f"\nSetting up Godot Engine...\n")
            self.download_and_extract_godot(progress_queue=progress_queue)
            
            # Save the config
            send_message(f"\nFinalizing setup...\n")
            self.config.save()
            send_message("✓ Configuration saved\n")
            send_message(f"\n✓ Setup complete!")
            return True, "Setup completed successfully"
        except Exception as e:
            error_msg = f"First-time setup failed: {str(e)}"
            send_message(f"\n✗ {error_msg}")
            return False, error_msg
    
    def _clone_or_update_repo(self, repo_name: str, send_message):
        """Clone a repository or update if it exists"""
        repo_dir = self.install_dir / repo_name
        
        if not repo_dir.exists():
            try:
                send_message(f"  → Downloading {repo_name}...\n")
                result = subprocess.run(
                    ['git', 'clone', f'https://github.com/openchamp/{repo_name}', str(repo_dir)],
                    capture_output=True,
                    text=True,
                    timeout=GIT_TIMEOUT
                )
                if result.returncode == 0:
                    send_message(f"✓ Cloned {repo_name} repository\n")
                else:
                    send_message(f"⚠ Failed to clone {repo_name}: {result.stderr[:100]}\n")
            except Exception as e:
                send_message(f"⚠ Error cloning {repo_name}: {str(e)[:100]}\n")
        else:
            send_message(f"✓ {repo_name} already exists\n")
            try:
                send_message(f"  → Updating {repo_name}...\n")
                result = subprocess.run(
                    ['git', 'pull'],
                    capture_output=True,
                    text=True,
                    timeout=GIT_TIMEOUT,
                    cwd=str(repo_dir)
                )
                if result.returncode == 0:
                    send_message(f"✓ Updated {repo_name} repository\n")
                else:
                    send_message(f"⚠ Failed to update {repo_name}: {result.stderr[:100]}\n")
            except Exception as e:
                send_message(f"⚠ Error updating {repo_name}: {str(e)[:100]}\n")
    
    def download_and_extract_godot(self, progress_queue: Optional[queue.Queue] = None) -> tuple[bool, str]:
        """Download Godot 4.5.1 and extract it"""
        def send_message(msg: str):
            if progress_queue:
                progress_queue.put(('message', msg))
        
        try:
            godot_dir = self.install_dir / "godot"
            if godot_dir.exists():
                send_message("✓ Godot directory already exists\n")
                return True, "Godot already installed"
            
            send_message("\nDownloading Godot 4.5.1...\n")
            send_message("  → This may take a few minutes...\n")
            
            system = platform.system()
            if system == "Windows":
                godot_filename = f"Godot_v{GODOT_VERSION}-stable_win64.exe.zip"
            elif system == "Darwin":
                godot_filename = f"Godot_v{GODOT_VERSION}-stable_macos.universal.zip"
            elif system == "Linux":
                godot_filename = f"Godot_v{GODOT_VERSION}-stable_linux.x86_64.zip"
            else:
                return False, f"Unsupported OS: {system}"
            
            url = f"https://github.com/godotengine/godot-builds/releases/download/{GODOT_VERSION}-stable/{godot_filename}"
            zip_path = self.install_dir / godot_filename
            
            send_message(f"  → Downloading for {system}...\n")
            
            def download_progress(block_num, block_size, total_size):
                downloaded = block_num * block_size
                if total_size > 0 and downloaded % (block_size * 10) == 0:
                    percent = min(100, (downloaded / total_size) * 100)
                    send_message(f"    {percent:.0f}%\n")
            
            try:
                urllib.request.urlretrieve(url, str(zip_path), download_progress)
                send_message("✓ Download complete\n")
            except Exception as e:
                return False, f"Failed to download Godot: {str(e)}"
            
            send_message("  → Extracting Godot...\n")
            godot_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(str(zip_path), 'r') as zip_ref:
                zip_ref.extractall(str(godot_dir))
            send_message("✓ Extraction complete\n")
            
            # Cleanup
            if zip_path.exists():
                zip_path.unlink()
            
            send_message("✓ Godot 4.5.1 installed successfully\n")
            return True, "Godot installed successfully"
        
        except Exception as e:
            send_message(f"\n✗ Failed to download Godot: {str(e)}")
            return False, str(e)
    
    # ======================== Container Management ========================
    
    def get_podman_containers(self) -> List[Dict]:
        """Get list of Podman containers"""
        try:
            result = subprocess.run(
                ['podman', 'ps', '--format', 'json'],
                capture_output=True,
                text=True,
                timeout=SUBPROCESS_TIMEOUT
            )
            return json.loads(result.stdout) if result.returncode == 0 and result.stdout else []
        except Exception as e:
            return []
    
    def get_container_stats(self, container_id: str) -> Optional[Dict]:
        """Get CPU and memory stats for a container"""
        try:
            result = subprocess.run(
                ['podman', 'stats', '--no-stream', '--format', 'json', container_id],
                capture_output=True,
                text=True,
                timeout=SUBPROCESS_TIMEOUT
            )
            if result.returncode == 0:
                stats = json.loads(result.stdout)
                return stats[0] if stats else None
            return None
        except Exception as e:
            return None
    
    def start_database_container(self) -> tuple[bool, str]:
        """Start the database container"""
        try:
            container_name = self.db_settings['container_name']
            
            # Check if container exists
            check_result = subprocess.run(
                ['podman', 'ps', '-a', '--format', 'json', '--filter', f'name={container_name}'],
                capture_output=True,
                text=True,
                timeout=SUBPROCESS_TIMEOUT
            )
            
            if check_result.returncode == 0:
                containers = json.loads(check_result.stdout) if check_result.stdout else []
                
                if containers:
                    container = containers[0]
                    container_id = container.get('Id', '')
                    state = container.get('State', '').lower()
                    
                    if state == 'running':
                        return True, "Database container already running"
                    
                    start_result = subprocess.run(
                        ['podman', 'start', container_id],
                        capture_output=True,
                        text=True,
                        timeout=SUBPROCESS_TIMEOUT
                    )
                    if start_result.returncode == 0:
                        return True, "Database container started"
                    return False, start_result.stderr or "Failed to start database container"
            
            # Create new container
            image_tag = self.db_settings['custom_image_tag'] if self.db_settings['custom_image'] else 'postgres:latest'
            
            run_args = [
                'podman', 'run',
                '--name', container_name,
                '-e', f"POSTGRES_DB={self.db_settings['database_name']}",
                '-e', f"POSTGRES_USER={self.db_settings['database_user']}",
                '-e', f"POSTGRES_PASSWORD={self.db_settings['database_password']}",
                '-p', f"{self.db_settings['database_port']}:5432",
                '-d'
            ]
            
            if self.db_settings['persistent_database']:
                run_args.extend(['-v', f'{container_name}-data:/var/lib/postgresql'])
            
            run_args.append(image_tag)
            
            result = subprocess.run(run_args, capture_output=True, text=True, timeout=SUBPROCESS_TIMEOUT)
            if result.returncode == 0:
                return True, "Database container created and started"
            return False, result.stderr or "Failed to create database container"
        except Exception as e:
            return False, str(e)
    
    def stop_database_container(self) -> tuple[bool, str]:
        """Stop the database container"""
        try:
            result = subprocess.run(
                ['podman', 'stop', self.db_settings['container_name']],
                capture_output=True,
                text=True,
                timeout=SUBPROCESS_TIMEOUT
            )
            if result.returncode == 0:
                return True, "Database container stopped"
            return False, result.stderr or "Failed to stop database"
        except Exception as e:
            return False, str(e)
    
    # ======================== Matchmaking Server ========================
    
    def start_matchmaking_server(self) -> tuple[bool, str]:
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
    
    def stop_matchmaking_server(self) -> tuple[bool, str]:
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
                    if MM_SERVER_BUILD_NAME in ' '.join(proc.info['cmdline'] or []).lower():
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
        except Exception as e:
            return None
    
    # ======================== Build Operations ========================
    
    def pull_latest_versions(self, progress_queue: Optional[queue.Queue] = None) -> tuple[bool, str]:
        """Pull latest versions and build all components"""
        def send_message(msg: str):
            if progress_queue:
                progress_queue.put(('update', msg))
        
        try:
            messages = []
            
            # Git pull
            send_message("Pulling latest repositories...\n")
            for repo in ['openchampps', 'openchamppc']:
                success, msg = self._git_pull(repo)
                messages.append(msg)
                send_message(f"  {msg}\n")
            
            # Pull images
            send_message("\nUpdating container images...\n")
            success, msg = self._pull_container_image('postgres:latest')
            messages.append(msg)
            send_message(f"  {msg}\n")
            
            # Build Godot
            send_message("\nBuilding game server...\n")
            success, msg = self._build_godot_server()
            messages.append(msg)
            send_message(f"  {msg}\n")
            
            # Move GameServer
            send_message("\nMoving game server binary...\n")
            success, msg = self._move_gameserver_binary()
            messages.append(msg)
            send_message(f"  {msg}\n")
            
            # Build GameServer image
            send_message("\nBuilding GameServer container image...\n")
            success, msg = self._build_container_image('gameserver', 'openchamp/gameserver:latest')
            messages.append(msg)
            send_message(f"  {msg}\n")
            
            # Build MatchMaking binary
            send_message("\nBuilding MatchMaking server binary...\n")
            success, msg = self._build_matchmaking_binary()
            messages.append(msg)
            send_message(f"  {msg}\n")
            
            # Build MatchMaking image
            send_message("\nBuilding MatchMaking container image...\n")
            success, msg = self._build_container_image('openchampps', 'openchamp/matchmaking:latest')
            messages.append(msg)
            send_message(f"  {msg}\n")
            
            send_message("\n✓ All operations complete!")
            return True, "\n".join(messages)
        except Exception as e:
            send_message(f"\n✗ Error: {str(e)}")
            return False, str(e)
    
    def _git_pull(self, repo: str) -> tuple[bool, str]:
        """Pull latest changes for a repository"""
        try:
            repo_dir = self.install_dir / repo
            if not repo_dir.exists():
                return False, f"⚠ {repo} not found"
            
            result = subprocess.run(
                ['git', 'pull'],
                capture_output=True,
                text=True,
                timeout=GIT_TIMEOUT,
                cwd=str(repo_dir)
            )
            if result.returncode == 0:
                return True, f"✓ Pulled {repo}"
            return False, f"⚠ Git pull {repo}: {result.stderr[:100]}"
        except Exception as e:
            return False, f"⚠ {str(e)[:100]}"
    
    def _pull_container_image(self, image: str) -> tuple[bool, str]:
        """Pull a container image"""
        try:
            result = subprocess.run(
                ['podman', 'pull', image],
                capture_output=True,
                text=True,
                timeout=LARGE_BUILD_TIMEOUT
            )
            if result.returncode == 0:
                return True, f"✓ Database image updated"
            return False, f"⚠ Image pull: {result.stderr[:100]}"
        except Exception as e:
            return False, f"⚠ {str(e)[:100]}"
    
    def _build_godot_server(self) -> tuple[bool, str]:
        """Build Godot game server"""
        try:
            godot_dir = self.install_dir / "godot"
            godot_executable = None
            
            for item in godot_dir.iterdir():
                if "godot" in item.name.lower() and (item.suffix == '.exe' or item.is_file()):
                    godot_executable = item
                    break
            
            if not godot_executable:
                return False, "⚠ Godot executable not found"
            
            openchamppc_dir = self.install_dir / "openchamppc"
            result = subprocess.run(
                [str(godot_executable), '--headless', '--export-release', 'Linux Server', 'builds/server/OpenChamp_DS_Linux.x86_64'],
                capture_output=True,
                text=True,
                timeout=GODOT_TIMEOUT,
                cwd=str(openchamppc_dir)
            )
            
            if result.returncode == 0:
                return True, "✓ Godot game server built"
            return False, f"⚠ Godot build: {result.stderr[:100]}"
        except Exception as e:
            return False, f"⚠ {str(e)[:100]}"
    
    def _move_gameserver_binary(self) -> tuple[bool, str]:
        """Move GameServer binary to gameserver directory"""
        try:
            server_name = "OpenChamp_DS_Linux.x86_64"
            src = self.install_dir / "openchamppc" / "builds" / "server" / server_name
            dst_dir = self.install_dir / "openchampps" / "gameserver"
            
            if not src.exists():
                return False, "⚠ GameServer binary not found"
            if not dst_dir.exists():
                return False, "⚠ GameServer directory not found"
            
            shutil.move(str(src), str(dst_dir / server_name))
            return True, "✓ GameServer binary moved"
        except Exception as e:
            return False, f"⚠ {str(e)[:100]}"
    
    def _build_container_image(self, subdir: str, tag: str) -> tuple[bool, str]:
        """Build a container image"""
        try:
            image_dir = self.install_dir / ("openchampps" if subdir == "openchampps" else f"openchampps/{subdir}")
            if not image_dir.exists():
                return False, f"⚠ {subdir} directory not found"
            
            result = subprocess.run(
                ['podman', 'build', '-t', tag, '.'],
                capture_output=True,
                text=True,
                timeout=LARGE_BUILD_TIMEOUT,
                cwd=str(image_dir)
            )
            
            if result.returncode == 0:
                return True, f"✓ {tag} built"
            return False, f"⚠ Build failed: {result.stderr[:100]}"
        except Exception as e:
            return False, f"⚠ {str(e)[:100]}"
    
    def _build_matchmaking_binary(self) -> tuple[bool, str]:
        """Build MatchMaking binary"""
        try:
            openchampps_dir = self.install_dir / "openchampps"
            
            # Build Windows binary
            subprocess.run(
                ['go', 'build', '-o', MM_SERVER_BUILD_NAME, 'main.go'],
                capture_output=True,
                text=True,
                timeout=BUILD_TIMEOUT,
                cwd=str(openchampps_dir)
            )
            
            # Build Linux binary
            env = os.environ.copy()
            env['GOOS'] = 'linux'
            env['GOARCH'] = 'amd64'
            
            result = subprocess.run(
                ['go', 'build', '-o', 'server', 'main.go'],
                capture_output=True,
                text=True,
                timeout=BUILD_TIMEOUT,
                cwd=str(openchampps_dir),
                env=env
            )
            
            if result.returncode == 0:
                return True, "✓ MatchMaking binary built"
            return False, f"⚠ Build failed: {result.stderr[:100]}"
        except Exception as e:
            return False, f"⚠ {str(e)[:100]}"
