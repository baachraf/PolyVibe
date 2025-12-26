"""
Context Suggestion Service
This service acts as the central orchestrator for the context suggestion and refinement workflow.
"""

from typing import List, Dict, Any
from .embedding_service import semantic_search, get_file_suggestions
from .search_enhancer import SearchEnhancer
from .context_refinement_service import ContextRefinementService

class ContextSuggestionService:
    """
    Orchestrates the process of suggesting and refining context for a user query.
    """

    def __init__(self, session_id: str, project_root: str):
        """
        Initializes the service with the session ID and project root.

        Args:
            session_id: The session identifier for centralized storage.
            project_root: The absolute path to the project's root directory.
        """
        self.session_id = session_id
        self.project_root = project_root
        self.search_enhancer = SearchEnhancer()
        self.context_refiner = ContextRefinementService()

    def get_context_suggestions(self, query: str, top_k: int = 10) -> Dict[str, List[Dict[str, Any]]]:
        """
        Takes a user query, enhances it, performs a semantic search,
        and returns categorized results.

        Args:
            query: The user's natural language query.
            top_k: The number of top results to return.

        Returns:
            A dictionary of categorized file suggestions.
        """
        # Step 1: Enhance the query (future implementation)
        # For now, we will use the raw query.
        # expanded_queries = self.search_enhancer.expand_query(query)
        
        # Step 2: Perform semantic search
        search_results = semantic_search(
            session_id=self.session_id,
            project_root=self.project_root,
            query=query,
            top_k=top_k * 2 # Get more results to allow for better categorization
        )

        # Step 3: Categorize the results
        categorized_results = self.context_refiner.categorize_files(search_results)

        return categorized_results

    def get_file_path_suggestions(self, partial_path: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Provides file path suggestions based on a partial input string.

        Args:
            partial_path: The partial file path or name entered by the user.
            limit: The maximum number of suggestions to return.

        Returns:
            A list of file path suggestions.
        """
        return get_file_suggestions(
            project_root=self.project_root,
            partial_path=partial_path,
            limit=limit
        )


