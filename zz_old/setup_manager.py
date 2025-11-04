"""
Setup management for the OpenChamp Admin Tool
Handles first-time setup and repository management
"""

from pathlib import Path
from typing import Tuple

from command_executor import CommandExecutor
from build_manager import BuildManager
from constants import GIT_TIMEOUT


class SetupManager:
    """Manages first-time setup and repository operations"""
    
    def __init__(self, install_dir: Path, build_manager: BuildManager):
        self.install_dir = install_dir
        self.build_manager = build_manager
    
    def update_install_dir(self, new_path: Path):
        """Update installation directory"""
        self.install_dir = new_path
        self.build_manager.update_install_dir(new_path)
    
    def first_time_setup(self, progress_queue=None) -> Tuple[bool, str]:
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
            success, msg = self.build_manager.download_and_extract_godot(progress_queue=progress_queue)
            if not success:
                send_message(f"⚠ {msg}\n")
            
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
                success, message = CommandExecutor.run_command(
                    ['git', 'clone', f'https://github.com/openchamp/{repo_name}', str(repo_dir)],
                    timeout=GIT_TIMEOUT
                )
                
                if success:
                    send_message(f"✓ Cloned {repo_name} repository\n")
                else:
                    send_message(f"⚠ Failed to clone {repo_name}: {message[:100]}\n")
                    
            except Exception as e:
                send_message(f"⚠ Error cloning {repo_name}: {str(e)[:100]}\n")
        else:
            send_message(f"✓ {repo_name} already exists\n")
            try:
                send_message(f"  → Updating {repo_name}...\n")
                success, message = CommandExecutor.run_git_command(
                    ['pull'],
                    str(repo_dir),
                    timeout=GIT_TIMEOUT
                )
                
                if success:
                    send_message(f"✓ Updated {repo_name} repository\n")
                else:
                    send_message(f"⚠ Failed to update {repo_name}: {message[:100]}\n")
                    
            except Exception as e:
                send_message(f"⚠ Error updating {repo_name}: {str(e)[:100]}\n")