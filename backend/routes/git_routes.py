# backend/routes/git_routes.py
"""
Git Routes
Handles all Git version control operations
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
from pydantic import BaseModel

from services.git_service import create_git_service

router = APIRouter()

# Request/Response models
class GitCommitRequest(BaseModel):
    project_root: str
    message: str
    allow_empty: bool = False

class GitSwitchBranchRequest(BaseModel):
    project_root: str
    branch_name: str
    create_new: bool = False

class GitFetchRequest(BaseModel):
    project_root: str
    remote: str = "origin"

class GitPushRequest(BaseModel):
    project_root: str
    remote: str = "origin"
    branch: Optional[str] = None

@router.get("/git/is_repo")
async def git_is_repo(project_root: str):
    """Check if directory is a Git repository"""
    try:
        git_service = create_git_service(project_root)
        result = git_service.is_repo()
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking Git repository: {str(e)}")

@router.get("/git/status")
async def git_status(project_root: str):
    """Get Git status with staging information"""
    try:
        git_service = create_git_service(project_root)
        result = git_service.get_status()
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting Git status: {str(e)}")

@router.get("/git/log")
async def git_log(project_root: str, limit: int = 50):
    """Get Git commit history"""
    try:
        git_service = create_git_service(project_root)
        result = git_service.get_log(limit)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting Git log: {str(e)}")

@router.post("/git/commit")
async def git_commit(request: GitCommitRequest):
    """Create a commit with the given message"""
    try:
        git_service = create_git_service(request.project_root)
        result = git_service.create_commit(request.message, request.allow_empty)
        if not result['success']:
            raise HTTPException(status_code=400, detail=result.get('message', 'Commit failed'))
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating commit: {str(e)}")

@router.get("/git/diff")
async def git_diff(project_root: str, file_path: Optional[str] = None, staged: bool = False):
    """Get Git diff for a file"""
    try:
        git_service = create_git_service(project_root)
        result = git_service.get_diff(file_path, staged)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting Git diff: {str(e)}")

@router.post("/git/stage")
async def git_stage_files(project_root: str, file_paths: List[str]):
    """Stage files for commit"""
    try:
        git_service = create_git_service(project_root)
        result = git_service.stage_files(file_paths)
        if not result['success']:
            raise HTTPException(status_code=400, detail=result.get('message', 'Staging failed'))
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error staging files: {str(e)}")

@router.post("/git/unstage")
async def git_unstage_files(project_root: str, file_paths: List[str]):
    """Unstage files"""
    try:
        git_service = create_git_service(project_root)
        result = git_service.unstage_files(file_paths)
        if not result['success']:
            raise HTTPException(status_code=400, detail=result.get('message', 'Unstaging failed'))
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error unstaging files: {str(e)}")

@router.get("/git/branches")
async def git_get_branches(project_root: str):
    """Get list of branches"""
    try:
        git_service = create_git_service(project_root)
        result = git_service.get_branches()
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting branches: {str(e)}")

@router.post("/git/switch-branch")
async def git_switch_branch(request: GitSwitchBranchRequest):
    """Switch to a branch"""
    try:
        git_service = create_git_service(request.project_root)
        result = git_service.switch_branch(request.branch_name, request.create_new)
        if not result['success']:
            raise HTTPException(status_code=400, detail=result.get('message', 'Branch switch failed'))
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error switching branch: {str(e)}")

@router.get("/git/file-content")
async def git_get_file_content(project_root: str, file_path: str, revision: str = "HEAD"):
    """Get file content at specific revision"""
    try:
        git_service = create_git_service(project_root)
        result = git_service.get_file_content(file_path, revision)
        if not result['success']:
            raise HTTPException(status_code=400, detail=result.get('error', 'File content retrieval failed'))
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting file content: {str(e)}")

# Additional Git endpoints
@router.post("/git/init")
async def git_init_repo(project_root: str):
    """Initialize a new Git repository"""
    try:
        git_service = create_git_service(project_root)
        result = git_service.init_repo()
        if not result['success']:
            raise HTTPException(status_code=400, detail=result.get('error', 'Repository initialization failed'))
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error initializing repository: {str(e)}")

@router.post("/git/fetch")
async def git_fetch_remote(request: GitFetchRequest):
    """Fetch updates from a remote repository"""
    try:
        git_service = create_git_service(request.project_root)
        result = git_service.fetch_remote(request.remote)
        if not result['success']:
            raise HTTPException(status_code=400, detail=result.get('error', 'Fetch operation failed'))
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching from remote: {str(e)}")

@router.post("/git/push")
async def git_push(request: GitPushRequest):
    """Push changes to a remote repository"""
    try:
        git_service = create_git_service(request.project_root)
        result = git_service.push(request.remote, request.branch)
        if not result['success']:
            raise HTTPException(status_code=400, detail=result.get('error', 'Push operation failed'))
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error pushing to remote: {str(e)}")

@router.get("/git/commit-diff")
async def git_commit_diff(project_root: str, commit_hash: str):
    """Get diff for a specific commit"""
    try:
        git_service = create_git_service(project_root)
        result = git_service.get_commit_diff(commit_hash)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting commit diff: {str(e)}")