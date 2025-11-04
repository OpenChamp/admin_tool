"""
Container management for the OpenChamp Admin Tool
Handles Podman container operations and statistics
"""

import subprocess
import json
import os
from typing import Dict, List, Optional

from command_executor import CommandExecutor
from constants import SUBPROCESS_TIMEOUT


class ContainerManager:
    """Manages container operations using Podman"""
    
    def __init__(self, db_settings: Dict[str, str]):
        self.db_settings = db_settings
    
    def update_db_settings(self, settings: Dict[str, str]):
        """Update database settings"""
        self.db_settings = settings
    
    def get_containers(self) -> List[Dict[str, str]]:
        """Get list of Podman containers"""
        try:
            success, output = CommandExecutor.run_podman_command(
                ['ps', '--format', 'json'],
                timeout=SUBPROCESS_TIMEOUT
            )
            if success and output:
                return json.loads(output)
            return []
        except json.JSONDecodeError:
            return []
        except Exception:
            return []
    
    def get_container_stats(self, container_id: str) -> Optional[Dict[str, str]]:
        """Get CPU and memory stats for a container"""
        try:
            success, output = CommandExecutor.run_podman_command(
                ['stats', '--no-stream', '--format', 'json', container_id],
                timeout=SUBPROCESS_TIMEOUT
            )
            if success and output:
                stats = json.loads(output)
                return stats[0] if stats else None
            return None
        except (json.JSONDecodeError, IndexError):
            return None
        except Exception:
            return None
    
    def start_database_container(self) -> tuple[bool, str]:
        """Start the database container"""
        try:
            container_name = self.db_settings['container_name']
            
            # Check if container exists
            success, output = CommandExecutor.run_podman_command(
                ['ps', '-a', '--format', 'json', '--filter', f'name={container_name}'],
                timeout=SUBPROCESS_TIMEOUT
            )
            
            if success and output:
                try:
                    containers = json.loads(output)
                except json.JSONDecodeError:
                    containers = []
                
                if containers:
                    container = containers[0]
                    container_id = container.get('Id', '')
                    state = container.get('State', '').lower()
                    
                    if state == 'running':
                        return True, "Database container already running"
                    
                    success, message = CommandExecutor.run_podman_command(
                        ['start', container_id],
                        timeout=SUBPROCESS_TIMEOUT
                    )
                    return success, "Database container started" if success else f"Failed to start: {message}"
            
            # Create new container
            return self._create_database_container()
            
        except Exception as e:
            return False, f"Error starting database: {str(e)[:100]}"
    
    def _create_database_container(self) -> tuple[bool, str]:
        """Create a new database container"""
        try:
            container_name = self.db_settings['container_name']
            image_tag = (self.db_settings['custom_image_tag'] 
                        if self.db_settings['custom_image'] 
                        else 'postgres:latest')
            
            run_args = [
                'run',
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
            
            success, message = CommandExecutor.run_podman_command(
                run_args,
                timeout=SUBPROCESS_TIMEOUT
            )
            
            if success:
                return True, "Database container created and started"
            return False, f"Failed to create container: {message}"
            
        except Exception as e:
            return False, f"Error creating container: {str(e)[:100]}"
    
    def stop_database_container(self) -> tuple[bool, str]:
        """Stop the database container"""
        try:
            container_name = self.db_settings['container_name']
            success, message = CommandExecutor.run_podman_command(
                ['stop', container_name],
                timeout=SUBPROCESS_TIMEOUT
            )
            
            if success:
                return True, "Database container stopped"
            return False, f"Failed to stop database: {message}"
            
        except Exception as e:
            return False, f"Error stopping database: {str(e)[:100]}"
    
    def pull_image(self, image: str, timeout: int = 240) -> tuple[bool, str]:
        """Pull a container image"""
        try:
            success, message = CommandExecutor.run_podman_command(
                ['pull', image],
                timeout=timeout
            )
            
            if success:
                return True, f"✓ {image} updated"
            return False, f"⚠ Image pull failed: {message}"
            
        except Exception as e:
            return False, f"⚠ Error pulling image: {str(e)[:100]}"
    
    def build_image(self, build_dir: str, tag: str, timeout: int = 240) -> tuple[bool, str]:
        """Build a container image"""
        try:
            success, message = CommandExecutor.run_command(
                ['podman', 'build', '-t', tag, '.'],
                timeout=timeout,
                cwd=build_dir
            )
            
            if success:
                return True, f"✓ {tag} built"
            return False, f"⚠ Build failed: {message}"
            
        except Exception as e:
            return False, f"⚠ Error building image: {str(e)[:100]}"