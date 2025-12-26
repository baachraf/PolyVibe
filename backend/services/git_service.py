"""
Modular Git service for handling all Git operations.
Separates business logic from route definitions for better maintainability.
"""

import os
import subprocess
import json
from typing import Dict, List, Optional, Any
from pathlib import Path


class GitService:
    """Service class for Git operations with proper error handling and validation."""

    def __init__(self, project_root: str):
        self.project_root = Path(project_root).resolve()
        self._validate_project_root()

    def _validate_project_root(self) -> None:
        """Validate that project root exists and is a directory."""
        if not self.project_root.exists():
            raise ValueError(f"Project root does not exist: {self.project_root}")
        if not self.project_root.is_dir():
            raise ValueError(f"Project root is not a directory: {self.project_root}")

    def _run_git_command(self, args: List[str], capture_output: bool = True) -> Dict[str, Any]:
        """
        Execute Git command with proper error handling.

        Args:
            args: Git command arguments
            capture_output: Whether to capture and return output

        Returns:
            Dictionary with success status, output, and error information
        """
        try:
            full_args = ['git'] + args
            result = subprocess.run(
                full_args,
                cwd=str(self.project_root),
                capture_output=capture_output,
                text=True,
                timeout=30  # 30 second timeout
            )

            return {
                'success': result.returncode == 0,
                'stdout': result.stdout.strip() if capture_output else '',
                'stderr': result.stderr.strip(),
                'returncode': result.returncode
            }
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'stdout': '',
                'stderr': 'Git command timed out after 30 seconds',
                'returncode': -1
            }
        except Exception as e:
            return {
                'success': False,
                'stdout': '',
                'stderr': f'Git command failed: {str(e)}',
                'returncode': -1
            }

    def is_repo(self) -> Dict[str, Any]:
        """Check if directory is a Git repository."""
        result = self._run_git_command(['rev-parse', '--git-dir'])
        return {
            'is_repo': result['success'],
            'git_dir': result['stdout'] if result['success'] else None
        }

    def get_status(self) -> Dict[str, Any]:
        """Get detailed Git status with staging information."""
        # Get porcelain status for parsing
        result = self._run_git_command(['status', '--porcelain', '-u'])
        if not result['success']:
            return {'staged': [], 'unstaged': [], 'untracked': [], 'error': result['stderr']}

        staged = []
        unstaged = []
        untracked = []

        for line in result['stdout'].split('\n'):
            if not line.strip():
                continue

            status = line[:2]
            file_path = line[3:].strip()

            # Parse status codes (XY format)
            x_status = status[0]  # Index status
            y_status = status[1]  # Working tree status

            file_info = {
                'path': file_path,
                'status': status,
                'index_status': x_status,
                'worktree_status': y_status
            }

            if x_status != ' ' and x_status != '?':
                staged.append(file_info)
            if y_status != ' ':
                if y_status == '?':
                    untracked.append(file_info)
                else:
                    unstaged.append(file_info)

        return {
            'staged': staged,
            'unstaged': unstaged,
            'untracked': untracked
        }

    def stage_files(self, file_paths: List[str]) -> Dict[str, Any]:
        """Stage specific files for commit."""
        if not file_paths:
            return {'success': True, 'message': 'No files to stage'}

        result = self._run_git_command(['add'] + file_paths)
        return {
            'success': result['success'],
            'message': 'Files staged successfully' if result['success'] else result['stderr']
        }

    def unstage_files(self, file_paths: List[str]) -> Dict[str, Any]:
        """Unstage specific files."""
        if not file_paths:
            return {'success': True, 'message': 'No files to unstage'}

        result = self._run_git_command(['reset'] + file_paths)
        return {
            'success': result['success'],
            'message': 'Files unstaged successfully' if result['success'] else result['stderr']
        }

    def create_commit(self, message: str, allow_empty: bool = False) -> Dict[str, Any]:
        """Create a commit with the given message."""
        if not message.strip():
            return {'success': False, 'error': 'Commit message cannot be empty'}

        args = ['commit', '-m', message]
        if allow_empty:
            args.append('--allow-empty')

        result = self._run_git_command(args)
        return {
            'success': result['success'],
            'commit_hash': self._extract_commit_hash(result['stdout']),
            'message': 'Commit created successfully' if result['success'] else result['stderr']
        }

    def _extract_commit_hash(self, output: str) -> Optional[str]:
        """Extract commit hash from Git command output."""
        for line in output.split('\n'):
            if line.startswith('[') and 'commit' in line:
                # Look for commit hash in branch update messages
                import re
                match = re.search(r'[0-9a-f]{7,}', line)
                if match:
                    return match.group()
        return None

    def get_branches(self) -> Dict[str, Any]:
        """Get list of all branches with current branch highlighted."""
        # Fetch all remotes to get the latest branches
        self._run_git_command(['fetch', '--all', '--prune'])

        # Use %(refname) to get the full ref name for robust parsing
        result = self._run_git_command(['branch', '-a', '--format=%(refname)%00%(objectname)%00%(HEAD)'])
        if not result['success']:
            return {'branches': [], 'current': None, 'error': result['stderr']}

        branches = []
        current_branch = None

        for line in result['stdout'].split('\n'):
            if not line.strip():
                continue

            parts = line.split('\x00')
            if len(parts) >= 3:
                full_refname = parts[0]
                is_current = parts[2] == '*'

                # Skip the HEAD pointer entry if it's not a real branch
                if ' -> ' in full_refname or full_refname.endswith('/HEAD'):
                    continue

                is_remote = full_refname.startswith('refs/remotes/')
                
                # Create a display name
                if full_refname.startswith('refs/heads/'):
                    display_name = full_refname[len('refs/heads/'):]
                elif is_remote:
                    display_name = full_refname[len('refs/remotes/'):]
                else:
                    display_name = full_refname # Should not happen often

                branch_info = {
                    'name': display_name,
                    'is_current': is_current,
                    'is_remote': is_remote,
                    'full_refname': full_refname
                }

                branches.append(branch_info)
                if is_current:
                    current_branch = display_name

        return {
            'branches': branches,
            'current': current_branch
        }

    def switch_branch(self, branch_name: str, create_new: bool = False) -> Dict[str, Any]:
        """Switch to or create a new branch."""
        args = ['switch', branch_name]
        if create_new:
            args.insert(1, '-c')  # -c flag for create

        result = self._run_git_command(args)
        return {
            'success': result['success'],
            'message': f"Switched to branch '{branch_name}'" if result['success'] else result['stderr']
        }

    def get_log(self, limit: int = 50) -> Dict[str, Any]:
        """Get commit history with detailed information."""
        format_str = '%H%n%an%n%ae%n%ad%n%s%n%b|||||'
        result = self._run_git_command([
            'log',
            f'--pretty=format:{format_str}',
            '--date=iso',
            f'-n{limit}'
        ])

        if not result['success']:
            return {'commits': [], 'error': result['stderr']}

        commits = []
        entries = result['stdout'].split('|||||')

        for entry in entries:
            lines = [line.strip() for line in entry.strip().split('\n') if line.strip()]
            if len(lines) >= 5:
                commit = {
                    'hash': lines[0],
                    'author': lines[1],
                    'email': lines[2],
                    'date': lines[3],
                    'message': lines[4],
                    'body': '\n'.join(lines[5:]) if len(lines) > 5 else ''
                }
                commits.append(commit)

        return {'commits': commits}

    def get_diff(self, file_path: Optional[str] = None, staged: bool = False) -> Dict[str, Any]:
        """Get diff for a specific file or all changes."""
        args = ['diff', '--color=never']
        if staged:
            args.append('--staged')

        if file_path:
            args.extend(['--', file_path])

        result = self._run_git_command(args)
        return {
            'success': result['success'],
            'diff': result['stdout'],
            'error': result['stderr'] if not result['success'] else None
        }

    def get_file_content(self, file_path: str, revision: str = 'HEAD') -> Dict[str, Any]:
        """Get file content at specific revision."""
        result = self._run_git_command(['show', f'{revision}:{file_path}'])
        return {
            'success': result['success'],
            'content': result['stdout'],
            'error': result['stderr'] if not result['success'] else None
        }

    # NEW METHODS TO ADDRESS MISSING FUNCTIONALITY

    def init_repo(self) -> Dict[str, Any]:
        """Initialize a new Git repository."""
        # Check if already a repository
        if self.is_repo()['is_repo']:
            return {
                'success': False,
                'error': 'Directory is already a Git repository'
            }
        
        result = self._run_git_command(['init'])
        return {
            'success': result['success'],
            'message': 'Repository initialized successfully' if result['success'] else result['stderr']
        }

    def delete_branch(self, branch_name: str, force: bool = False) -> Dict[str, Any]:
        """Delete a branch."""
        if not branch_name or branch_name.strip() == '':
            return {'success': False, 'error': 'Branch name cannot be empty'}
        
        # Prevent deletion of current branch
        current_branch_info = self.get_branches()
        if current_branch_info.get('current') == branch_name:
            return {'success': False, 'error': 'Cannot delete the current branch'}

        args = ['branch', '-d']
        if force:
            args = ['branch', '-D']
        
        args.append(branch_name)
        
        result = self._run_git_command(args)
        return {
            'success': result['success'],
            'message': f"Branch '{branch_name}' deleted successfully" if result['success'] else result['stderr']
        }

    def fetch_remote(self, remote: str = 'origin') -> Dict[str, Any]:
        """Fetch updates from a remote repository."""
        # Check if remote exists
        result = self._run_git_command(['remote', 'get-url', remote])
        if not result['success']:
            return {
                'success': False,
                'error': f"Remote '{remote}' does not exist"
            }
        
        result = self._run_git_command(['fetch', remote])
        return {
            'success': result['success'],
            'message': f"Fetched from remote '{remote}'" if result['success'] else result['stderr']
        }

    def push(self, remote: str = 'origin', branch: str = None) -> Dict[str, Any]:
        """Push changes to a remote repository."""
        # Check if remote exists
        result = self._run_git_command(['remote', 'get-url', remote])
        if not result['success']:
            return {
                'success': False,
                'error': f"Remote '{remote}' does not exist"
            }
            
        args = ['push', remote]
        if branch:
            args.append(branch)
        else:
            # Push current branch if none specified
            current_branch_info = self.get_branches()
            if current_branch_info.get('current'):
                args.append(current_branch_info['current'])
            else:
                return {'success': False, 'error': 'No current branch found'}

        result = self._run_git_command(args)
        return {
            'success': result['success'],
            'message': f"Pushed to remote '{remote}'" if result['success'] else result['stderr']
        }

    def checkout_commit(self, commit_hash: str) -> Dict[str, Any]:
        """Checkout a specific commit."""
        if not commit_hash or len(commit_hash) < 7:
            return {'success': False, 'error': 'Invalid commit hash'}

        # Verify commit exists
        result = self._run_git_command(['cat-file', '-t', commit_hash])
        if not result['success'] or result['stdout'] != 'commit':
            return {'success': False, 'error': f"Commit '{commit_hash}' does not exist"}

        result = self._run_git_command(['checkout', commit_hash])
        return {
            'success': result['success'],
            'message': f"Checked out commit {commit_hash}" if result['success'] else result['stderr']
        }

    def get_commit_diff(self, commit_hash: str) -> Dict[str, Any]:
        """Get diff for a specific commit."""
        if not commit_hash or len(commit_hash) < 7:
            return {'success': False, 'error': 'Invalid commit hash'}

        # Verify commit exists
        result = self._run_git_command(['cat-file', '-t', commit_hash])
        if not result['success'] or result['stdout'] != 'commit':
            return {'success': False, 'error': f"Commit '{commit_hash}' does not exist"}

        result = self._run_git_command(['show', '--color=never', commit_hash])
        if not result['success']:
            return {'success': False, 'error': result['stderr']}

        diff_text = result['stdout']
        files = []
        # The first part is the commit message, so we skip it
        file_diffs = diff_text.split('diff --git ')[1:]

        for file_diff in file_diffs:
            lines = file_diff.split('\n')
            file_path_line = lines[0]
            file_path = file_path_line.split(' b/')[0][1:]
            files.append({
                'path': file_path,
                'diff': 'diff --git ' + file_diff
            })

        return {
            'success': True,
            'files': files
        }


# Utility function for creating GitService instances
def create_git_service(project_root: str) -> GitService:
    """Factory function to create GitService instances."""
    return GitService(project_root)