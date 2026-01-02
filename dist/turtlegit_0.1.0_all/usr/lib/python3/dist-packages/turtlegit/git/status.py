"""Git status parsing for staged and unstaged files."""

from dataclasses import dataclass
from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    from .repository import GitRepository


@dataclass
class StatusEntry:
    """Represents a file's git status."""
    filepath: str
    status: str
    is_staged: bool
    is_unstaged: bool

    @property
    def status_text(self) -> str:
        """Human-readable status description."""
        status_map = {
            "A": "Added",
            "M": "Modified",
            "D": "Deleted",
            "R": "Renamed",
            "C": "Copied",
            "?": "Untracked",
            "!": "Ignored",
            "U": "Unmerged",
        }
        return status_map.get(self.status, self.status)


class RepositoryStatus:
    """Parse and represent git status output."""

    def __init__(self, repo: "GitRepository"):
        """Initialize with a repository.

        Args:
            repo: GitRepository instance to get status from.
        """
        self.repo = repo
        self._staged: List[StatusEntry] = []
        self._unstaged: List[StatusEntry] = []
        self._refresh()

    def _refresh(self):
        """Refresh status from git."""
        result = self.repo._run_git("status", "--porcelain=v1")
        if not result.success:
            return

        self._staged = []
        self._unstaged = []

        for line in result.stdout.split("\n"):
            if not line or len(line) < 3:
                continue

            index_status = line[0]
            worktree_status = line[1]
            filepath = line[3:]

            # Git wraps paths with spaces in quotes - strip them
            if filepath.startswith('"') and filepath.endswith('"'):
                filepath = filepath[1:-1]
                # Also unescape any escaped characters
                filepath = filepath.replace('\\"', '"').replace('\\\\', '\\')

            # Handle renamed files (format: "R  old -> new")
            if " -> " in filepath:
                filepath = filepath.split(" -> ")[1]
                # Strip quotes from the new path too
                if filepath.startswith('"') and filepath.endswith('"'):
                    filepath = filepath[1:-1]
                    filepath = filepath.replace('\\"', '"').replace('\\\\', '\\')

            # Staged changes (index has changes)
            if index_status in ("A", "M", "D", "R", "C"):
                self._staged.append(StatusEntry(
                    filepath=filepath,
                    status=index_status,
                    is_staged=True,
                    is_unstaged=False
                ))

            # Unstaged changes (worktree has changes)
            if worktree_status in ("M", "D"):
                self._unstaged.append(StatusEntry(
                    filepath=filepath,
                    status=worktree_status,
                    is_staged=False,
                    is_unstaged=True
                ))

            # Untracked files
            if index_status == "?" and worktree_status == "?":
                self._unstaged.append(StatusEntry(
                    filepath=filepath,
                    status="?",
                    is_staged=False,
                    is_unstaged=True
                ))

            # Unmerged files (conflicts)
            if index_status == "U" or worktree_status == "U":
                self._unstaged.append(StatusEntry(
                    filepath=filepath,
                    status="U",
                    is_staged=False,
                    is_unstaged=True
                ))

    @property
    def staged_files(self) -> List[StatusEntry]:
        """Get list of staged files."""
        return self._staged

    @property
    def unstaged_files(self) -> List[StatusEntry]:
        """Get list of unstaged files (including untracked)."""
        return self._unstaged

    @property
    def has_staged(self) -> bool:
        """Check if there are any staged changes."""
        return len(self._staged) > 0

    @property
    def has_unstaged(self) -> bool:
        """Check if there are any unstaged changes."""
        return len(self._unstaged) > 0

    def refresh(self):
        """Refresh status from repository."""
        self._refresh()
