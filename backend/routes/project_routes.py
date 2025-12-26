# backend/routes/project_routes.py
"""
Project Routes
Handles project state persistence and configuration
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Any, Dict, List
from pydantic import BaseModel
import os
import aiofiles
import json
import asyncio
import logging
import time
from services.user_storage_service import UserStorageService

router = APIRouter()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global reference to user storage service (initialized in main.py)
user_storage_service: UserStorageService = None

def get_user_storage_service():
    global user_storage_service
    if user_storage_service is None:
        from main import user_storage_service as main_user_storage_service
        user_storage_service = main_user_storage_service
    return user_storage_service

DEFAULT_CONFIG = {
    "default_provider": "deepseek",
    "default_model": "deepseek-coder",
    "default_analysis_provider": "deepseek",
    "default_analysis_model": "deepseek-coder",
    "default_enhance_provider": "deepseek",
    "default_enhance_model": "deepseek-chat",
    "prompt_enhancement": {
        "available_providers": {
            "deepseek": ["deepseek-chat", "deepseek-coder"],
            "openai": ["gpt-3.5-turbo", "gpt-4-mini"],
            "anthropic": ["claude-3-haiku"]
        },
        "default_provider": "deepseek",
        "default_model": "deepseek-chat"
    }
}

# Request/Response models
class Config(BaseModel):
    ignored_patterns: List[str] = []


class UpdateConfigRequest(BaseModel):
    project_root: str
    config: Config


class WorkspaceState(BaseModel):
    model_config = {'extra': 'allow'}  # Allow extra fields from frontend
    
    activeId: Any = None
    selectedProvider: str = ""
    selectedModel: str = ""
    activePresetNames: List[str] = []
    isLeftPanelVisible: bool = True
    isRightPanelVisible: bool = True
    leftPanelWidth: str = "350px"
    rightPanelWidth: str = "400px"
    analysisProvider: str = ""
    analysisModel: str = ""
    enhanceProvider: str = ""
    enhanceModel: str = ""
    shouldIncludeAnalysisInPrompt: bool = False


class Session(BaseModel):
    model_config = {'extra': 'allow'}  # Allow extra fields from frontend
    
    id: Any
    name: str = ""
    projectRoot: str = ""
    provider: str = ""
    model: str = ""
    generationConfig: Dict[str, Any] = {}
    selectedFilePaths: List[str] = []
    fileSets: List[Dict[str, Any]] = []
    system_prompt: str = ""
    messages: List[Dict[str, Any]] = []
    tokenCount: int = 0
    # Session-specific settings
    ignorePatterns: List[str] = []
    embeddingIgnorePatterns: List[str] = []


class ProjectState(BaseModel):
    model_config = {'extra': 'allow'}  # Allow extra fields from frontend
    
    workspace: WorkspaceState
    presets: List[Dict[str, Any]]
    filesets: List[Dict[str, Any]] = []  # ← KEEP AS EMPTY FOR BACKWARD COMPATIBILITY
    sessions: List[Session]  # ← SESSION FILE SETS ARE IN EACH SESSION OBJECT


class SaveProjectStateRequest(BaseModel):
    project_root: str
    state: ProjectState


# No longer using project-specific .assistant-config.json files
# All settings are now centralized in user storage


@router.get("/project/config")
async def get_project_config(project_root: str):
    """Get project configuration from centralized general settings (no longer uses .assistant-config)"""
    storage_service = get_user_storage_service()
    general_settings = await storage_service.get_general_settings()
    
    # Extract provider settings from general settings, or use defaults
    config = {
        "default_provider": general_settings.get("default_provider", "deepseek"),
        "default_model": general_settings.get("default_model", "deepseek-coder"),
        "default_analysis_provider": general_settings.get("default_analysis_provider", "deepseek"),
        "default_analysis_model": general_settings.get("default_analysis_model", "deepseek-coder"),
        "default_enhance_provider": general_settings.get("default_enhance_provider", "deepseek"),
        "default_enhance_model": general_settings.get("default_enhance_model", "deepseek-chat")
    }
    
    return config


@router.get("/enhancement/config")
async def get_enhancement_config():
    """Get enhancement prompt configuration with available providers"""
    storage_service = get_user_storage_service()
    general_settings = await storage_service.get_general_settings()
    
    # Get configured providers from frontend config
    # In a real implementation, this would come from a providers registry
    available_providers = {
        "gemini": ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.0-flash-exp"],
        "deepseek": ["deepseek-chat", "deepseek-coder"],
        "qwen": ["qwen-turbo", "qwen-plus", "qwen-max"]
    }
    
    return {
        "prompt_enhancement": {
            "available_providers": available_providers,
            "default_provider": general_settings.get("default_enhance_provider", "deepseek"),
            "default_model": general_settings.get("default_enhance_model", "deepseek-chat")
        }
    }


@router.post("/enhancement/config")
async def save_enhancement_config(request: Dict):
    """Save enhancement provider/model to general settings"""
    storage_service = get_user_storage_service()
    general_settings = await storage_service.get_general_settings()
    
    # Update enhancement settings
    if "provider" in request:
        general_settings["default_enhance_provider"] = request["provider"]
    if "model" in request:
        general_settings["default_enhance_model"] = request["model"]
    
    await storage_service.save_general_settings(general_settings)
    
    return {"message": "Enhancement settings saved"}


# Remove this function as we're no longer using project-specific storage


async def read_json_file(file_path: str, default: Any):
    """Read JSON file with error handling"""
    if not os.path.exists(file_path):
        return default
    try:
        async with aiofiles.open(file_path, "r", encoding="utf-8") as f:
            content = await f.read()
            if not content.strip():
                return default
            return json.loads(content)
    except json.JSONDecodeError:
        return default
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading {file_path}: {e}")


async def write_json_file(file_path: str, data: Any):
    """Write JSON file with error handling"""
    try:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        async with aiofiles.open(file_path, "w", encoding="utf-8") as f:
            await f.write(json.dumps(data, indent=2))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to write to {file_path}: {e}")


def get_config(project_root: str) -> Config:
    """Get project configuration - now returns defaults (no longer reads from .assistant-config.json)"""
    # Return default ignore patterns since config is now session-specific
    default_ignore_patterns = ['.git', 'node_modules', '__pycache__', 'venv', 'dist', 'build']
    return Config(ignored_patterns=default_ignore_patterns)


def set_config(project_root: str, config: Config):
    """Set project configuration - deprecated, config is now session-specific"""
    # No-op: config is now stored per session, not per project
    pass


@router.get("/project/initialized")
async def is_project_initialized():
    """Check if project is initialized - now always returns true since we use session storage"""
    # With the new system, any project can be loaded as a new session
    # The actual initialization happens when a session is created
    storage_service = get_user_storage_service()
    last_session_id = await storage_service.get_last_session_id()
    return {"initialized": last_session_id is not None}


@router.get("/project/load", response_model=ProjectState)
async def load_project_state(project_root: str, session_id: str = None):
    """Load project state from user storage"""
    storage_service = get_user_storage_service()
    
    if session_id:
        # Load specific session data
        session_data = await storage_service.get_session_data(session_id)
        # Extract the relevant parts from session data
        workspace = session_data.get('workspace', {})
        filesets = session_data.get('filesets', [])
        # Use global presets for session
        presets = await storage_service.get_global_presets()
        
        # Convert session data to expected format
        sessions = [session_data] if session_data else []
        
        return ProjectState(
            workspace=WorkspaceState(**workspace),
            presets=presets,
            filesets=filesets,
            sessions=sessions
        )
    else:
        # If no session_id is provided, return default state with global presets
        presets = await storage_service.get_global_presets()
        
        return ProjectState(
            workspace=WorkspaceState(),
            presets=presets,
            filesets=[],
            sessions=[]
        )


@router.get("/project/session/load", response_model=ProjectState)
async def load_session_state(session_id: str = Query(..., description="The ID of the session to load")):
    """Load specific session state from user storage"""
    print(f"DEBUG: Loading session {session_id}")
    storage_service = get_user_storage_service()
    
    session_data = await storage_service.get_session_data(session_id)
    print(f"DEBUG: Session data retrieved: {session_data is not None}")
    if not session_data:
        print(f"DEBUG: No session data found for {session_id}")
        # Return empty state if session doesn't exist
        return ProjectState(
            workspace=WorkspaceState(),
            presets=await storage_service.get_global_presets(),
            filesets=[],
            sessions=[]
        )
    
    print(f"DEBUG: Session data keys: {list(session_data.keys())}")
    # Extract the relevant parts from session data
    workspace = session_data.get('workspace', {})
    filesets = session_data.get('filesets', [])
    # Use global presets for session
    presets = await storage_service.get_global_presets()
    
    # Convert session data to expected format
    # Create a proper session object
    session_obj = {
        'id': session_data.get('id', session_id),
        'name': session_data.get('name', f"Session {session_id}"),
        'projectRoot': session_data.get('projectRoot', ''),
        'messages': session_data.get('messages', []),
        'tokenCount': session_data.get('tokenCount', 0),
        'selectedFilePaths': session_data.get('selectedFilePaths', []),
        'fileSets': session_data.get('fileSets', []),
        'system_prompt': session_data.get('system_prompt', ''),
        'provider': session_data.get('provider', ''),
        'model': session_data.get('model', ''),
        'generationConfig': session_data.get('generationConfig', {}),
        'ignorePatterns': session_data.get('ignore_patterns', []),
        'chatSettings': session_data.get('chat_settings', {}),
    }
    
    sessions = [session_obj] if session_obj else []
    
    print(f"DEBUG: Returning session with {len(sessions)} sessions")
    if sessions:
        print(f"DEBUG: Session details - ID: {session_obj.get('id')}, Name: {session_obj.get('name')}, "
              f"Messages: {len(session_obj.get('messages', []))}, "
              f"Provider: {session_obj.get('provider')}, Model: {session_obj.get('model')}")
    return ProjectState(
        workspace=WorkspaceState(**workspace),
        presets=presets,
        filesets=filesets,
        sessions=sessions
    )


@router.get("/project/session/list")
async def list_sessions():
    """List all available sessions"""
    storage_service = get_user_storage_service()
    session_ids = await storage_service.get_all_session_ids()
    return {"session_ids": session_ids}


@router.get("/project/session/load-all", response_model=ProjectState)
async def load_all_sessions():
    """Load all sessions from storage"""
    print(f"DEBUG: Loading all sessions")
    storage_service = get_user_storage_service()
    
    # Get all session IDs
    session_ids = await storage_service.get_all_session_ids()
    print(f"DEBUG: Found {len(session_ids)} session IDs: {session_ids}")
    
    # Load all sessions
    all_sessions = []
    for session_id in session_ids:
        session_data = await storage_service.get_session_data(session_id)
        if session_data:
            session_obj = {
                'id': session_data.get('id', session_id),
                'name': session_data.get('name', f"Session {session_id}"),
                'projectRoot': session_data.get('projectRoot', ''),
                'messages': session_data.get('messages', []),
                'tokenCount': session_data.get('tokenCount', 0),
                'selectedFilePaths': session_data.get('selectedFilePaths', []),
                'fileSets': session_data.get('fileSets', []),
                'system_prompt': session_data.get('system_prompt', ''),
                'provider': session_data.get('provider', ''),
                'model': session_data.get('model', ''),
                'generationConfig': session_data.get('generationConfig', {}),
                'ignorePatterns': session_data.get('ignorePatterns', []),
                'embeddingIgnorePatterns': session_data.get('embeddingIgnorePatterns', []),
                'chatSettings': session_data.get('chatSettings', {}),
            }
            all_sessions.append(session_obj)
    
    # Get last session ID to set as active
    last_session_id = await storage_service.get_last_session_id()
    
    # Use workspace from last session if available
    workspace = {}
    if last_session_id and all_sessions:
        last_session_data = await storage_service.get_session_data(last_session_id)
        if last_session_data:
            workspace = last_session_data.get('workspace', {})
            workspace['activeId'] = last_session_id
    
    # Get global presets
    presets = await storage_service.get_global_presets()
    
    print(f"DEBUG: Returning {len(all_sessions)} sessions")
    return ProjectState(
        workspace=WorkspaceState(**workspace) if workspace else WorkspaceState(),
        presets=presets,
        filesets=[],
        sessions=all_sessions
    )


@router.post("/project/session/create")
async def create_session(session_data: Dict[str, Any]):
    """Create a new session"""
    storage_service = get_user_storage_service()
    session_id = str(session_data.get('id', int(time.time() * 1000)))  # Use provided ID or generate new one
    await storage_service.save_session_data(session_id, session_data)
    await storage_service.save_last_session_id(session_id)
    return {"session_id": session_id}


@router.post("/project/session/set-last")
async def set_last_session(request: Dict[str, Any]):
    """Set the last active session ID without modifying session data"""
    session_id = request.get("session_id")
    if not session_id:
        raise HTTPException(status_code=422, detail="session_id is required")
    
    storage_service = get_user_storage_service()
    await storage_service.save_last_session_id(session_id)
    return {"message": f"Last session set to {session_id}"}


@router.post("/project/session/delete")
async def delete_session(session_id: str):
    """Delete a session and all its data from storage"""
    print(f"DEBUG: Deleting session {session_id}")
    storage_service = get_user_storage_service()
    
    try:
        # Delete the session file
        await storage_service.delete_session_data(session_id)
        print(f"DEBUG: Successfully deleted session {session_id}")
        return {"message": f"Session {session_id} deleted successfully"}
    except Exception as e:
        print(f"DEBUG: Error deleting session {session_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete session: {str(e)}")


@router.post("/project/session/save")
async def save_session_state(session_id: str, state: ProjectState):
    """Save session-specific state to user storage"""
    print(f"DEBUG: Saving session {session_id} with {len(state.sessions) if state.sessions else 0} sessions")
    storage_service = get_user_storage_service()
    
    # FIX: Find the session with matching session_id instead of just taking the first one
    actual_session = None
    project_root = None
    if state.sessions and len(state.sessions) > 0:
        # Convert session_id to int for comparison (sessions might have string or int IDs)
        session_id_int = int(session_id) if isinstance(session_id, str) and session_id.isdigit() else session_id
        
        # Find the session that matches the session_id
        for session in state.sessions:
            session_actual_id = getattr(session, 'id', None)
            if session_actual_id == session_id or session_actual_id == session_id_int or str(session_actual_id) == str(session_id):
                actual_session = session
                break
        
        if actual_session:
            project_root = getattr(actual_session, 'projectRoot', '')
            print(f"DEBUG: Found session with ID {getattr(actual_session, 'id', 'Unknown')} and name: {getattr(actual_session, 'name', 'Unknown')}")
        else:
            print(f"DEBUG: WARNING - Could not find session with ID {session_id} in the sessions array!")
            print(f"DEBUG: Available session IDs: {[getattr(s, 'id', None) for s in state.sessions]}")
    else:
        print(f"DEBUG: No sessions found in state, saving empty session")
    
    # Prepare session data to save with correct structure
    session_data = {
        'id': session_id,
        'name': getattr(actual_session, 'name', f"Session {session_id}") if actual_session else f"Session {session_id}",
        'projectRoot': project_root,
        'workspace': state.workspace.model_dump(exclude_none=True) if state.workspace else {},
        'presets': state.presets,
        'filesets': state.filesets,
        'messages': getattr(actual_session, 'messages', []) if actual_session else [],
        'tokenCount': getattr(actual_session, 'tokenCount', 0) if actual_session else 0,
        'selectedFilePaths': getattr(actual_session, 'selectedFilePaths', []) if actual_session else [],
        'fileSets': getattr(actual_session, 'fileSets', []) if actual_session else [],
        'system_prompt': getattr(actual_session, 'system_prompt', '') if actual_session else '',
        'provider': getattr(actual_session, 'provider', '') if actual_session else '',
        'model': getattr(actual_session, 'model', '') if actual_session else '',
        'generationConfig': getattr(actual_session, 'generationConfig', {}) if actual_session else {},
        # Session-specific settings
        'ignorePatterns': getattr(actual_session, 'ignorePatterns', []) if actual_session else [],
        'embeddingIgnorePatterns': getattr(actual_session, 'embeddingIgnorePatterns', []) if actual_session else [],
        'chatSettings': getattr(actual_session, 'chatSettings', {}) if actual_session else {},
        # New terminal mode properties
        'interfaceMode': getattr(actual_session, 'interfaceMode', 'gui') if actual_session else 'gui',
        'terminalHistory': getattr(actual_session, 'terminalHistory', []) if actual_session else [],
        'workspaceAnalysisCache': getattr(actual_session, 'workspaceAnalysisCache', None) if actual_session else None,
    }
    
    print(f"DEBUG: Prepared session data with {len(session_data.get('messages', []))} messages")
    await storage_service.save_session_data(session_id, session_data)
    await storage_service.save_last_session_id(session_id)
    return {"message": f"Session {session_id} saved."}


@router.post("/project/save")
async def save_project_state(request: SaveProjectStateRequest):
    """Save project state to user storage (not to individual project directories)"""
    try:
        # Save to user storage instead of project-specific storage
        storage_service = get_user_storage_service()
        
        # If there are sessions in the request, save each one
        state = request.state
        for session in state.sessions:
            if session.id:
                # Prepare session data to save
                session_data = {
                    'id': session.id,
                    'name': getattr(session, 'name', f"Session {session.id}"),
                    'projectRoot': request.project_root,
                    'workspace': state.workspace.model_dump(exclude_none=True) if state.workspace else {},
                    'presets': state.presets,
                    'filesets': state.filesets,
                    'messages': getattr(session, 'messages', []),  # Access messages from the session
                    'tokenCount': getattr(session, 'tokenCount', 0),
                    'selectedFilePaths': getattr(session, 'selectedFilePaths', []),
                    'fileSets': getattr(session, 'fileSets', []),  # Session-specific fileSets
                    'system_prompt': getattr(session, 'system_prompt', ""),
                    'provider': getattr(session, 'provider', ""),
                    'model': getattr(session, 'model', ""),
                    'generationConfig': getattr(session, 'generationConfig', {}),
                    # Add session-specific settings
                    'ignore_patterns': getattr(session, 'ignorePatterns', []),
                    'chat_settings': getattr(session, 'chatSettings', {}),
                }
                
                await storage_service.save_session_data(str(session.id), session_data)
                await storage_service.save_last_session_id(str(session.id))
        
        return {"message": "Project state saved to user storage."}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save project state: {str(e)}")


@router.post("/project/session/delete")
async def delete_session(session_id: str):
    """Delete a specific session"""
    storage_service = get_user_storage_service()
    await storage_service.delete_session(session_id)
    return {"message": f"Session {session_id} deleted."}


@router.get("/project/session/last")
async def get_last_session():
    """Get the last active session ID"""
    print("DEBUG: Getting last session")
    storage_service = get_user_storage_service()
    last_session_id = await storage_service.get_last_session_id()
    print(f"DEBUG: Last session ID from storage: {last_session_id}")
    if last_session_id:
        session_data = await storage_service.get_session_data(last_session_id)
        print(f"DEBUG: Session data exists for {last_session_id}: {bool(session_data)}")
        return {"last_session_id": last_session_id, "session_exists": bool(session_data)}
    print("DEBUG: No last session found")
    return {"last_session_id": None, "session_exists": False}


@router.get("/project/app/startup")
async def app_startup():
    """Initialize app by loading last session or creating default state"""
    storage_service = get_user_storage_service()
    
    # Get last session ID
    last_session_id = await storage_service.get_last_session_id()
    
    if last_session_id:
        # Try to load the last session
        session_data = await storage_service.get_session_data(last_session_id)
        if session_data:
            # Load the existing session
            workspace = session_data.get('workspace', {})
            filesets = session_data.get('filesets', [])
            presets = await storage_service.get_global_presets()
            sessions = [session_data] if session_data else []
            
            return {
                "session_loaded": True,
                "session_id": last_session_id,
                "project_state": {
                    "workspace": workspace,
                    "presets": presets,
                    "filesets": filesets,
                    "sessions": sessions
                }
            }
    
    # If no last session or session doesn't exist, return empty state
    presets = await storage_service.get_global_presets()
    
    return {
        "session_loaded": False,
        "session_id": None,
        "project_state": {
            "workspace": {},
            "presets": presets,
            "filesets": [],
            "sessions": []
        }
    }


@router.post("/config", response_model=Config)
async def get_config_endpoint(request: Dict):
    """Get project configuration"""
    project_root = request.get("project_root", "")
    if not project_root:
        raise HTTPException(status_code=400, detail="Project root is required")
    return get_config(project_root)


@router.post("/config/update")
async def update_config_endpoint(request: UpdateConfigRequest):
    """Update project configuration"""
    try:
        set_config(request.project_root, request.config)
        return {"message": "Config updated."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update config: {e}")

# User-level storage endpoints
@router.get("/project/user/settings")
async def get_user_settings():
    """Get user-level settings that apply across all sessions"""
    storage_service = get_user_storage_service()
    settings = await storage_service.get_general_settings()
    # Return empty dict if no settings exist yet
    return settings if settings is not None else {}

@router.post("/project/user/settings")
async def save_user_settings(settings: Dict[str, Any]):
    """Save user-level settings that apply across all sessions"""
    storage_service = get_user_storage_service()
    await storage_service.save_general_settings(settings)
    return {"message": "User settings saved."}

@router.get("/project/user/api-keys")
async def get_api_keys():
    """Get user API keys"""
    storage_service = get_user_storage_service()
    api_keys = await storage_service.get_api_keys()
    # Return empty dict if no API keys exist yet
    return api_keys if api_keys is not None else {}

@router.post("/project/user/api-keys")
async def save_api_keys(api_keys: Dict[str, Any]):
    """Save user API keys"""
    storage_service = get_user_storage_service()
    await storage_service.save_api_keys(api_keys)
    return {"message": "API keys saved."}

@router.get("/project/user/presets")
async def get_user_presets():
    """Get global presets that apply across all sessions"""
    storage_service = get_user_storage_service()
    presets = await storage_service.get_global_presets()
    # Return empty list if no presets exist yet
    return presets if presets is not None else []

@router.post("/project/user/presets")
async def save_user_presets(presets: List[Dict[str, Any]]):
    """Save global presets that apply across all sessions"""
    storage_service = get_user_storage_service()
    await storage_service.save_global_presets(presets)
    return {"message": "Global presets saved."}