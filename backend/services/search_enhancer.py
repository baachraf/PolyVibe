"""
Search Enhancement Utilities
Provides fuzzy matching, intelligent query expansion, and context-aware search improvements.
"""

import re
from typing import List, Dict, Any, Set, Tuple
from difflib import SequenceMatcher
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


class SearchEnhancer:
    """Enhances search capabilities with fuzzy matching and intelligent query processing."""

    def __init__(self):
        # Common Vue/JS/TS terms for query expansion
        self.vue_synonyms = {
            'component': ['comp', 'vue', 'sfc'],
            'property': ['prop', 'attribute', 'attr'],
            'method': ['function', 'func', 'handler'],
            'computed': ['getter', 'derived'],
            'watch': ['watcher', 'observer'],
            'emit': ['event', 'trigger', 'fire'],
            'lifecycle': ['hook', 'mount', 'unmount'],
            'template': ['html', 'markup', 'view'],
            'style': ['css', 'scss', 'styling'],
            'data': ['state', 'reactive', 'ref'],
        }

        # Build reverse mapping
        self.term_to_synonyms = {}
        for key, synonyms in self.vue_synonyms.items():
            self.term_to_synonyms[key] = [key] + synonyms
            for syn in synonyms:
                self.term_to_synonyms[syn] = [key] + synonyms

    def expand_query(self, query: str) -> List[str]:
        """
        Expand a query with synonyms and related terms.
        Returns a list of alternative query strings.
        """
        expansions = [query]
        query_lower = query.lower()
        words = query_lower.split()

        # Check each word for possible expansion
        for i, word in enumerate(words):
            if word in self.term_to_synonyms:
                # Create variations with synonyms
                for synonym in self.term_to_synonyms[word]:
                    if synonym != word:
                        expanded_words = words.copy()
                        expanded_words[i] = synonym
                        expansions.append(' '.join(expanded_words))

        # Remove duplicates while preserving order
        seen = set()
        unique_expansions = []
        for exp in expansions:
            if exp not in seen:
                seen.add(exp)
                unique_expansions.append(exp)

        return unique_expansions[:5]  # Limit to top 5 expansions

    def fuzzy_match_score(self, query: str, target: str, threshold: float = 0.6) -> float:
        """
        Calculate fuzzy match score between query and target.
        Returns a score between 0 and 1.
        """
        query_lower = query.lower()
        target_lower = target.lower()

        # Exact match
        if query_lower == target_lower:
            return 1.0

        # Substring match
        if query_lower in target_lower:
            return 0.9

        # Check if target starts with query
        if target_lower.startswith(query_lower):
            return 0.85

        # Sequence matcher for fuzzy matching
        ratio = SequenceMatcher(None, query_lower, target_lower).ratio()

        if ratio < threshold:
            return 0.0

        return ratio * 0.8  # Scale down fuzzy matches

    def extract_camel_case_tokens(self, text: str) -> List[str]:
        """Extract tokens from camelCase or PascalCase strings."""
        # Split on capital letters
        tokens = re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?=[A-Z][a-z]|\b)', text)
        return [token.lower() for token in tokens]

    def extract_kebab_case_tokens(self, text: str) -> List[str]:
        """Extract tokens from kebab-case strings."""
        return text.lower().split('-')

    def extract_snake_case_tokens(self, text: str) -> List[str]:
        """Extract tokens from snake_case strings."""
        return text.lower().split('_')

    def tokenize_identifier(self, identifier: str) -> List[str]:
        """Intelligently tokenize an identifier regardless of casing convention."""
        tokens = []

        # Try different tokenization strategies
        if '-' in identifier:
            tokens.extend(self.extract_kebab_case_tokens(identifier))
        elif '_' in identifier:
            tokens.extend(self.extract_snake_case_tokens(identifier))
        elif any(c.isupper() for c in identifier):
            tokens.extend(self.extract_camel_case_tokens(identifier))
        else:
            tokens.append(identifier.lower())

        return tokens

    def calculate_token_match_score(self, query_tokens: List[str], target_tokens: List[str]) -> float:
        """Calculate match score based on token overlap."""
        query_set = set(query_tokens)
        target_set = set(target_tokens)

        if not query_set:
            return 0.0

        # Calculate Jaccard similarity
        intersection = len(query_set & target_set)
        union = len(query_set | target_set)

        if union == 0:
            return 0.0

        return intersection / union

    def rank_results(self, query: str, results: List[Dict[str, Any]],
                     file_type_preference: str = None) -> List[Dict[str, Any]]:
        """
        Re-rank search results with additional scoring factors.

        Args:
            query: The search query
            results: List of search results with 'path', 'score', and 'document'
            file_type_preference: Optional file type to prefer (e.g., '.vue')

        Returns:
            Re-ranked list of results
        """
        query_tokens = set(self.tokenize_identifier(query))

        enhanced_results = []
        for result in results:
            path = result['path']
            base_score = result.get('score', 0)
            document = result.get('document', '')

            # Additional scoring factors
            bonus = 0.0

            # File type preference
            if file_type_preference and path.endswith(file_type_preference):
                bonus += 0.2

            # Filename token matching
            from pathlib import Path
            filename = Path(path).stem
            filename_tokens = set(self.tokenize_identifier(filename))
            token_match = self.calculate_token_match_score(list(query_tokens), list(filename_tokens))
            bonus += token_match * 0.3

            # Path depth penalty (prefer files closer to root for general queries)
            depth = path.count('/')
            depth_penalty = min(depth * 0.02, 0.15)

            # Recency bonus could be added here if modification time is available

            # Calculate final score
            final_score = base_score + bonus - depth_penalty

            enhanced_results.append({
                **result,
                'enhanced_score': final_score,
                'original_score': base_score,
                'bonus': bonus,
                'token_match': token_match
            })

        # Sort by enhanced score
        enhanced_results.sort(key=lambda x: x['enhanced_score'], reverse=True)

        return enhanced_results

    def extract_code_context(self, document: str, max_lines: int = 10) -> Dict[str, Any]:
        """
        Extract relevant context from a code document.

        Returns:
            Dictionary with extracted metadata and snippets
        """
        lines = document.split('\n')
        context = {
            'file_path': None,
            'entity_name': None,
            'entity_type': None,
            'component_name': None,
            'code_snippet': '',
            'imports': [],
            'metadata': {}
        }

        # Extract file path
        for line in lines[:5]:
            if line.startswith('File Path:'):
                context['file_path'] = line.replace('File Path:', '').strip()
            elif line.startswith('Component:'):
                context['component_name'] = line.replace('Component:', '').strip()
            elif line.startswith('Code Entity:'):
                entity_info = line.replace('Code Entity:', '').strip()
                # Parse "Name (type)" format
                match = re.match(r'([^\(]+)\s*\(([^\)]+)\)', entity_info)
                if match:
                    context['entity_name'] = match.group(1).strip()
                    context['entity_type'] = match.group(2).strip()
            elif line.startswith('Section:'):
                context['entity_type'] = line.replace('Section:', '').strip()

        # Extract code snippet (skip metadata lines)
        code_lines = []
        in_code = False
        for line in lines:
            if not in_code and line.strip() and not ':' in line[:30]:
                in_code = True
            if in_code:
                code_lines.append(line)
                if len(code_lines) >= max_lines:
                    break

        context['code_snippet'] = '\n'.join(code_lines)

        return context

    def suggest_related_files(self, filepath: str, all_files: List[str], limit: int = 5) -> List[str]:
        """
        Suggest related files based on naming patterns and directory structure.

        Args:
            filepath: The current file path
            all_files: List of all available file paths
            limit: Maximum number of suggestions

        Returns:
            List of related file paths
        """
        from pathlib import Path

        current_path = Path(filepath)
        current_dir = current_path.parent
        current_stem = current_path.stem
        current_suffix = current_path.suffix

        suggestions = []

        for file in all_files:
            if file == filepath:
                continue

            file_path = Path(file)
            score = 0

            # Same directory
            if file_path.parent == current_dir:
                score += 3
            # Parent or child directory
            elif current_dir in file_path.parents or file_path.parent in current_path.parents:
                score += 2
            # Same depth
            elif len(file_path.parts) == len(current_path.parts):
                score += 1

            # Similar filename
            if file_path.stem == current_stem:
                score += 5  # Same name, different extension
            elif current_stem in file_path.stem or file_path.stem in current_stem:
                score += 3

            # Related naming patterns (e.g., Component.vue <-> Component.test.js)
            base_name = current_stem.replace('.test', '').replace('.spec', '').replace('.stories', '')
            file_base_name = file_path.stem.replace('.test', '').replace('.spec', '').replace('.stories', '')
            if base_name == file_base_name:
                score += 4

            # Vue-specific: component and its test/story
            if current_suffix == '.vue':
                if file_path.stem.startswith(current_stem) and file_path.suffix in ['.js', '.ts']:
                    score += 3

            if score > 0:
                suggestions.append((file, score))

        # Sort by score and return top results
        suggestions.sort(key=lambda x: x[1], reverse=True)
        return [file for file, _ in suggestions[:limit]]


def create_search_summary(results: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
    """
    Create a summary of search results with statistics and insights.

    Args:
        results: List of search results
        query: The original search query

    Returns:
        Summary dictionary with statistics
    """
    if not results:
        return {
            'total_results': 0,
            'file_types': {},
            'top_score': 0,
            'avg_score': 0,
            'suggestions': []
        }

    file_types = defaultdict(int)
    scores = []

    for result in results:
        path = result['path']
        from pathlib import Path
        ext = Path(path).suffix
        file_types[ext] += 1
        scores.append(result.get('score', 0))

    return {
        'total_results': len(results),
        'file_types': dict(file_types),
        'top_score': max(scores) if scores else 0,
        'avg_score': sum(scores) / len(scores) if scores else 0,
        'query': query,
        'top_results': results[:3]
    }


# Example usage and testing
if __name__ == '__main__':
    enhancer = SearchEnhancer()

    # Test query expansion
    print("Query expansions for 'component prop':")
    expansions = enhancer.expand_query('component prop')
    for exp in expansions:
        print(f"  - {exp}")

    # Test fuzzy matching
    print("\nFuzzy match scores:")
    print(f"  getUserData vs getUser: {enhancer.fuzzy_match_score('getUserData', 'getUser')}")
    print(f"  MyComponent vs MyComp: {enhancer.fuzzy_match_score('MyComponent', 'MyComp')}")

    # Test tokenization
    print("\nTokenization:")
    print(f"  getUserData: {enhancer.tokenize_identifier('getUserData')}")
    print(f"  my-component: {enhancer.tokenize_identifier('my-component')}")
    print(f"  user_profile: {enhancer.tokenize_identifier('user_profile')}")