"""Branch switcher dialog with filterable dropdown."""

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GObject

from turtlegit.git.repository import GitRepository


class BranchItem(GObject.GObject):
    """GObject wrapper for branch names."""

    # Note: No __gtype_name__ to avoid registration conflicts when Nautilus reloads

    def __init__(self, name: str, is_current: bool = False, is_remote: bool = False):
        super().__init__()
        self._name = name
        self._is_current = is_current
        self._is_remote = is_remote

    @GObject.Property(type=str)
    def name(self) -> str:
        return self._name

    @GObject.Property(type=bool, default=False)
    def is_current(self) -> bool:
        return self._is_current

    @GObject.Property(type=bool, default=False)
    def is_remote(self) -> bool:
        return self._is_remote


class BranchDialog(Gtk.Window):
    """Branch switcher dialog with filterable list."""

    def __init__(self, repo_path: str):
        """Create branch dialog for repository.

        Args:
            repo_path: Path to repository root.
        """
        super().__init__(title="Switch Branch")

        self.repo = GitRepository(repo_path)
        self.current_branch = self.repo.get_current_branch()

        self.set_default_size(600, 550)
        self.set_modal(True)

        # Main box
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        main_box.set_margin_top(16)
        main_box.set_margin_bottom(16)
        main_box.set_margin_start(16)
        main_box.set_margin_end(16)
        self.set_child(main_box)

        # Current branch label
        current_label = Gtk.Label()
        current_label.set_markup(f"Current branch: <b>{self.current_branch or '(detached HEAD)'}</b>")
        current_label.set_xalign(0)
        main_box.append(current_label)

        # Search entry for filtering
        self.search_entry = Gtk.SearchEntry()
        self.search_entry.props.placeholder_text = "Type to filter branches..."
        self.search_entry.connect("search-changed", self._on_search_changed)
        main_box.append(self.search_entry)

        # Create branch list with filter
        self._setup_branch_list()

        branch_scroll = Gtk.ScrolledWindow()
        branch_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        branch_scroll.set_vexpand(True)
        branch_scroll.set_child(self.branch_list)
        main_box.append(branch_scroll)

        # Button bar
        button_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        button_box.set_halign(Gtk.Align.END)
        button_box.set_margin_top(8)

        cancel_btn = Gtk.Button(label="Cancel")
        cancel_btn.connect("clicked", lambda b: self.close())
        button_box.append(cancel_btn)

        self.switch_btn = Gtk.Button(label="Switch")
        self.switch_btn.add_css_class("suggested-action")
        self.switch_btn.connect("clicked", self._on_switch_clicked)
        button_box.append(self.switch_btn)

        main_box.append(button_box)

        # Handle double-click to switch
        gesture = Gtk.GestureClick.new()
        gesture.set_button(1)
        gesture.connect("released", self._on_double_click)
        self.branch_list.add_controller(gesture)

    def _setup_branch_list(self):
        """Setup the filterable branch list."""
        # Create model with all branches
        self._all_branches = Gio.ListStore.new(BranchItem)

        branches = self.repo.get_branches(include_remote=True)
        for branch in sorted(branches):
            is_current = branch == self.current_branch
            is_remote = branch.startswith("origin/") or branch.startswith("remotes/")
            self._all_branches.append(BranchItem(branch, is_current, is_remote))

        # Create filter
        self._filter = Gtk.CustomFilter.new(self._filter_func, None)
        self._filter_model = Gtk.FilterListModel.new(self._all_branches, self._filter)

        # Create selection
        self._selection = Gtk.SingleSelection.new(self._filter_model)

        # Create factory
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self._on_factory_setup)
        factory.connect("bind", self._on_factory_bind)

        # Create ListView
        self.branch_list = Gtk.ListView.new(self._selection, factory)

    def _filter_func(self, item, user_data) -> bool:
        """Filter branches based on search text."""
        search_text = self.search_entry.get_text().lower()
        if not search_text:
            return True
        return search_text in item.name.lower()

    def _on_search_changed(self, entry):
        """Update filter when search text changes."""
        self._filter.changed(Gtk.FilterChange.DIFFERENT)

    def _on_factory_setup(self, factory, list_item):
        """Setup list item widget."""
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        box.set_margin_start(8)
        box.set_margin_end(8)
        box.set_margin_top(6)
        box.set_margin_bottom(6)

        icon = Gtk.Image()
        icon.set_pixel_size(16)
        box.append(icon)

        label = Gtk.Label()
        label.set_xalign(0)
        label.set_hexpand(True)
        box.append(label)

        current_badge = Gtk.Label(label="current")
        current_badge.add_css_class("dim-label")
        current_badge.set_visible(False)
        box.append(current_badge)

        list_item.set_child(box)

    def _on_factory_bind(self, factory, list_item):
        """Bind data to list item widget."""
        box = list_item.get_child()
        item = list_item.get_item()

        icon = box.get_first_child()
        label = icon.get_next_sibling()
        current_badge = label.get_next_sibling()

        # Set icon based on branch type
        if item.is_current:
            icon.set_from_icon_name("emblem-ok-symbolic")
        elif item.is_remote:
            icon.set_from_icon_name("network-server-symbolic")
        else:
            icon.set_from_icon_name("branch-symbolic")
            # Fallback if branch-symbolic not available
            if not icon.get_icon_name():
                icon.clear()

        # Set branch name with formatting
        if item.is_current:
            label.set_markup(f"<b>{item.name}</b>")
        elif item.is_remote:
            label.set_markup(f"<span foreground='#888888'>{item.name}</span>")
        else:
            label.set_text(item.name)

        # Show current badge
        current_badge.set_visible(item.is_current)

    def _on_double_click(self, gesture, n_press, x, y):
        """Handle double-click to switch branch."""
        if n_press == 2:
            self._on_switch_clicked(None)

    def _on_switch_clicked(self, button):
        """Handle Switch button click."""
        item = self._selection.get_selected_item()
        if not item:
            return

        if item.is_current:
            self.close()
            return

        # For remote branches, extract the branch name without origin/ prefix
        branch_name = item.name
        if branch_name.startswith("origin/"):
            branch_name = branch_name[7:]  # Remove "origin/" prefix
        elif branch_name.startswith("remotes/origin/"):
            branch_name = branch_name[15:]  # Remove "remotes/origin/" prefix

        result = self.repo.checkout(branch_name)
        if result.success:
            self.close()
        else:
            from turtlegit.ui.dialogs import show_error
            show_error("Switch Branch Failed", result.stderr)


def run_branch_dialog(path: str):
    """Open the branch dialog for the given path.

    Args:
        path: Path within a git repository.
    """
    repo_root = GitRepository.find_repo_root(path)
    if not repo_root:
        from turtlegit.ui.dialogs import show_error
        show_error("Not a Git Repository", "This directory is not part of a Git repository.")
        return

    dialog = BranchDialog(repo_root)
    dialog.present()
