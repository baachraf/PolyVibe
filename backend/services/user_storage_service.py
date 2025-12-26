"""
User Storage Service
Handles user-level storage for settings and data that should persist across projects
"""

import os
import json
import platform
import asyncio
import aiofiles
from pathlib import Path
from typing import Any, Dict, List
import logging
import shutil

logger = logging.getLogger(__name__)


class UserStorageService:
    """
    Service for managing user-level storage
    """
    
    def __init__(self):
        self.user_data_dir = self._get_user_data_directory()
        self.settings_dir = self.user_data_dir / "settings"
        self.presets_dir = self.user_data_dir / "presets"
        self.sessions_dir = self.user_data_dir / "sessions"
        self.session_data_dir = self.user_data_dir / "session_data"
        
    def _get_user_data_directory(self) -> Path:
        """
        Get the appropriate user data directory based on the operating system
        """
        # Migration from .code_assistant to .polyvibe
        old_dir = Path.home() / ".code_assistant"
        user_data_dir = Path.home() / ".polyvibe"
        
        # If old directory exists and new directory doesn't, migrate
        if old_dir.exists() and not user_data_dir.exists():
            try:
                old_dir.rename(user_data_dir)
                logger.info(f"Migrated user data directory from {old_dir} to {user_data_dir}")
            except Exception as e:
                logger.warning(f"Could not migrate directory from {old_dir} to {user_data_dir}: {e}")
                # Continue with new directory, will create empty
        
        user_data_dir.mkdir(parents=True, exist_ok=True)
        return user_data_dir
    
    async def read_json_file(self, file_path: Path, default: Any = None) -> Any:
        """
        Read JSON file with error handling
        """
        if default is None:
            default = {}
            
        print(f"DEBUG: Reading JSON file {file_path}, exists: {file_path.exists()}")
        if not file_path.exists():
            print(f"DEBUG: File {file_path} does not exist, returning default")
            return default
            
        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                content = await f.read()
                if not content.strip():
                    print(f"DEBUG: File {file_path} is empty, returning default")
                    return default
                print(f"DEBUG: File {file_path} has content, parsing JSON")
                data = json.loads(content)
                print(f"DEBUG: Successfully parsed JSON from {file_path}")
                return data
        except json.JSONDecodeError as e:
            logger.warning(f"Could not decode JSON file {file_path}: {e}")
            print(f"DEBUG: JSON decode error for {file_path}, returning default")
            return default
        except Exception as e:
            logger.error(f"Error reading {file_path}: {e}")
            print(f"DEBUG: Exception reading {file_path}, returning default")
            # Don't raise the exception, just return default
            return default
    
    async def write_json_file(self, file_path: Path, data: Any) -> None:
        """
        Write JSON file with error handling
        """
        try:
            print(f"DEBUG: Writing JSON file to {file_path}")
            # Ensure parent directory exists
            file_path.parent.mkdir(parents=True, exist_ok=True)
            print(f"DEBUG: Parent directory ensured for {file_path}")
            
            async with aiofiles.open(file_path, 'w', encoding='utf-8') as f:
                await f.write(json.dumps(data, indent=2, ensure_ascii=False))
            print(f"DEBUG: Successfully wrote JSON file to {file_path}")
        except Exception as e:
            logger.error(f"Failed to write to {file_path}: {e}")
            print(f"DEBUG: Exception writing to {file_path}: {e}")
            # Don't raise the exception, just log it - we want graceful degradation
            pass
    
    # --- General Settings Methods ---
    
    async def get_general_settings(self) -> Dict[str, Any]:
        """
        Get general user settings that apply across all sessions
        """
        settings_file = self.settings_dir / "general.json"
        return await self.read_json_file(settings_file, {})
    
    async def save_general_settings(self, settings: Dict[str, Any]) -> None:
        """
        Save general user settings that apply across all sessions
        """
        settings_file = self.settings_dir / "general.json"
        await self.write_json_file(settings_file, settings)
    
    # --- API Keys Methods ---
    
    async def get_api_keys(self) -> Dict[str, Any]:
        """
        Get user API keys
        """
        keys_file = self.settings_dir / "api_keys.json"
        return await self.read_json_file(keys_file, {})
        
    async def save_api_keys(self, api_keys: Dict[str, Any]) -> None:
        """
        Save user API keys
        """
        keys_file = self.settings_dir / "api_keys.json"
        await self.write_json_file(keys_file, api_keys)
    
    # --- Last Session Methods ---
    
    async def get_last_session_id(self) -> str:
        """
        Get the ID of the last active session
        """
        print(f"DEBUG: Getting last session ID from {self.settings_dir / 'last_session.json'}")
        last_session_file = self.settings_dir / "last_session.json"
        data = await self.read_json_file(last_session_file, {})
        last_session_id = data.get("last_session_id", None)
        print(f"DEBUG: Last session ID found: {last_session_id}")
        return last_session_id
    
    async def save_last_session_id(self, session_id: str) -> None:
        """
        Save the ID of the current session as the last active session
        """
        print(f"DEBUG: Saving last session ID: {session_id}")
        last_session_file = self.settings_dir / "last_session.json"
        print(f"DEBUG: Writing to {last_session_file}")
        await self.write_json_file(last_session_file, {"last_session_id": session_id})
        print(f"DEBUG: Finished saving last session ID")
    
    # --- Global Presets Methods ---
    
    async def get_global_presets(self) -> List[Dict[str, Any]]:
        """
        Get global presets that apply across all sessions
        """
        presets_file = self.presets_dir / "global_presets.json"
        return await self.read_json_file(presets_file, [])
        
    async def save_global_presets(self, presets: List[Dict[str, Any]]) -> None:
        """
        Save global presets that apply across all sessions
        """
        presets_file = self.presets_dir / "global_presets.json"
        await self.write_json_file(presets_file, presets)
    
    # --- Session-Specific Methods ---
    
    def _get_session_data_path(self, session_id: str) -> Path:
        """Get the path for session-specific data"""
        return self.session_data_dir / session_id
    
    async def get_session_data(self, session_id: str) -> Dict[str, Any]:
        """
        Get session-specific data
        """
        session_file = self.sessions_dir / f"{session_id}.json"
        print(f"DEBUG: Getting session data from {session_file}")
        data = await self.read_json_file(session_file, {})
        print(f"DEBUG: Session data retrieved, keys: {list(data.keys()) if data else None}")
        return data
    
    async def save_session_data(self, session_id: str, session_data: Dict[str, Any]) -> None:
        """
        Save session-specific data
        """
        print(f"DEBUG: Saving session data for session {session_id}")
        session_file = self.sessions_dir / f"{session_id}.json"
        print(f"DEBUG: Writing session data to {session_file}")
        await self.write_json_file(session_file, session_data)
        print(f"DEBUG: Finished saving session data for session {session_id}")
        
        # Also save session-specific settings in its own folder
        session_folder = self._get_session_data_path(session_id)
        settings_file = session_folder / "settings.json"
        session_settings = {
            'ignore_patterns': session_data.get('ignore_patterns', []),
            'file_sets': session_data.get('file_sets', []),
            'chat_settings': session_data.get('chat_settings', {}),
        }
        await self.write_json_file(settings_file, session_settings)
    
    async def delete_session_data(self, session_id: str) -> None:
        """
        Delete a session and all its associated data
        """
        print(f"DEBUG: Deleting session data for session {session_id}")
        
        # Close ChromaDB client before deleting to release file locks
        try:
            from .embedding_service import close_chroma_client
            close_chroma_client(str(session_id))
            print(f"DEBUG: Closed ChromaDB client for session {session_id}")
        except Exception as e:
            print(f"DEBUG: Could not close ChromaDB client (may not exist): {e}")
        
        # Force garbage collection to ensure file handles are released
        import gc
        import time
        gc.collect()
        
        # Give Windows a moment to release file handles
        time.sleep(0.2)
        
        # Delete the main session file
        session_file = self.sessions_dir / f"{session_id}.json"
        if session_file.exists():
            session_file.unlink()
            print(f"DEBUG: Deleted session file {session_file}")
        
        # Delete the session data folder with retry logic for Windows
        session_folder = self._get_session_data_path(session_id)
        if session_folder.exists():
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    shutil.rmtree(session_folder)
                    print(f"DEBUG: Deleted session folder {session_folder}")
                    break
                except PermissionError as e:
                    if attempt < max_retries - 1:
                        print(f"DEBUG: Retry {attempt + 1}/{max_retries} - waiting for file locks to release...")
                        time.sleep(0.5)
                    else:
                        print(f"DEBUG: Failed to delete session folder after {max_retries} attempts")
                        raise Exception(f"Could not delete session folder - files may be in use. Please close any applications using the session data and try again.") from e
        
        print(f"DEBUG: Finished deleting session {session_id}")
    
    async def get_all_session_ids(self) -> List[str]:
        """
        Get all available session IDs
        """
        session_ids = []
        for file_path in self.sessions_dir.glob("*.json"):
            session_id = file_path.stem
            session_ids.append(session_id)
        return session_ids
    
    async def delete_session(self, session_id: str) -> None:
        """
        Delete a session and its associated data
        """
        # Delete session file
        session_file = self.sessions_dir / f"{session_id}.json"
        if session_file.exists():
            session_file.unlink()
            
        # Delete associated session data folder
        session_folder = self._get_session_data_path(session_id)
        if session_folder.exists():
            shutil.rmtree(session_folder)
    
    def get_embedding_path(self, session_id: str) -> Path:
        """
        Get the path for session-specific embeddings data
        """
        embedding_path = self._get_session_data_path(session_id) / "embeddings"
        embedding_path.mkdir(parents=True, exist_ok=True)
        return embedding_path