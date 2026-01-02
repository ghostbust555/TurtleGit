"""Git commit dialog with staged/unstaged file lists."""

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GObject, Gdk

from turtlegit.git.repository import GitRepository
from turtlegit.git.status import RepositoryStatus, StatusEntry
from turtlegit.utils.async_runner import AsyncOperation


class FileItem(GObject.GObject):
    """GObject wrapper for file status entries (for ListView model)."""

    # Note: No __gtype_name__ to avoid registration conflicts when Nautilus reloads

    def __init__(self, entry: StatusEntry):
        super().__init__()
        self._entry = entry

    @GObject.Property(type=str)
    def filepath(self) -> str:
        return self._entry.filepath

    @GObject.Property(type=str)
    def status(self) -> str:
        return self._entry.status

    @GObject.Property(type=str)
    def status_text(self) -> str:
        return self._entry.status_text

    @property
    def entry(self) -> StatusEntry:
        return self._entry

    @property
    def is_staged(self) -> bool:
        return self._entry.is_staged


class CommitDialog(Gtk.Window):
    """Git commit dialog with staged/unstaged file lists."""

    def __init__(self, repo_path: str):
        """Create commit dialog for repository.

        Args:
            repo_path: Path to repository root.
        """
        super().__init__(title="Git Commit")

        self.repo = GitRepository(repo_path)
        self.status = RepositoryStatus(self.repo)

        self.set_default_size(1000, 800)
        self.set_modal(True)

        # Main vertical box
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        main_box.set_margin_top(12)
        main_box.set_margin_bottom(12)
        main_box.set_margin_start(12)
        main_box.set_margin_end(12)
        self.set_child(main_box)

        # Commit message area (at top)
        msg_label = Gtk.Label(label="Commit Message")
        msg_label.set_xalign(0)
        msg_label.add_css_class("heading")
        main_box.append(msg_label)

        self.message_view = Gtk.TextView()
        self.message_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.message_view.add_css_class("monospace")
        msg_scroll = Gtk.ScrolledWindow()
        msg_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        msg_scroll.set_min_content_height(80)
        msg_scroll.set_child(self.message_view)
        main_box.append(msg_scroll)

        # Staged files section
        staged_label = Gtk.Label(label="Staged Files")
        staged_label.set_xalign(0)
        staged_label.add_css_class("heading")
        main_box.append(staged_label)

        self._staged_model = Gio.ListStore.new(FileItem)
        self.staged_list = self._create_file_list(self._staged_model, is_staged=True)
        staged_scroll = Gtk.ScrolledWindow()
        staged_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        staged_scroll.set_min_content_height(120)
        staged_scroll.set_vexpand(True)
        staged_scroll.set_child(self.staged_list)
        main_box.append(staged_scroll)

        # Unstaged files section
        unstaged_label = Gtk.Label(label="Unstaged Files")
        unstaged_label.set_xalign(0)
        unstaged_label.add_css_class("heading")
        main_box.append(unstaged_label)

        self._unstaged_model = Gio.ListStore.new(FileItem)
        self.unstaged_list = self._create_file_list(self._unstaged_model, is_staged=False)
        unstaged_scroll = Gtk.ScrolledWindow()
        unstaged_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        unstaged_scroll.set_min_content_height(120)
        unstaged_scroll.set_vexpand(True)
        unstaged_scroll.set_child(self.unstaged_list)
        main_box.append(unstaged_scroll)

        # Button bar
        button_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        button_box.set_halign(Gtk.Align.END)
        button_box.set_margin_top(8)

        cancel_btn = Gtk.Button(label="Cancel")
        cancel_btn.connect("clicked", lambda b: self.close())
        button_box.append(cancel_btn)

        commit_btn = Gtk.Button(label="Commit")
        commit_btn.add_css_class("suggested-action")
        commit_btn.connect("clicked", self._on_commit_clicked)
        button_box.append(commit_btn)

        commit_push_btn = Gtk.Button(label="Commit and Push")
        commit_push_btn.add_css_class("suggested-action")
        commit_push_btn.connect("clicked", self._on_commit_push_clicked)
        button_box.append(commit_push_btn)

        main_box.append(button_box)

        # Populate file lists
        self._refresh_file_lists()

    def _create_file_list(self, model: Gio.ListStore, is_staged: bool) -> Gtk.ListView:
        """Create a ListView for files with context menu support.

        Args:
            model: ListStore model to use.
            is_staged: Whether this list shows staged files.

        Returns:
            Configured ListView widget.
        """
        # Create multi-selection model for shift/ctrl support
        selection = Gtk.MultiSelection.new(model)

        # Create factory for list items
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self._on_factory_setup)
        factory.connect("bind", self._on_factory_bind)

        # Create ListView
        listview = Gtk.ListView.new(selection, factory)

        # Add right-click gesture for context menu
        gesture = Gtk.GestureClick.new()
        gesture.set_button(3)  # Right mouse button
        gesture.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        gesture.connect("pressed", self._on_list_right_click, is_staged, selection, listview)
        listview.add_controller(gesture)

        return listview

    def _on_factory_setup(self, factory, list_item):
        """Setup list item widget."""
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        box.set_margin_start(8)
        box.set_margin_end(8)
        box.set_margin_top(4)
        box.set_margin_bottom(4)

        status_label = Gtk.Label()
        status_label.set_xalign(0)
        status_label.set_width_chars(10)
        status_label.add_css_class("dim-label")
        box.append(status_label)

        filepath_label = Gtk.Label()
        filepath_label.set_xalign(0)
        filepath_label.set_hexpand(True)
        filepath_label.set_ellipsize(3)  # PANGO_ELLIPSIZE_END
        box.append(filepath_label)

        list_item.set_child(box)

    def _on_factory_bind(self, factory, list_item):
        """Bind data to list item widget."""
        box = list_item.get_child()
        item = list_item.get_item()

        status_label = box.get_first_child()
        filepath_label = status_label.get_next_sibling()

        status_label.set_text(f"[{item.status_text}]")
        filepath_label.set_text(item.filepath)

    def _get_selected_items(self, selection) -> list:
        """Get all selected items from a MultiSelection model."""
        items = []
        bitset = selection.get_selection()
        model = selection.get_model()

        # Iterate through the bitset to get selected indices
        for i in range(bitset.get_size()):
            idx = bitset.get_nth(i)
            if idx < model.get_n_items():
                items.append(model.get_item(idx))
        return items

    def _get_item_index_at_y(self, listview, y) -> int:
        """Estimate which item index is at a given y position."""
        # Row height: 4px top margin + ~20px content + 4px bottom margin = ~28px
        row_height = 28
        return int(y // row_height)

    def _on_list_right_click(self, gesture, n_press, x, y, is_staged, selection, listview):
        """Handle right-click on file list for context menu."""
        model = selection.get_model()
        if model.get_n_items() == 0:
            return

        # Get current selection count
        current_selection = self._get_selected_items(selection)
        current_count = len(current_selection)

        # Calculate which item was clicked
        clicked_index = self._get_item_index_at_y(listview, y)
        clicked_index = max(0, min(clicked_index, model.get_n_items() - 1))

        # Right-click selection logic:
        # - If more than 1 item selected, keep the multi-selection
        # - If clicked item is already selected, keep current selection
        # - Otherwise, select the clicked item
        clicked_is_selected = selection.is_selected(clicked_index)

        if current_count <= 1 and not clicked_is_selected:
            selection.unselect_all()
            selection.select_item(clicked_index, False)

        # Get the final selection
        selected_items = self._get_selected_items(selection)
        if not selected_items:
            return

        is_multi = len(selected_items) > 1

        # Create menu model
        menu = Gio.Menu()

        # Show diff actions only for single selection
        if not is_multi:
            diff_section = Gio.Menu()
            diff_section.append("Show Diff", "win.show-diff")
            diff_section.append("Diff with Meld", "win.diff-meld")
            menu.append_section(None, diff_section)

        # Stage/Unstage actions
        stage_section = Gio.Menu()
        if is_staged:
            label = f"Unstage ({len(selected_items)} files)" if is_multi else "Unstage"
            stage_section.append(label, "win.unstage")
        else:
            label = f"Stage ({len(selected_items)} files)" if is_multi else "Stage"
            stage_section.append(label, "win.stage")
        menu.append_section(None, stage_section)

        # Revert action
        revert_section = Gio.Menu()
        label = f"Revert Changes ({len(selected_items)} files)" if is_multi else "Revert Changes"
        revert_section.append(label, "win.revert")
        menu.append_section(None, revert_section)

        # Create actions
        action_group = Gio.SimpleActionGroup()

        if not is_multi:
            item = selected_items[0]
            show_diff_action = Gio.SimpleAction.new("show-diff", None)
            show_diff_action.connect("activate", self._on_show_diff, item, is_staged)
            action_group.add_action(show_diff_action)

            diff_meld_action = Gio.SimpleAction.new("diff-meld", None)
            diff_meld_action.connect("activate", self._on_diff_meld, item, is_staged)
            action_group.add_action(diff_meld_action)

        if is_staged:
            unstage_action = Gio.SimpleAction.new("unstage", None)
            unstage_action.connect("activate", self._on_unstage_multi, selected_items)
            action_group.add_action(unstage_action)
        else:
            stage_action = Gio.SimpleAction.new("stage", None)
            stage_action.connect("activate", self._on_stage_multi, selected_items)
            action_group.add_action(stage_action)

        revert_action = Gio.SimpleAction.new("revert", None)
        revert_action.connect("activate", self._on_revert_multi, selected_items, is_staged)
        action_group.add_action(revert_action)

        self.insert_action_group("win", action_group)

        # Create and show popover
        popover = Gtk.PopoverMenu.new_from_model(menu)
        popover.set_parent(gesture.get_widget())
        popover.set_has_arrow(False)
        popover.set_size_request(220, 200)  # Minimum size for context menu

        rect = Gdk.Rectangle()
        rect.x = int(x)
        rect.y = int(y)
        rect.width = 1
        rect.height = 1
        popover.set_pointing_to(rect)

        popover.popup()

    def _on_show_diff(self, action, param, item: FileItem, is_staged: bool):
        """Show diff for file."""
        from turtlegit.ui.diff_viewer import show_diff_dialog
        from turtlegit.ui.dialogs import show_error

        # Untracked files have no diff
        if item.status == "?":
            show_error("Cannot Show Diff", f"'{item.filepath}' is an untracked file.\n\nStage the file first to see a diff.")
            return

        result = self.repo.get_diff(item.filepath, staged=is_staged)
        if result.success:
            if result.stdout.strip():
                show_diff_dialog(item.filepath, result.stdout)
            else:
                # No diff output - provide helpful message
                mode = "staged" if is_staged else "unstaged"
                msg = f"No {mode} changes for '{item.filepath}'."
                if result.stderr.strip():
                    msg += f"\n\nGit output: {result.stderr}"
                show_error("No Changes", msg)
        else:
            error_msg = result.stderr if result.stderr else f"git diff failed with code {result.return_code}"
            show_error("Diff Error", error_msg)

    def _on_diff_meld(self, action, param, item: FileItem, is_staged: bool):
        """Open diff in Meld visual diff tool."""
        import subprocess
        from turtlegit.ui.dialogs import show_error

        # Untracked files have no diff
        if item.status == "?":
            show_error("Cannot Diff", f"'{item.filepath}' is an untracked file.\n\nStage the file first to see a diff.")
            return

        # Build git difftool command
        cmd = ["git", "difftool", "--tool=meld", "--no-prompt"]
        if is_staged:
            cmd.append("--cached")
        cmd.append("--")
        cmd.append(item.filepath)

        try:
            # Launch meld in background (don't wait for it)
            subprocess.Popen(
                cmd,
                cwd=self.repo.path,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                stdin=subprocess.DEVNULL
            )
        except FileNotFoundError:
            show_error("Meld Not Found", "Meld is not installed.\n\nInstall it with:\n  sudo apt install meld")
        except Exception as e:
            show_error("Error", f"Failed to launch Meld:\n{e}")

    def _on_stage(self, action, param, item: FileItem):
        """Stage a file."""
        result = self.repo.stage_file(item.filepath)
        if result.success:
            self._refresh_file_lists()
        else:
            from turtlegit.ui.dialogs import show_error
            show_error("Stage Error", result.stderr)

    def _on_stage_multi(self, action, param, items: list):
        """Stage multiple files."""
        from turtlegit.ui.dialogs import show_error
        errors = []
        for item in items:
            result = self.repo.stage_file(item.filepath)
            if not result.success:
                errors.append(f"{item.filepath}: {result.stderr}")
        self._refresh_file_lists()
        if errors:
            show_error("Stage Errors", "\n".join(errors))

    def _on_unstage(self, action, param, item: FileItem):
        """Unstage a file."""
        result = self.repo.unstage_file(item.filepath)
        if result.success:
            self._refresh_file_lists()
        else:
            from turtlegit.ui.dialogs import show_error
            show_error("Unstage Error", result.stderr)

    def _on_unstage_multi(self, action, param, items: list):
        """Unstage multiple files."""
        from turtlegit.ui.dialogs import show_error
        errors = []
        for item in items:
            result = self.repo.unstage_file(item.filepath)
            if not result.success:
                errors.append(f"{item.filepath}: {result.stderr}")
        self._refresh_file_lists()
        if errors:
            show_error("Unstage Errors", "\n".join(errors))

    def _on_revert(self, action, param, item: FileItem, is_staged: bool):
        """Revert changes to a file."""
        # Confirm revert
        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text=f"Revert changes to {item.filepath}?",
            secondary_text="This will discard all local changes to this file. This cannot be undone."
        )
        dialog.connect("response", self._on_revert_response, item, is_staged)
        dialog.present()

    def _on_revert_multi(self, action, param, items: list, is_staged: bool):
        """Revert changes to multiple files."""
        file_count = len(items)
        file_list = "\n".join(f"  • {item.filepath}" for item in items[:5])
        if file_count > 5:
            file_list += f"\n  ... and {file_count - 5} more"

        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text=f"Revert changes to {file_count} files?",
            secondary_text=f"This will discard all local changes to these files. This cannot be undone.\n\n{file_list}"
        )
        dialog.connect("response", self._on_revert_multi_response, items, is_staged)
        dialog.present()

    def _on_revert_response(self, dialog, response, item: FileItem, is_staged: bool):
        """Handle revert confirmation response."""
        dialog.close()
        if response == Gtk.ResponseType.OK:
            result = self.repo.revert_file(item.filepath, staged=is_staged)
            if result.success:
                self._refresh_file_lists()
            else:
                from turtlegit.ui.dialogs import show_error
                show_error("Revert Error", result.stderr)

    def _on_revert_multi_response(self, dialog, response, items: list, is_staged: bool):
        """Handle multi-file revert confirmation response."""
        dialog.close()
        if response == Gtk.ResponseType.OK:
            from turtlegit.ui.dialogs import show_error
            errors = []
            for item in items:
                result = self.repo.revert_file(item.filepath, staged=is_staged)
                if not result.success:
                    errors.append(f"{item.filepath}: {result.stderr}")
            self._refresh_file_lists()
            if errors:
                show_error("Revert Errors", "\n".join(errors))

    def _refresh_file_lists(self):
        """Refresh both file lists from git status."""
        self.status.refresh()

        # Clear and repopulate staged
        self._staged_model.remove_all()
        for entry in self.status.staged_files:
            self._staged_model.append(FileItem(entry))

        # Clear and repopulate unstaged
        self._unstaged_model.remove_all()
        for entry in self.status.unstaged_files:
            self._unstaged_model.append(FileItem(entry))

    def _get_commit_message(self) -> str:
        """Get the commit message from the text view."""
        buffer = self.message_view.get_buffer()
        start = buffer.get_start_iter()
        end = buffer.get_end_iter()
        return buffer.get_text(start, end, True)

    def _on_commit_clicked(self, button):
        """Handle Commit button click."""
        message = self._get_commit_message().strip()
        if not message:
            from turtlegit.ui.dialogs import show_error
            show_error("Commit Error", "Commit message is required.")
            return

        if not self.status.has_staged:
            from turtlegit.ui.dialogs import show_error
            show_error("Commit Error", "No files are staged for commit.")
            return

        result = self.repo.commit(message)
        if result.success:
            self.close()
        else:
            from turtlegit.ui.dialogs import show_error
            show_error("Commit Failed", result.stderr)

    def _on_commit_push_clicked(self, button):
        """Handle Commit and Push button click."""
        message = self._get_commit_message().strip()
        if not message:
            from turtlegit.ui.dialogs import show_error
            show_error("Commit Error", "Commit message is required.")
            return

        if not self.status.has_staged:
            from turtlegit.ui.dialogs import show_error
            show_error("Commit Error", "No files are staged for commit.")
            return

        # Commit first
        result = self.repo.commit(message)
        if not result.success:
            from turtlegit.ui.dialogs import show_error
            show_error("Commit Failed", result.stderr)
            return

        # Then push with progress
        from turtlegit.ui.dialogs import ProgressDialog, show_result, show_error

        progress = ProgressDialog("Git Push", "Pushing to remote...")
        progress.show_progress()

        def do_push():
            return self.repo.push()

        def on_complete(push_result):
            progress.hide_progress()
            if push_result.success:
                self.close()
            else:
                show_error("Push Failed", push_result.stderr)

        def on_error(e):
            progress.hide_progress()
            show_error("Error", str(e))

        AsyncOperation(do_push, on_complete, on_error).start()


def run_commit_dialog(path: str):
    """Open the commit dialog for the given path.

    Args:
        path: Path within a git repository.
    """
    repo_root = GitRepository.find_repo_root(path)
    if not repo_root:
        from turtlegit.ui.dialogs import show_error
        show_error("Not a Git Repository", "This directory is not part of a Git repository.")
        return

    dialog = CommitDialog(repo_root)
    dialog.present()
