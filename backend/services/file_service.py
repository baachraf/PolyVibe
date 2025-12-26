# backend/services/file_service.py
"""
File Service
Handles file system operations with path validation and directory tree building
"""

import os
import aiofiles
import fnmatch
from typing import List
from fastapi import HTTPException
import time
import shutil
import re
from send2trash import send2trash


class FileService:
    def __init__(self):
        # No project-level settings directory anymore - everything is in user storage
        self.project_settings_dir = None

    async def delete_to_recycle_bin(self, paths: List[str], project_root: str):
        """Move files or directories to the system's recycle bin."""
        for path in paths:
            validated_path = self.validate_path(path, project_root)
            if not os.path.exists(validated_path):
                raise HTTPException(status_code=404, detail=f"Path not found: {path}")
            
            try:
                send2trash(validated_path)
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Failed to delete {path}: {str(e)}")

    # In backend/services/file_service.py - ADD DEBUG LOGS:
    def validate_path(self, path: str, project_root: str) -> str:
        """Validate that path is within project root and return absolute path"""
        print(f"WARNING: VALIDATION DEBUG: Validating path '{path}' with root '{project_root}'")

        if not project_root:
            raise HTTPException(status_code=400, detail="Project root is not set for this session.")

        abs_root = os.path.abspath(project_root)
        print(f"WARNING: VALIDATION DEBUG: Absolute root: {abs_root}")

        if not os.path.isdir(abs_root):
            raise HTTPException(status_code=400, detail=f"Project root '{project_root}' is not a valid directory.")

        safe_path = os.path.abspath(os.path.join(abs_root, path))
        print(f"WARNING: VALIDATION DEBUG: Safe path: {safe_path}")

        if os.path.commonpath([abs_root, safe_path]) != abs_root:
            raise HTTPException(status_code=403, detail=f"Access denied: Path '{path}' is outside project root.")

        return safe_path
    async def list_directory(self, path: str, project_root: str, ignore_patterns: List[str] = None, max_depth: int = 20,
                             current_depth: int = 0):
        """Get directory tree with nested structure"""
        if current_depth > max_depth:
            return []

        if ignore_patterns is None:
            ignore_patterns = ['.', '__pycache__', '~', 'venv', 'node_modules', '.git']

        items = []
        validated_path = self.validate_path(path, project_root)

        if not os.path.isdir(validated_path):
            raise HTTPException(status_code=400, detail=f"'{path}' is not a directory.")

        for entry in os.scandir(validated_path):
            if (self.project_settings_dir and entry.name == self.project_settings_dir) or any(fnmatch.fnmatch(entry.name, p) for p in ignore_patterns):
                continue

            item_path = os.path.join(path, entry.name).replace('\\', '/')

            if entry.is_dir():
                children = await self.list_directory(item_path, project_root, ignore_patterns, max_depth,
                                                     current_depth + 1)
                items.append({
                    "name": entry.name,
                    "type": "directory",
                    "path": item_path,
                    "children": children
                })
            else:
                items.append({
                    "name": entry.name,
                    "type": "file",
                    "path": item_path
                })

        return sorted(items, key=lambda x: (x["type"] == "file", x["name"].lower()))

    async def read_file(self, path: str, project_root: str):
        """Read file content"""
        validated_path = self.validate_path(path, project_root)
        if not os.path.isfile(validated_path):
            raise HTTPException(status_code=404, detail="File not found.")

        async with aiofiles.open(validated_path, "r", encoding="utf-8", errors='ignore') as f:
            return {"content": await f.read()}

    async def write_file(self, path: str, content: str, project_root: str):
        """Write content to file"""
        target_path = self.validate_path(path, project_root)
        os.makedirs(os.path.dirname(target_path), exist_ok=True)

        async with aiofiles.open(target_path, "w", encoding="utf-8") as f:
            await f.write(content)
        return {"message": f"Wrote to {path}"}

    async def validate_files(self, paths: List[str], project_root: str):
        """Validate which files exist in the project"""
        existing, missing = [], []
        for path in paths:
            try:
                if os.path.isfile(self.validate_path(path, project_root)):
                    existing.append(path)
                else:
                    missing.append(path)
            except Exception:
                missing.append(path)
        return {
            "existing_paths": existing,
            "missing_paths": missing
        }


    # Add to FileService class:
    async def safe_write_file(self, path: str, content: str, project_root: str, create_backup: bool = True):
        """Safely write content to file with optional backup"""
        validated_path = self.validate_path(path, project_root)

        backup_path = None
        if create_backup and os.path.exists(validated_path):
            timestamp = int(time.time())
            backup_path = f"{validated_path}.backup.{timestamp}"
            shutil.copy2(validated_path, backup_path)

        try:
            os.makedirs(os.path.dirname(validated_path), exist_ok=True)
            async with aiofiles.open(validated_path, "w", encoding="utf-8") as f:
                await f.write(content)

            return {
                "success": True,
                "message": f"Wrote to {path}",
                "backup_created": backup_path is not None,
                "backup_path": backup_path
            }
        except Exception as e:
            # Restore from backup if write failed
            if backup_path and os.path.exists(backup_path):
                shutil.copy2(backup_path, validated_path)
                os.remove(backup_path)
            raise HTTPException(status_code=500, detail=f"Failed to write file: {str(e)}")

    async def get_file_diff(self, path: str, new_content: str, project_root: str):
        """Get simple diff stats between current file and new content"""
        try:
            current_result = await self.read_file(path, project_root)
            current_content = current_result["content"]

            # Simple line count comparison
            current_lines = len(current_content.splitlines())
            new_lines = len(new_content.splitlines())
            line_change = new_lines - current_lines

            # Simple method/class count (basic regex)
            current_methods = len(re.findall(r'(def\s+\w+|function\s+\w+)', current_content))
            new_methods = len(re.findall(r'(def\s+\w+|function\s+\w+)', new_content))
            method_change = new_methods - current_methods

            # Count classes
            current_classes = len(re.findall(r'class\s+\w+', current_content))
            new_classes = len(re.findall(r'class\s+\w+', new_content))
            class_change = new_classes - current_classes

            # Character count
            current_chars = len(current_content)
            new_chars = len(new_content)
            char_change = new_chars - current_chars

            return {
                "current_lines": current_lines,
                "new_lines": new_lines,
                "line_change": line_change,
                "current_methods": current_methods,
                "new_methods": new_methods,
                "method_change": method_change,
                "current_classes": current_classes,
                "new_classes": new_classes,
                "class_change": class_change,
                "current_chars": current_chars,
                "new_chars": new_chars,
                "char_change": char_change,
                "is_new_file": False
            }

        except HTTPException as e:
            # File doesn't exist - treat as new file
            if e.status_code == 404:
                new_lines = len(new_content.splitlines())
                new_methods = len(re.findall(r'(def\s+\w+|function\s+\w+)', new_content))
                new_classes = len(re.findall(r'class\s+\w+', new_content))
                new_chars = len(new_content)

                return {
                    "current_lines": 0,
                    "new_lines": new_lines,
                    "line_change": new_lines,
                    "current_methods": 0,
                    "new_methods": new_methods,
                    "method_change": new_methods,
                    "current_classes": 0,
                    "new_classes": new_classes,
                    "class_change": new_classes,
                    "current_chars": 0,
                    "new_chars": new_chars,
                    "char_change": new_chars,
                    "is_new_file": True
                }
            raise