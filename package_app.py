"""Build a portable source archive from an allowlist. No runtime state or secrets."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
FILES = [
    ".env.example",
    ".gitignore",
    ".streamlit/config.toml",
    "README.md",
    "AGENTS.md",
    "app.py",
    "requirements.txt",
    "pyproject.toml",
    "package_app.py",
    "static/Manrope.ttf",
    "static/Manrope-OFL.txt",
]


def build():
    paths = [ROOT / name for name in FILES]
    for folder in ("core", "tests", "ui"):
        paths.extend(sorted((ROOT / folder).rglob("*.py")))
    target = ROOT / "RoleLens.zip"
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, path.relative_to(ROOT))
    with ZipFile(target) as archive:
        assert archive.testzip() is None
    print(f"Packaged {len(paths)} files into {target.name}")


if __name__ == "__main__":
    build()
