# backend/routes/file_routes.py
"""
File System Routes
Handles all file operations: listing, reading, writing, validation
"""

from fastapi import APIRouter, HTTPException
from typing import List
import os
import aiofiles
import fnmatch
from pydantic import BaseModel
from routes.project_routes import get_config

from services.file_service import FileService

router = APIRouter()
file_service = FileService()

# Request/Response models
class ListDirectoryRequest(BaseModel):
    project_root: str
    path: str
    ignore_patterns: List[str] = []  # Session-specific ignore patterns

class FilePathRequest(BaseModel):
    project_root: str
    path: str

class WriteFileRequest(BaseModel):
    project_root: str
    path: str
    content: str

class ValidateFilesRequest(BaseModel):
    project_root: str
    paths: List[str]

class ValidateFilesResponse(BaseModel):
    existing_paths: List[str]
    missing_paths: List[str]

class NestedFileItem(BaseModel):
    name: str
    type: str
    path: str
    children: List['NestedFileItem'] = []

class FileDiffRequest(BaseModel):
    project_root: str
    path: str
    new_content: str

@router.post("/safe_write_file")
async def safe_write_file(request: WriteFileRequest):
    """Safely write content to file with backup"""
    return await file_service.safe_write_file(
        request.path,
        request.content,
        request.project_root,
        create_backup=True
    )


@router.post("/file_diff")
async def get_file_diff(request: FileDiffRequest):
    """Get simple diff stats between current file and new content"""
    return await file_service.get_file_diff(
        request.path,
        request.new_content,
        request.project_root
    )

@router.post("/list_directory", response_model=List[NestedFileItem])
async def list_directory(request: ListDirectoryRequest):
    """List directory contents with nested structure using session-specific ignore patterns"""
    # Use session-specific ignore patterns from request (no longer reads from project config)
    ignore_patterns = request.ignore_patterns if request.ignore_patterns else []

    return await file_service.list_directory(
        request.path,
        request.project_root,
        ignore_patterns
    )

@router.post("/read_file")
async def read_file(request: FilePathRequest):
    """Read file content"""
    return await file_service.read_file(request.path, request.project_root)


# In backend/routes/file_routes.py - ADD THESE DEBUG LOGS:
@router.post("/write_file")
async def write_file(request: WriteFileRequest):
    """Write content to file"""
    print(f"DEBUG: Writing to {request.path}")
    print(f"DEBUG: Content received: '{request.content}'")
    print(f"DEBUG: Content length: {len(request.content)}")
    print(f"DEBUG: Content type: {type(request.content)}")

    target_path = file_service.validate_path(request.path, request.project_root)
    print(f"DEBUG: Target path: {target_path}")

    # Check if directory exists and create if needed
    dir_path = os.path.dirname(target_path)
    print(f"DEBUG: Directory: {dir_path}")
    print(f"DEBUG: Directory exists: {os.path.exists(dir_path)}")

    os.makedirs(dir_path, exist_ok=True)

    # Write the file
    try:
        async with aiofiles.open(target_path, "w", encoding="utf-8") as f:
            await f.write(request.content)
            print(f"DEBUG: Write operation completed")

        # Verify the write
        async with aiofiles.open(target_path, "r", encoding="utf-8") as f:
            written_content = await f.read()
            print(f"DEBUG: Written content: '{written_content}'")
            print(f"DEBUG: Written content length: {len(written_content)}")

        return {"message": f"Wrote to {request.path}"}
    except Exception as e:
        print(f"DEBUG: Write error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to write file: {str(e)}")

@router.post("/validate_files", response_model=ValidateFilesResponse)
async def validate_files(request: ValidateFilesRequest):
    """Validate which files exist"""
    return await file_service.validate_files(request.paths, request.project_root)

class DeleteFilesRequest(BaseModel):
    project_root: str
    paths: List[str]

@router.post("/delete")
async def delete_files(request: DeleteFilesRequest):
    """Delete files or directories to recycle bin"""
    try:
        await file_service.delete_to_recycle_bin(request.paths, request.project_root)
        return {"message": "Files moved to recycle bin."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))