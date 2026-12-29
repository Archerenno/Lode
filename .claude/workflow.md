# Workflow settings

- Team: solo
- Backlog: on
- Check: PY="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/Scripts/python.exe"; [ -x "$PY" ] || PY=python; "$PY" -m pytest -q
