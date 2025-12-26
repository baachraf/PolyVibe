"""
Core File Classification System
Automatically identifies core/important files vs supporting/peripheral files.
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Set, Optional
import fnmatch
import logging

logger = logging.getLogger(__name__)


class CoreClassifier:
    """
    Classifies files as core or non-core based on multiple heuristics.
    Core files are the main business logic and components of your application.
    """

    def __init__(self, project_root: str):
        self.project_root = project_root
        self.config = self._load_config()

        # Default patterns for core files
        self.default_core_patterns = [
            'src/components/**/*.vue',
            'src/views/**/*.vue',
            'src/pages/**/*.vue',
            'src/services/**/*',
            'src/api/**/*',
            'src/store/**/*',
            'src/composables/**/*',
            'src/hooks/**/*',
            'lib/**/*',
            'core/**/*',
        ]

        # Default patterns for non-core files
        self.default_noncore_patterns = [
            '**/*.test.*',
            '**/*.spec.*',
            '**/*.stories.*',
            '**/test/**',
            '**/tests/**',
            '**/__tests__/**',
            '**/mock/**',
            '**/mocks/**',
            '**/fixtures/**',
            '**/examples/**',
            '**/docs/**',
            '**/*.config.*',
            '**/config/**',
            'scripts/**',
            'tools/**',
        ]

        self.core_patterns = self.config.get('core_patterns', self.default_core_patterns)
        self.noncore_patterns = self.config.get('non_core_patterns', self.default_noncore_patterns)

    def _load_config(self) -> Dict:
        """Load classification config from .assistant-config.json"""
        config_path = os.path.join(self.project_root, '.assistant-config.json')
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r') as f:
                    config = json.load(f)
                    return config.get('embedding', {}).get('classification', {})
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Could not load config: {e}")
        return {}

    def is_core_file(self, filepath: str) -> bool:
        """
        Determine if a file is a core file using multiple heuristics.

        Returns True if the file is considered core to the application.
        """
        relative_path = os.path.relpath(filepath, self.project_root)
        posix_path = Path(relative_path).as_posix()

        # Check explicit non-core patterns first (these take precedence)
        for pattern in self.noncore_patterns:
            if fnmatch.fnmatch(posix_path, pattern):
                return False

        # Check explicit core patterns
        for pattern in self.core_patterns:
            if fnmatch.fnmatch(posix_path, pattern):
                return True

        # Apply heuristics for unmatched files
        return self._apply_heuristics(filepath, posix_path)

    def _apply_heuristics(self, filepath: str, posix_path: str) -> bool:
        """Apply heuristic rules to classify a file."""

        # File extension heuristics
        ext = Path(filepath).suffix

        # Core file extensions
        core_extensions = {'.vue', '.jsx', '.tsx'}
        if ext in core_extensions:
            # Vue/React components are usually core unless in specific directories
            if not any(x in posix_path for x in ['test', 'mock', 'example', 'demo']):
                return True

        # Path depth heuristics
        depth = posix_path.count('/')

        # Very deep files (6+ levels) are often specific implementations
        if depth > 6:
            return False

        # Check path components for core indicators
        path_parts = posix_path.lower().split('/')

        # Core indicators in path
        core_indicators = {
            'src', 'lib', 'core', 'app', 'components', 'views', 'pages',
            'services', 'api', 'store', 'models', 'controllers', 'utils',
            'composables', 'hooks', 'middleware'
        }

        # Non-core indicators in path
        noncore_indicators = {
            'test', 'tests', 'spec', 'mock', 'mocks', 'fixture', 'fixtures',
            'example', 'examples', 'demo', 'demos', 'docs', 'documentation',
            'scripts', 'tools', 'build', 'config', 'dist'
        }

        # Check for non-core indicators
        if any(indicator in path_parts for indicator in noncore_indicators):
            return False

        # Check for core indicators
        if any(indicator in path_parts for indicator in core_indicators):
            return True

        # Default: files at moderate depth (2-4) are likely core
        if 2 <= depth <= 4:
            return True

        return False

    def calculate_centrality_score(self, filepath: str, metadata: Optional[Dict] = None) -> float:
        """
        Calculate a centrality score (0-1) indicating how "core" a file is.
        Higher scores mean more central/important to the codebase.

        Args:
            filepath: Path to the file
            metadata: Optional metadata (chunk_count, import_count, etc.)
        """
        score = 0.5  # Start with neutral score

        relative_path = os.path.relpath(filepath, self.project_root)
        posix_path = Path(relative_path).as_posix()

        # 1. Pattern matching bonus/penalty
        is_core = self.is_core_file(filepath)
        if is_core:
            score += 0.3
        else:
            score -= 0.2

        # 2. Path depth scoring
        depth = posix_path.count('/')
        if 2 <= depth <= 4:
            score += 0.1
        elif depth > 6:
            score -= 0.15

        # 3. Metadata-based scoring
        if metadata:
            # Multiple chunks indicate complex, important file
            chunk_count = metadata.get('chunk_count', 0)
            if chunk_count >= 5:
                score += 0.15
            elif chunk_count >= 3:
                score += 0.1

            # High search relevance
            search_score = metadata.get('score', 0)
            if search_score > 0.8:
                score += 0.1

            # File imported by many others
            import_count = metadata.get('import_count', 0)
            if import_count > 10:
                score += 0.15
            elif import_count > 5:
                score += 0.1

        # 4. File type bonus
        ext = Path(filepath).suffix
        if ext in {'.vue', '.jsx', '.tsx'}:
            score += 0.05
        elif ext in {'.js', '.ts', '.py'}:
            score += 0.03

        # Clamp to 0-1 range
        return max(0.0, min(1.0, score))

    def classify_search_results(self, results: List[Dict]) -> List[Dict]:
        """
        Add core classification to search results and sort by importance.

        Args:
            results: List of search results with 'path' and optional metadata

        Returns:
            Results with added 'is_core' and 'centrality_score' fields, sorted by relevance
        """
        classified = []

        for result in results:
            filepath = result['path']

            # Add classification
            result['is_core'] = self.is_core_file(filepath)
            result['centrality_score'] = self.calculate_centrality_score(filepath, result)

            # Adjust final score based on core classification
            if 'score' in result:
                original_score = result['score']
                # Boost core files
                if result['is_core']:
                    result['adjusted_score'] = original_score * 1.2 + result['centrality_score'] * 0.1
                else:
                    result['adjusted_score'] = original_score * 0.9
            else:
                result['adjusted_score'] = result['centrality_score']

            classified.append(result)

        # Sort by adjusted score
        classified.sort(key=lambda x: x.get('adjusted_score', 0), reverse=True)

        return classified

    def get_core_files(self, all_files: List[str]) -> List[str]:
        """Filter a list of files to only core files."""
        return [f for f in all_files if self.is_core_file(f)]

    def get_file_statistics(self, all_files: List[str]) -> Dict:
        """Get statistics about core vs non-core files."""
        core_files = []
        noncore_files = []

        for filepath in all_files:
            if self.is_core_file(filepath):
                core_files.append(filepath)
            else:
                noncore_files.append(filepath)

        # Categorize by type
        core_by_type = {}
        noncore_by_type = {}

        for filepath in core_files:
            ext = Path(filepath).suffix
            core_by_type[ext] = core_by_type.get(ext, 0) + 1

        for filepath in noncore_files:
            ext = Path(filepath).suffix
            noncore_by_type[ext] = noncore_by_type.get(ext, 0) + 1

        return {
            'total_files': len(all_files),
            'core_files': len(core_files),
            'noncore_files': len(noncore_files),
            'core_percentage': len(core_files) / len(all_files) * 100 if all_files else 0,
            'core_by_type': core_by_type,
            'noncore_by_type': noncore_by_type
        }

    def suggest_config_patterns(self, all_files: List[str]) -> Dict[str, List[str]]:
        """
        Analyze files and suggest patterns for .assistant-config.json
        Helps users customize core classification for their project.
        """
        # Find common directory patterns
        core_dirs = set()
        noncore_dirs = set()

        for filepath in all_files:
            relative_path = os.path.relpath(filepath, self.project_root)
            parts = Path(relative_path).parts

            if len(parts) > 1:
                first_dir = parts[0]
                if self.is_core_file(filepath):
                    core_dirs.add(first_dir)
                else:
                    noncore_dirs.add(first_dir)

        # Generate pattern suggestions
        core_suggestions = [f"{d}/**/*" for d in sorted(core_dirs)]
        noncore_suggestions = [f"{d}/**/*" for d in sorted(noncore_dirs)]

        return {
            'core_patterns': core_suggestions,
            'non_core_patterns': noncore_suggestions,
            'config_example': {
                'embedding': {
                    'classification': {
                        'core_patterns': core_suggestions[:10],
                        'non_core_patterns': noncore_suggestions[:10]
                    }
                }
            }
        }


def integrate_with_search(project_root: str, query: str, results: List[Dict]) -> List[Dict]:
    """
    Example integration: Classify and re-rank search results.

    Usage:
        from embedding_service import semantic_search
        from core_classifier import integrate_with_search

        results = semantic_search(project_root, "user auth")
        ranked_results = integrate_with_search(project_root, "user auth", results)
    """
    classifier = CoreClassifier(project_root)
    return classifier.classify_search_results(results)


# Example usage and testing
if __name__ == '__main__':
    # Example: Classify files in a project
    project_root = "/path/to/your/project"

    classifier = CoreClassifier(project_root)

    # Test some paths
    test_paths = [
        "src/components/UserProfile.vue",
        "src/services/auth.js",
        "tests/unit/auth.test.js",
        "src/utils/helpers.js",
        "config/webpack.config.js",
        "src/views/Dashboard.vue",
    ]

    print("File Classification:")
    print("-" * 60)
    for path in test_paths:
        is_core = classifier.is_core_file(path)
        score = classifier.calculate_centrality_score(path)
        status = "CORE" if is_core else "NON-CORE"
        print(f"{status:10} | Score: {score:.2f} | {path}")

    print("\n" + "=" * 60)

    # Example: Classify search results
    mock_results = [
        {'path': 'src/components/LoginForm.vue', 'score': 0.92, 'chunk_count': 4},
        {'path': 'tests/unit/login.test.js', 'score': 0.88, 'chunk_count': 8},
        {'path': 'src/services/auth.js', 'score': 0.85, 'chunk_count': 6},
        {'path': 'examples/login-example.js', 'score': 0.75, 'chunk_count': 2},
    ]

    classified = classifier.classify_search_results(mock_results)

    print("\nClassified Search Results (sorted by importance):")
    print("-" * 60)
    for i, result in enumerate(classified, 1):
        print(f"{i}. {result['path']}")
        print(f"   Original Score: {result['score']:.2f}")
        print(f"   Centrality: {result['centrality_score']:.2f}")
        print(f"   Adjusted Score: {result['adjusted_score']:.2f}")
        print(f"   Core: {result['is_core']}")
        print()