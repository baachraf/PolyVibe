# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.x.x   | :white_check_mark: |

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub issues.**

If you discover a security vulnerability, please send an email to the project maintainers.
All security vulnerabilities will be promptly addressed.

When reporting a vulnerability, please include:

- A description of the vulnerability
- Steps to reproduce
- Potential impact
- Any suggested mitigations (if known)

## Security Considerations

### API Keys
- API keys are stored locally in `.polyvibe` user storage
- No API keys are transmitted to external servers (except to the respective LLM providers)
- Users should keep their `.polyvibe` directory secure

### File System Access
- PolyVibe requires read/write access to your project directories
- Only files within the selected project root are accessed
- Users should only grant access to trusted projects

### Network Communication
- Backend runs locally on `127.0.0.1:8001`
- Frontend runs locally on `localhost:5173`
- No external network calls except to configured LLM APIs

### Dependencies
- Regular dependency updates are recommended
- Use `pip install -r requirements.txt` to get latest compatible versions
- Frontend dependencies are managed via `npm` with version locking

## Best Practices for Users

1. **Keep API keys secure**: Don''t share your `.polyvibe` directory
2. **Regular updates**: Update dependencies when new versions are available
3. **Project isolation**: Only open trusted project directories
4. **Monitor token usage**: Be aware of token costs when using commercial LLM APIs

## Response Time

We aim to:
- Acknowledge security reports within 48 hours
- Provide a more detailed response within 5 business days
- Address critical vulnerabilities as quickly as possible

Thank you for helping keep PolyVibe and its users secure!
