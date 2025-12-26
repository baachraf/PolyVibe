# Changelog

All notable changes to PolyVibe will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Comprehensive README with features, screenshots, and installation guide
- MIT License for open-source distribution
- CONTRIBUTING.md, CODE_OF_CONDUCT.md, and SECURITY.md files
- Detailed documentation of token-efficient design philosophy
- Added `refine_prompt_context.png` screenshot showing preset templates
- Expanded documentation for preset system with built-in templates
- Added detailed documentation for project indexing and ChromaDB integration

### Changed
- Updated backend start command to `uvicorn main:app --reload --port 8001`
- Clarified that API keys are configured via UI only (no environment variables)
- Enhanced .gitignore with comprehensive patterns for Python and Node.js
- Updated requirements.txt with missing packages (openai, ptyprocess, pywinpty)
- Enhanced Development Note to clarify that architecture, design, and README were AI-generated

### Fixed
- Removed __pycache__ files from repository
- Corrected documentation about configuration methods

## [0.1.0] - 2025-12-12

### Added
- Initial release of PolyVibe AI Code Assistant
- Multi-provider LLM support (Gemini, DeepSeek, Qwen, GLM)
- File explorer and codebase management
- Intelligent chat interface with code block actions
- Context enhancement with embedding-based search
- Integrated terminal and git tools
- Session management and preset system

### Development Notes
- Built using vibecoding with DeepSeek and Gemini 2.5 models
- Designed with token efficiency for targeted file modifications
- Opportunities for improvement in terminal usage and context suggestions

---

*Changelog generated automatically based on git history.*
