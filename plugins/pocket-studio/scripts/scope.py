"""Is this folder a game project? The hooks stay silent everywhere else."""
from pathlib import Path


def _is_game(folder: Path) -> bool:
    return (folder / ".studio").is_dir() or (folder / "ProjectSettings" / "ProjectVersion.txt").is_file()


def in_game_project(cwd: str) -> bool:
    """True in a studio or Unity project: `cwd`, a folder above it, or a Unity project directly inside it.
    The home folder's own ~/.pocket-studio data never counts. An unreadable or missing cwd counts as a game
    project, so a safety gate is never lost to an error."""
    try:
        here = Path(cwd).resolve(strict=True)
        if any(_is_game(p) for p in (here, *here.parents)):
            return True
        return any(_is_game(c) for c in here.iterdir() if c.is_dir() and not c.name.startswith("."))
    except (OSError, TypeError, ValueError):
        return True


def is_empty(cwd: str) -> bool:
    """A folder with nothing but hidden entries: probably the start of something new."""
    try:
        return not any(not c.name.startswith(".") for c in Path(cwd).iterdir())
    except (OSError, TypeError, ValueError):
        return False
