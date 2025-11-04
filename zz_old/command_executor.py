"""
Command execution utilities for the OpenChamp Admin Tool
Provides standardized command execution with consistent error handling
"""

import subprocess
from typing import Tuple, Optional, List, Dict


class CommandExecutor:
    """Handles subprocess command execution with standardized patterns"""
    
    @staticmethod
    def run_command(
        command: List[str],
        timeout: int,
        cwd: Optional[str] = None,
        env: Optional[Dict[str, str]] = None,
        capture_output: bool = True
    ) -> Tuple[bool, str]:
        """
        Execute a command with standardized error handling
        
        Args:
            command: Command and arguments as list
            timeout: Timeout in seconds
            cwd: Working directory
            env: Environment variables
            capture_output: Whether to capture stdout/stderr
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            result = subprocess.run(
                command,
                capture_output=capture_output,
                text=True,
                timeout=timeout,
                cwd=cwd,
                env=env
            )
            
            if result.returncode == 0:
                return True, result.stdout.strip() if result.stdout else "Command completed successfully"
            else:
                error_msg = result.stderr.strip() if result.stderr else f"Command failed with code {result.returncode}"
                return False, error_msg[:200]  # Limit error message length
                
        except subprocess.TimeoutExpired:
            return False, f"Command timed out after {timeout} seconds"
        except FileNotFoundError:
            return False, f"Command not found: {command[0]}"
        except Exception as e:
            return False, f"Execution error: {str(e)[:100]}"
    
    @staticmethod
    def run_git_command(
        args: List[str],
        repo_path: str,
        timeout: int = 60
    ) -> Tuple[bool, str]:
        """Execute a git command in a repository"""
        command = ['git'] + args
        return CommandExecutor.run_command(
            command=command,
            timeout=timeout,
            cwd=repo_path
        )
    
    @staticmethod
    def run_podman_command(
        args: List[str],
        timeout: int = 10
    ) -> Tuple[bool, str]:
        """Execute a podman command"""
        command = ['podman'] + args
        return CommandExecutor.run_command(
            command=command,
            timeout=timeout
        )
    
    @staticmethod
    def run_go_build(
        output_name: str,
        source_file: str = "main.go",
        cwd: Optional[str] = None,
        env: Optional[Dict[str, str]] = None,
        timeout: int = 180
    ) -> Tuple[bool, str]:
        """Execute a Go build command"""
        command = ['go', 'build', '-o', output_name, source_file]
        return CommandExecutor.run_command(
            command=command,
            timeout=timeout,
            cwd=cwd,
            env=env
        )