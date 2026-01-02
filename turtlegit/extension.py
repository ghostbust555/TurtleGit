"""Nautilus extension providing Git context menu items."""

import gi
gi.require_version("Nautilus", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Nautilus, GObject

from turtlegit.git.repository import GitRepository


class TurtleGitExtension(GObject.GObject, Nautilus.MenuProvider):
    """Main Nautilus extension providing Git context menu items.

    This extension adds a "TurtleGit" submenu to the context menu when
    right-clicking in a Git repository. The submenu contains items for
    common Git operations like fetch, pull, commit, and switching branches.
    """

    def __init__(self):
        super().__init__()

    def _get_directory_path(self, file_info) -> str:
        """Get directory path from a Nautilus file info object.

        Args:
            file_info: NautilusFileInfo object.

        Returns:
            Directory path string.
        """
        location = file_info.get_location()
        if location is None:
            return None

        path = location.get_path()
        if path is None:
            return None

        if file_info.is_directory():
            return path
        else:
            parent = file_info.get_parent_location()
            return parent.get_path() if parent else None

    def _create_menu_items(self, path: str) -> list:
        """Create TurtleGit menu items for a directory.

        Args:
            path: Directory path.

        Returns:
            List containing the TurtleGit menu item (or empty list).
        """
        # Check if we're in a git repository
        if not GitRepository.is_git_repository(path):
            return []

        # Create TurtleGit submenu
        top_menu = Nautilus.MenuItem(
            name="TurtleGit::MainMenu",
            label="TurtleGit",
            tip="Git operations"
        )

        submenu = Nautilus.Menu()
        top_menu.set_submenu(submenu)

        # Get repo info for display
        repo_root = GitRepository.find_repo_root(path)
        repo = GitRepository(repo_root) if repo_root else None
        current_branch = repo.get_current_branch() if repo else None

        # Branch info item (disabled, just for display)
        if current_branch:
            branch_info = Nautilus.MenuItem(
                name="TurtleGit::BranchInfo",
                label=f"Branch: {current_branch}",
                tip="Current branch"
            )
            # Make it look like a header by not connecting activate
            submenu.append_item(branch_info)

            # Separator (using a disabled item)
            sep = Nautilus.MenuItem(
                name="TurtleGit::Sep1",
                label="─────────────",
                tip=""
            )
            submenu.append_item(sep)

        # Fetch item
        fetch_item = Nautilus.MenuItem(
            name="TurtleGit::Fetch",
            label="Fetch",
            tip="Fetch from remote repository"
        )
        fetch_item.connect("activate", self._on_fetch_activate, path)
        submenu.append_item(fetch_item)

        # Pull item
        pull_item = Nautilus.MenuItem(
            name="TurtleGit::Pull",
            label="Pull",
            tip="Pull from remote repository"
        )
        pull_item.connect("activate", self._on_pull_activate, path)
        submenu.append_item(pull_item)

        # Push item
        push_item = Nautilus.MenuItem(
            name="TurtleGit::Push",
            label="Push",
            tip="Push to remote repository"
        )
        push_item.connect("activate", self._on_push_activate, path)
        submenu.append_item(push_item)

        # Separator
        sep2 = Nautilus.MenuItem(
            name="TurtleGit::Sep2",
            label="─────────────",
            tip=""
        )
        submenu.append_item(sep2)

        # Commit item
        commit_item = Nautilus.MenuItem(
            name="TurtleGit::Commit",
            label="Commit...",
            tip="Open commit dialog"
        )
        commit_item.connect("activate", self._on_commit_activate, path)
        submenu.append_item(commit_item)

        # Switch Branch item
        branch_item = Nautilus.MenuItem(
            name="TurtleGit::SwitchBranch",
            label="Switch Branch...",
            tip="Switch to another branch"
        )
        branch_item.connect("activate", self._on_branch_activate, path)
        submenu.append_item(branch_item)

        # Separator before About
        sep3 = Nautilus.MenuItem(
            name="TurtleGit::Sep3",
            label="─────────────",
            tip=""
        )
        submenu.append_item(sep3)

        # About item
        about_item = Nautilus.MenuItem(
            name="TurtleGit::About",
            label="About TurtleGit",
            tip="Show version information"
        )
        about_item.connect("activate", self._on_about_activate, path)
        submenu.append_item(about_item)

        return [top_menu]

    def get_file_items(self, files: list) -> list:
        """Generate menu items for file/folder right-click.

        This is called by Nautilus when the user right-clicks on selected files.

        Args:
            files: List of selected NautilusFileInfo objects.

        Returns:
            List of NautilusMenuItem objects.
        """
        if not files:
            return []

        # Get the first selected file's location
        file_info = files[0]
        path = self._get_directory_path(file_info)

        if not path:
            return []

        return self._create_menu_items(path)

    def get_background_items(self, current_folder) -> list:
        """Generate menu items for background (empty space) right-click.

        This is called by Nautilus when the user right-clicks on the
        background of a directory view.

        Args:
            current_folder: NautilusFileInfo for the current directory.

        Returns:
            List of NautilusMenuItem objects.
        """
        path = self._get_directory_path(current_folder)

        if not path:
            return []

        return self._create_menu_items(path)

    def _on_fetch_activate(self, menu_item, path):
        """Handle Fetch menu item activation."""
        from turtlegit.ui.dialogs import run_git_fetch_dialog
        run_git_fetch_dialog(path)

    def _on_pull_activate(self, menu_item, path):
        """Handle Pull menu item activation."""
        from turtlegit.ui.dialogs import run_git_pull_dialog
        run_git_pull_dialog(path)

    def _on_push_activate(self, menu_item, path):
        """Handle Push menu item activation."""
        from turtlegit.ui.dialogs import run_git_push_dialog
        run_git_push_dialog(path)

    def _on_commit_activate(self, menu_item, path):
        """Handle Commit menu item activation."""
        from turtlegit.ui.commit_dialog import run_commit_dialog
        run_commit_dialog(path)

    def _on_branch_activate(self, menu_item, path):
        """Handle Branch switch menu item activation."""
        try:
            from turtlegit.ui.branch_dialog import run_branch_dialog
            run_branch_dialog(path)
        except Exception as e:
            import traceback
            from turtlegit.ui.dialogs import show_error
            show_error("Error", f"Failed to open branch dialog:\n{e}\n\n{traceback.format_exc()}")

    def _on_about_activate(self, menu_item, path):
        """Handle About menu item activation."""
        from turtlegit.ui.about_dialog import show_about_dialog
        show_about_dialog()
