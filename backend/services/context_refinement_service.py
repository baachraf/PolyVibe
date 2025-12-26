"""
Context Refinement Service
Orchestrates the interactive, multi-step context building process.
"""

import re
from typing import List, Dict, Any
from pathlib import Path
from collections import defaultdict

class ContextRefinementService:
    """
    Analyzes search results to group them into logical and semantic categories,
    facilitating an interactive context refinement with the user.
    """

    def __init__(self):
        """Initializes the service with path-based keywords and semantic patterns."""
        self.category_keywords = {
            "User Interface": ["components", "views", "pages"],
            "Business Logic": ["services", "api", "controllers", "routes"],
            "Data Management": ["store", "models", "composables"],
            "Configuration": ["config", "build", "scripts"],
            "Testing": ["test", "tests", "spec", "mocks"],
            "Documentation": ["docs", "readme"],
        }
        self.semantic_patterns = {
            'component_name': r"Component Name: (\w+)",
            'code_entity': r"Code Entity: ([^\(]+)",
            'entity_type': r"\((function|class|method|interface|type_alias)\)",
        }

    def _extract_semantic_info(self, document: str) -> Dict[str, str]:
        """Extracts semantic information from a document chunk."""
        info = {}
        if not document: return info
        
        for key, pattern in self.semantic_patterns.items():
            match = re.search(pattern, document)
            if match:
                info[key] = match.group(1).strip()
        return info

    def categorize_files(self, files: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Groups a list of files into categories based on path and semantic content.

        Args:
            files: A list of file dictionaries from semantic_search.

        Returns:
            A dictionary where keys are category names and values are lists of files.
        """
        categorized_files = defaultdict(list)

        for file in files:
            path = Path(file['path'])
            assigned_category = None

            # 1. Path-based categorization (high-level buckets)
            for category, keywords in self.category_keywords.items():
                if any(keyword in path.parts for keyword in keywords):
                    assigned_category = category
                    break
            
            # 2. Semantic categorization (more granular)
            semantic_info = self._extract_semantic_info(file.get('document', ''))
            
            if semantic_info.get('component_name') or path.suffix == '.vue':
                semantic_category = "Vue Components"
            elif semantic_info.get('code_entity'):
                semantic_category = "Functions & Classes"
            else:
                semantic_category = None

            # 3. Assign to the best category
            if semantic_category:
                categorized_files[semantic_category].append(file)
            elif assigned_category:
                categorized_files[assigned_category].append(file)
            else:
                categorized_files["Other"].append(file)

        # Clean up and sort categories for predictable order
        sorted_categories = {}
        category_order = ["Vue Components", "Functions & Classes", "User Interface", "Business Logic", "Data Management", "Testing", "Configuration", "Documentation", "Other"]
        
        for category_name in category_order:
            if category_name in categorized_files:
                # Sort files within the category by score
                sorted_files = sorted(categorized_files[category_name], key=lambda x: x.get('score', 0), reverse=True)
                sorted_categories[category_name] = sorted_files

        return sorted_categories

# Example usage:
if __name__ == '__main__':
    service = ContextRefinementService()
    mock_files = [
        {
            'path': '/project/src/components/UserProfile.vue',
            'score': 0.9,
            'document': "File Path: /project/src/components/UserProfile.vue\nComponent Name: UserProfile\nProps: user, status"
        },
        {
            'path': '/project/src/services/auth.js',
            'score': 0.85,
            'document': "File Path: /project/src/services/auth.js\nCode Entity: login (function)\n\nexport function login(user, pass) { ... }"
        },
        {
            'path': '/project/src/store/user.js',
            'score': 0.8,
            'document': "File Path: /project/src/store/user.js\nCode Entity: useUserStore (function)"
        },
        {
            'path': '/project/tests/unit/UserProfile.spec.js',
            'score': 0.75,
            'document': "File Path: /project/tests/unit/UserProfile.spec.js\n\ndescribe('UserProfile.vue', ...)"
        },
        {
            'path': '/project/README.md',
            'score': 0.6,
            'document': "File Path: /project/README.md\n\n# Project Setup"
        },
    ]

    categorized = service.categorize_files(mock_files)
    import json
    print(json.dumps(categorized, indent=2))
