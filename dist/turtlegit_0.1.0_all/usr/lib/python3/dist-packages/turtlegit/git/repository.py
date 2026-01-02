"""Git repository wrapper class for executing git commands."""

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, List


@dataclass
class GitResult:
    """Result of a git command execution."""
    success: bool
    stdout: str
    stderr: str
    return_code: int


class GitRepository:
    """Wrapper class for Git operations on a repository."""

    def __init__(self, path: str):
        """Initialize with repository path.

        Args:
            path: Path to the repository root or any directory within it.
        """
        self.path = Path(path)

    @classmethod
    def is_git_repository(cls, path: str) -> bool:
        """Check if path is inside a git repository.

        Args:
            path: Directory path to check.

        Returns:
            True if path is inside a git repository.
        """
        try:
            result = subprocess.run(
                ["git", "rev-parse", "--git-dir"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except (subprocess.SubprocessError, OSError):
            return False

    @classmethod
    def find_repo_root(cls, path: str) -> Optional[str]:
        """Find the root directory of the git repository containing path.

        Args:
            path: Directory path to search from.

        Returns:
            Repository root path, or None if not in a repository.
        """
        try:
            result = subprocess.run(
                ["git", "rev-parse", "--show-toplevel"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except (subprocess.SubprocessError, OSError):
            pass
        return None

    def _run_git(self, *args, timeout: int = 30) -> GitResult:
        """Execute a git command and return the result.

        Args:
            *args: Git command arguments (without 'git' prefix).
            timeout: Command timeout in seconds.

        Returns:
            GitResult with command output.
        """
        try:
            result = subprocess.run(
                ["git"] + list(args),
                cwd=self.path,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            return GitResult(
                success=result.returncode == 0,
                stdout=result.stdout,
                stderr=result.stderr,
                return_code=result.returncode
            )
        except subprocess.TimeoutExpired:
            return GitResult(False, "", "Operation timed out", -1)
        except OSError as e:
            return GitResult(False, "", str(e), -1)

    def fetch(self, remote: str = "origin") -> GitResult:
        """Fetch from remote repository.

        Args:
            remote: Remote name to fetch from.

        Returns:
            GitResult with fetch output.
        """
        return self._run_git("fetch", remote, "--prune", timeout=120)

    def pull(self, remote: str = "origin", branch: Optional[str] = None) -> GitResult:
        """Pull from remote repository.

        Args:
            remote: Remote name to pull from.
            branch: Branch to pull (uses current if not specified).

        Returns:
            GitResult with pull output.
        """
        args = ["pull", remote]
        if branch:
            args.append(branch)
        return self._run_git(*args, timeout=120)

    def commit(self, message: str) -> GitResult:
        """Create a commit with the staged changes.

        Args:
            message: Commit message.

        Returns:
            GitResult with commit output.
        """
        return self._run_git("commit", "-m", message)

    def push(self, remote: str = "origin", branch: Optional[str] = None) -> GitResult:
        """Push to remote repository.

        Args:
            remote: Remote name to push to.
            branch: Branch to push (uses current if not specified).

        Returns:
            GitResult with push output.
        """
        args = ["push", remote]
        if branch:
            args.append(branch)
        return self._run_git(*args, timeout=120)

    def get_branches(self, include_remote: bool = False) -> List[str]:
        """Get list of branches.

        Args:
            include_remote: Include remote branches if True.

        Returns:
            List of branch names.
        """
        args = ["branch", "--format=%(refname:short)"]
        if include_remote:
            args.append("-a")
        result = self._run_git(*args)
        if result.success:
            branches = []
            for b in result.stdout.strip().split("\n"):
                b = b.strip()
                if b and not b.startswith("origin/HEAD"):
                    branches.append(b)
            return branches
        return []

    def get_current_branch(self) -> Optional[str]:
        """Get the current branch name.

        Returns:
            Current branch name, or None if detached HEAD.
        """
        result = self._run_git("branch", "--show-current")
        return result.stdout.strip() if result.success and result.stdout.strip() else None

    def checkout(self, branch: str) -> GitResult:
        """Switch to a branch.

        Args:
            branch: Branch name to switch to.

        Returns:
            GitResult with checkout output.
        """
        return self._run_git("checkout", branch)

    def stage_file(self, filepath: str) -> GitResult:
        """Stage a file for commit.

        Args:
            filepath: Path to file (relative to repo root).

        Returns:
            GitResult with add output.
        """
        return self._run_git("add", "--", filepath)

    def unstage_file(self, filepath: str) -> GitResult:
        """Unstage a file.

        Args:
            filepath: Path to file (relative to repo root).

        Returns:
            GitResult with reset output.
        """
        return self._run_git("reset", "HEAD", "--", filepath)

    def revert_file(self, filepath: str, staged: bool = False) -> GitResult:
        """Revert changes to a file.

        Args:
            filepath: Path to file (relative to repo root).
            staged: If True, also unstage the file first.

        Returns:
            GitResult with checkout output.
        """
        if staged:
            # First unstage, then revert
            unstage_result = self.unstage_file(filepath)
            if not unstage_result.success:
                return unstage_result
        return self._run_git("checkout", "HEAD", "--", filepath)

    def get_diff(self, filepath: str, staged: bool = False) -> GitResult:
        """Get diff for a file.

        Args:
            filepath: Path to file (relative to repo root).
            staged: If True, show staged diff.

        Returns:
            GitResult with diff output.
        """
        args = ["diff"]
        if staged:
            args.append("--cached")
        args.extend(["--", filepath])
        return self._run_git(*args)

    def get_remote_url(self, remote: str = "origin") -> Optional[str]:
        """Get the URL for a remote.

        Args:
            remote: Remote name.

        Returns:
            Remote URL or None.
        """
        result = self._run_git("remote", "get-url", remote)
        return result.stdout.strip() if result.success else None
