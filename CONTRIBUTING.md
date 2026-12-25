# Contributing to DocuMind AI

Thanks for your interest in improving DocuMind AI.

## Getting started

1. Fork the repository and clone your fork.
2. Create a branch: `git checkout -b fix/short-description`
3. Install backend deps from `requirements-backend.txt` (see README).
4. Run the tests before opening a pull request: `python -m pytest tests/ -q`

## Pull requests

- Keep each pull request focused on one change.
- Describe what changed and how you tested it.
- Do not commit secrets: copy `.env.example` to `.env` and keep `.env` local.
- Match the existing code style (small functions, clear names, docstrings
  for public helpers).

## Reporting bugs

Open an issue with the steps to reproduce, what you expected, and what
actually happened. Please remove any API keys or personal data from logs
and screenshots before posting.
