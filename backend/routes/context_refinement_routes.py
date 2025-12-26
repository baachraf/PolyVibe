"""
API routes for context refinement.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any

from services import embedding_service
from services.core_classifier import CoreClassifier
from services.context_refinement_service import ContextRefinementService

router = APIRouter(prefix="/api/context", tags=["context"])

class RefineRequest(BaseModel):
    project_root: str
    prompt: str
    top_k: int = 20 # Fetch more results to have enough for categorization

@router.post("/refine")
def refine_context(request: RefineRequest):
    """Analyzes a prompt and returns categorized file suggestions for refinement."""
    if not embedding_service.is_indexed(request.project_root):
        raise HTTPException(status_code=400, detail="Project has not been indexed.")

    try:
        # 1. Get initial search results
        suggestions = embedding_service.semantic_search(
            project_root=request.project_root,
            query=request.prompt,
            top_k=request.top_k
        )

        # 2. Classify and rank them
        classifier = CoreClassifier(request.project_root)
        classified_suggestions = classifier.classify_search_results(suggestions)

        # 3. Categorize for interactive refinement
        refinement_service = ContextRefinementService()
        categorized_files = refinement_service.categorize_files(classified_suggestions)

        return categorized_files

    except Exception as e:
        # Log the exception for debugging
        print(f"Error in /refine endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"An error occurred during context refinement: {str(e)}")