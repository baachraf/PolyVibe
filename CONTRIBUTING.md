# Contributing to PolyVibe

Thank you for your interest in contributing to PolyVibe! This document provides guidelines and instructions for contributing.

## Code of Conduct

By participating in this project, you agree to maintain a respectful and inclusive environment for everyone.

## How Can I Contribute?

### Reporting Bugs
- **Use GitHub Issues**: Check if the bug has already been reported
- **Provide details**: Include steps to reproduce, expected vs actual behavior, screenshots if applicable
- **Environment info**: OS, Python/Node versions, browser details

### Suggesting Features
- **Check existing issues**: See if the feature has already been suggested
- **Explain the use case**: How would this feature help users?
- **Consider implementation**: If you have ideas on how to implement, share them!

### Code Contributions
1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Make your changes**
4. **Commit with descriptive messages**: `git commit -m ''Add amazing feature''`
5. **Push to your fork**: `git push origin feature/amazing-feature`
6. **Open a Pull Request**

## Development Setup

### Backend (Python/FastAPI)
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8001
```

### Frontend (Vue 3/Vite)
```bash
cd frontend
npm install
npm run dev
```

## Coding Guidelines

### Python/Backend
- Follow [PEP 8](https://www.python.org/dev/peps/pep-0008/) style guide
- Use type hints where appropriate
- Write docstrings for public functions and classes
- Keep functions focused and small
- Use FastAPI patterns as seen in existing code

### Vue/Frontend
- Use Vue 3 Composition API with `<script setup>` syntax
- Follow existing component structure patterns
- Use TypeScript when possible (future goal)
- Keep components focused and reusable
- Use proper Vue reactivity patterns

### Git Commit Messages
- Use present tense: "Add feature" not "Added feature"
- Keep first line under 50 characters
- Reference issues: `Fix #123: Handle edge case in file parsing`
- Use conventional commits if possible:
  - `feat:` New feature
  - `fix:` Bug fix
  - `docs:` Documentation only
  - `style:` Formatting, missing semicolons, etc.
  - `refactor:` Code change that neither fixes bug nor adds feature
  - `test:` Adding missing tests
  - `chore:` Changes to build process, tools, etc.

## Areas for Improvement

Based on the original development notes, these areas are particularly ripe for contributions:

### Terminal Enhancement
- Improve terminal integration and usability
- Add command history and autocomplete
- Better integration with system shell

### Context Suggestions
- More intelligent file/context recommendations
- Semantic understanding of code relationships
- Predictive context loading

### Performance
- Token usage optimization
- Caching strategies
- Faster embeddings and searches

### New Features
- Additional LLM provider integrations
- Plugin system for custom tools
- Enhanced code editing capabilities

## Pull Request Process

1. **Ensure tests pass**: Run existing tests and add new ones for your changes
2. **Update documentation**: Update README, docstrings, or other docs as needed
3. **Follow style guidelines**: Code should match existing patterns
4. **Keep PRs focused**: One feature/fix per PR when possible
5. **Respond to feedback**: Be open to suggestions and discussions

## Testing

- Write unit tests for new backend functionality
- Test frontend components when possible
- Manual testing of the full workflow is encouraged
- Consider edge cases and error handling

## Questions?

Feel free to open an issue with questions about contributing or development setup. We''re here to help!

---

*This contributing guide was inspired by many open-source projects. Thank you to all the contributors who make open-source software better!*
