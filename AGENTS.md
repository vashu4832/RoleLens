# Working on RoleLens

- Target Python 3.11 and Streamlit. Run from the directory containing app.py.
- Keep provider calls in core. Render untrusted text using escaped components and preserve document provenance.
- Require explicit consent before remote analysis. Never log documents, keys or raw provider errors. Use synthetic data for tests.
- Keep retrieval distinct from evidence validation. Never use similarity or a model-supplied percentage as the alignment score.
- Run `python -m pytest -q`, `python -m ruff check .`, and `python -m ruff format --check .` after changes. Check the demo in a browser for UI changes.
- Do not stage environment files, secrets, uploads, exports or local runtime directories. Review the package allowlist when adding files.
