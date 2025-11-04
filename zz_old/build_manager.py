"""
Build management for the OpenChamp Admin Tool
Handles Godot builds, Go compilation, and container image building
"""

import os
import shutil
import zipfile
import urllib.request
import platform
from pathlib import Path
from typing import Optional, Tuple

from command_executor import CommandExecutor
from container_manager import ContainerManager
from constants import (
    GODOT_VERSION, MM_SERVER_BUILD_NAME, 
    GIT_TIMEOUT, GODOT_TIMEOUT, BUILD_TIMEOUT, LARGE_BUILD_TIMEOUT
)


class BuildManager:
    """Manages build operations for OpenChamp components"""
    
    def __init__(self, install_dir: Path, container_manager: ContainerManager):
        self.install_dir = install_dir
        self.container_manager = container_manager
    
    def update_install_dir(self, new_path: Path):
        """Update installation directory"""
        self.install_dir = new_path
    
    def download_and_extract_godot(self, progress_queue=None) -> Tuple[bool, str]:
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
            filename_map = {
                "Windows": f"Godot_v{GODOT_VERSION}-stable_win64.exe.zip",
                "Darwin": f"Godot_v{GODOT_VERSION}-stable_macos.universal.zip", 
                "Linux": f"Godot_v{GODOT_VERSION}-stable_linux.x86_64.zip"
            }
            
            if system not in filename_map:
                return False, f"Unsupported OS: {system}"
            
            godot_filename = filename_map[system]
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
    
    def git_pull(self, repo: str) -> Tuple[bool, str]:
        """Pull latest changes for a repository"""
        try:
            repo_dir = self.install_dir / repo
            if not repo_dir.exists():
                return False, f"⚠ {repo} not found"
            
            success, message = CommandExecutor.run_git_command(
                ['pull'],
                str(repo_dir),
                timeout=GIT_TIMEOUT
            )
            
            if success:
                return True, f"✓ Pulled {repo}"
            return False, f"⚠ Git pull {repo}: {message}"
            
        except Exception as e:
            return False, f"⚠ {str(e)[:100]}"
    
    def build_godot_server(self) -> Tuple[bool, str]:
        """Build Godot game server"""
        try:
            godot_dir = self.install_dir / "godot"
            godot_executable = self._find_godot_executable(godot_dir)
            
            if not godot_executable:
                return False, "⚠ Godot executable not found"
            
            openchamppc_dir = self.install_dir / "openchamppc"
            success, message = CommandExecutor.run_command(
                [str(godot_executable), '--headless', '--export-release', 'Linux Server', 'builds/server/OpenChamp_DS_Linux.x86_64'],
                timeout=GODOT_TIMEOUT,
                cwd=str(openchamppc_dir)
            )
            
            if success:
                return True, "✓ Godot game server built"
            return False, f"⚠ Godot build: {message}"
            
        except Exception as e:
            return False, f"⚠ {str(e)[:100]}"
    
    def _find_godot_executable(self, godot_dir: Path) -> Optional[Path]:
        """Find the Godot executable in the godot directory"""
        for item in godot_dir.iterdir():
            if "godot" in item.name.lower() and (item.suffix == '.exe' or item.is_file()):
                return item
        return None
    
    def move_gameserver_binary(self) -> Tuple[bool, str]:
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
    
    def build_matchmaking_binary(self) -> Tuple[bool, str]:
        """Build MatchMaking binary"""
        try:
            openchampps_dir = self.install_dir / "openchampps"
            
            # Build Windows binary
            success, _ = CommandExecutor.run_go_build(
                MM_SERVER_BUILD_NAME,
                "main.go",
                str(openchampps_dir),
                timeout=BUILD_TIMEOUT
            )
            
            # Build Linux binary
            env = os.environ.copy()
            env['GOOS'] = 'linux'
            env['GOARCH'] = 'amd64'
            
            success, message = CommandExecutor.run_go_build(
                'server',
                'main.go',
                str(openchampps_dir),
                env=env,
                timeout=BUILD_TIMEOUT
            )
            
            if success:
                return True, "✓ MatchMaking binary built"
            return False, f"⚠ Build failed: {message}"
            
        except Exception as e:
            return False, f"⚠ {str(e)[:100]}"
    
    def pull_latest_versions(self, progress_queue=None) -> Tuple[bool, str]:
        """Pull latest versions and build all components"""
        def send_message(msg: str):
            if progress_queue:
                progress_queue.put(('update', msg))
        
        try:
            messages = []
            
            # Git pull
            send_message("Pulling latest repositories...\n")
            for repo in ['openchampps', 'openchamppc']:
                success, msg = self.git_pull(repo)
                messages.append(msg)
                send_message(f"  {msg}\n")
            
            # Pull images
            send_message("\nUpdating container images...\n")
            success, msg = self.container_manager.pull_image('postgres:latest', LARGE_BUILD_TIMEOUT)
            messages.append(msg)
            send_message(f"  {msg}\n")
            
            # Build Godot
            send_message("\nBuilding game server...\n")
            success, msg = self.build_godot_server()
            messages.append(msg)
            send_message(f"  {msg}\n")
            
            # Move GameServer
            send_message("\nMoving game server binary...\n")
            success, msg = self.move_gameserver_binary()
            messages.append(msg)
            send_message(f"  {msg}\n")
            
            # Build GameServer image
            send_message("\nBuilding GameServer container image...\n")
            success, msg = self.container_manager.build_image(
                str(self.install_dir / "openchampps" / "gameserver"),
                'openchamp/gameserver:latest',
                LARGE_BUILD_TIMEOUT
            )
            messages.append(msg)
            send_message(f"  {msg}\n")
            
            # Build MatchMaking binary
            send_message("\nBuilding MatchMaking server binary...\n")
            success, msg = self.build_matchmaking_binary()
            messages.append(msg)
            send_message(f"  {msg}\n")
            
            # Build MatchMaking image
            send_message("\nBuilding MatchMaking container image...\n")
            success, msg = self.container_manager.build_image(
                str(self.install_dir / "openchampps"),
                'openchamp/matchmaking:latest',
                LARGE_BUILD_TIMEOUT
            )
            messages.append(msg)
            send_message(f"  {msg}\n")
            
            send_message("\n✓ All operations complete!")
            return True, "\n".join(messages)
            
        except Exception as e:
            send_message(f"\n✗ Error: {str(e)}")
            return False, str(e)