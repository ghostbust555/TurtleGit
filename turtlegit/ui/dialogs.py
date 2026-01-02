"""Base dialog classes and simple git operations (fetch, pull)."""

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Pango, GLib

import subprocess
import threading
import os
from pathlib import Path

from turtlegit.git.repository import GitRepository, GitResult
from turtlegit.utils.async_runner import AsyncOperation


class LiveOutputDialog(Gtk.Window):
    """Dialog that shows live output from a git command with cancel support."""

    def __init__(self, title: str, repo_path: str, git_args: list):
        """Create a live output dialog.

        Args:
            title: Window title.
            repo_path: Path to the repository.
            git_args: Git command arguments (without 'git' prefix).
        """
        super().__init__(title=title)

        self.repo_path = Path(repo_path)
        self.git_args = git_args
        self._process = None
        self._cancelled = False
        self._finished = False

        self.set_modal(True)
        self.set_default_size(800, 500)

        # Main box
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        main_box.set_margin_top(16)
        main_box.set_margin_bottom(16)
        main_box.set_margin_start(16)
        main_box.set_margin_end(16)
        self.set_child(main_box)

        # Header with spinner
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)

        self.spinner = Gtk.Spinner()
        self.spinner.set_size_request(24, 24)
        header_box.append(self.spinner)

        self.status_label = Gtk.Label(label=f"Running: git {' '.join(git_args)}")
        self.status_label.set_xalign(0)
        self.status_label.set_hexpand(True)
        header_box.append(self.status_label)

        main_box.append(header_box)

        # Output text view
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)

        self.text_view = Gtk.TextView()
        self.text_view.set_editable(False)
        self.text_view.set_cursor_visible(False)
        self.text_view.set_monospace(True)
        self.text_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.text_view.set_left_margin(8)
        self.text_view.set_right_margin(8)
        self.text_view.set_top_margin(8)
        self.text_view.set_bottom_margin(8)
        scrolled.set_child(self.text_view)
        main_box.append(scrolled)

        # Button bar
        button_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        button_box.set_halign(Gtk.Align.END)

        self.cancel_btn = Gtk.Button(label="Cancel")
        self.cancel_btn.add_css_class("destructive-action")
        self.cancel_btn.connect("clicked", self._on_cancel_clicked)
        button_box.append(self.cancel_btn)

        self.close_btn = Gtk.Button(label="Close")
        self.close_btn.connect("clicked", lambda b: self.close())
        self.close_btn.set_sensitive(False)  # Disabled until complete
        button_box.append(self.close_btn)

        main_box.append(button_box)

        # Handle window close
        self.connect("close-request", self._on_close_request)

    def run(self):
        """Start the git command and show the dialog."""
        self.spinner.start()
        self.present()

        # Start the git process in a background thread
        thread = threading.Thread(target=self._run_process, daemon=True)
        thread.start()

    def _run_process(self):
        """Run the git process and stream output."""
        try:
            # Set environment to disable git prompts
            env = os.environ.copy()
            env['GIT_TERMINAL_PROMPT'] = '0'

            self._process = subprocess.Popen(
                ["git"] + self.git_args,
                cwd=self.repo_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,  # Combine stderr into stdout
                stdin=subprocess.DEVNULL,
                env=env,
            )

            # Read all output using communicate() which handles everything properly
            stdout, _ = self._process.communicate()

            # Send output to UI
            if stdout:
                text = stdout.decode('utf-8', errors='replace')
                text = text.replace('\r\n', '\n').replace('\r', '\n')
                GLib.idle_add(self._append_output, text)

            return_code = self._process.returncode

            if self._cancelled:
                GLib.idle_add(self._on_cancelled)
            elif return_code == 0:
                GLib.idle_add(self._on_success)
            else:
                GLib.idle_add(self._on_error, return_code)

        except Exception as e:
            import traceback
            GLib.idle_add(self._on_exception, f"{e}\n{traceback.format_exc()}")

    def _append_output(self, text: str):
        """Append text to the output view (called on main thread)."""
        buffer = self.text_view.get_buffer()
        end_iter = buffer.get_end_iter()
        buffer.insert(end_iter, text)

        # Auto-scroll to bottom
        mark = buffer.create_mark(None, buffer.get_end_iter(), False)
        self.text_view.scroll_mark_onscreen(mark)
        buffer.delete_mark(mark)

        return False  # Remove from idle queue

    def _on_success(self):
        """Handle successful completion."""
        self._finished = True
        self.spinner.stop()
        self.status_label.set_text("Completed successfully")
        self.cancel_btn.set_sensitive(False)
        self.close_btn.set_sensitive(True)
        self.close_btn.grab_focus()

        # Add success message if no output
        buffer = self.text_view.get_buffer()
        if buffer.get_char_count() == 0:
            buffer.set_text("Operation completed successfully.\n(No output)")

        return False

    def _on_error(self, return_code: int):
        """Handle error completion."""
        self._finished = True
        self.spinner.stop()
        self.status_label.set_text(f"Failed with exit code {return_code}")
        self.cancel_btn.set_sensitive(False)
        self.close_btn.set_sensitive(True)
        self.close_btn.grab_focus()
        return False

    def _on_cancelled(self):
        """Handle cancellation."""
        self._finished = True
        self.spinner.stop()
        self.status_label.set_text("Cancelled")
        self._append_output("\n--- Operation cancelled ---\n")
        self.cancel_btn.set_sensitive(False)
        self.close_btn.set_sensitive(True)
        self.close_btn.grab_focus()
        return False

    def _on_exception(self, error: str):
        """Handle exception."""
        self._finished = True
        self.spinner.stop()
        self.status_label.set_text("Error")
        self._append_output(f"\nError: {error}\n")
        self.cancel_btn.set_sensitive(False)
        self.close_btn.set_sensitive(True)
        return False

    def _on_cancel_clicked(self, button):
        """Handle cancel button click."""
        self._cancelled = True
        if self._process and self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self._process.kill()

    def _on_close_request(self, window):
        """Handle window close request."""
        if not self._finished and self._process and self._process.poll() is None:
            # Still running - cancel first
            self._on_cancel_clicked(None)
        return False  # Allow close


class ProgressDialog(Gtk.Window):
    """A modal progress dialog with spinner and message."""

    def __init__(self, title: str, message: str):
        """Create a progress dialog.

        Args:
            title: Window title.
            message: Message to display while loading.
        """
        super().__init__(title=title)

        self.set_modal(True)
        self.set_resizable(False)
        self.set_default_size(300, 120)
        self.set_deletable(False)

        # Main box
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        box.set_margin_top(24)
        box.set_margin_bottom(24)
        box.set_margin_start(24)
        box.set_margin_end(24)
        self.set_child(box)

        # Spinner
        self.spinner = Gtk.Spinner()
        self.spinner.set_size_request(32, 32)
        box.append(self.spinner)

        # Message label
        self.message_label = Gtk.Label(label=message)
        self.message_label.set_wrap(True)
        box.append(self.message_label)

    def show_progress(self):
        """Show dialog and start spinner."""
        self.spinner.start()
        self.present()

    def hide_progress(self):
        """Stop spinner and hide dialog."""
        self.spinner.stop()
        self.close()

    def set_message(self, message: str):
        """Update the progress message."""
        self.message_label.set_text(message)


class ResultDialog(Gtk.Window):
    """Dialog showing operation result (success/error)."""

    def __init__(self, title: str, message: str, is_error: bool = False):
        """Create a result dialog.

        Args:
            title: Window title.
            message: Result message to display.
            is_error: If True, show error styling.
        """
        super().__init__(title=title)

        self.set_modal(True)
        self.set_resizable(True)
        self.set_default_size(450, 200)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(20)
        box.set_margin_bottom(20)
        box.set_margin_start(20)
        box.set_margin_end(20)
        self.set_child(box)

        # Header with icon
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        header_box.set_halign(Gtk.Align.CENTER)

        icon_name = "dialog-error-symbolic" if is_error else "emblem-ok-symbolic"
        icon = Gtk.Image.new_from_icon_name(icon_name)
        icon.set_pixel_size(32)
        header_box.append(icon)

        title_label = Gtk.Label(label=title)
        title_label.add_css_class("title-2" if is_error else "title-3")
        header_box.append(title_label)

        box.append(header_box)

        # Message (scrollable for long messages)
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_min_content_height(80)
        scrolled.set_vexpand(True)

        text_view = Gtk.TextView()
        text_view.set_editable(False)
        text_view.set_cursor_visible(False)
        text_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        text_view.get_buffer().set_text(message)
        # Use monospace for git output
        text_view.set_monospace(True)
        scrolled.set_child(text_view)
        box.append(scrolled)

        # OK button
        button = Gtk.Button(label="OK")
        button.connect("clicked", lambda b: self.close())
        button.add_css_class("suggested-action")
        button.set_halign(Gtk.Align.CENTER)
        box.append(button)


def show_result(title: str, message: str, is_error: bool = False):
    """Show a result dialog.

    Args:
        title: Dialog title.
        message: Message to display.
        is_error: If True, show as error.
    """
    dialog = ResultDialog(title, message, is_error)
    dialog.present()


def show_error(title: str, message: str):
    """Show an error dialog.

    Args:
        title: Dialog title.
        message: Error message.
    """
    show_result(title, message, is_error=True)


def _format_git_result(result: GitResult, operation: str) -> tuple:
    """Format a git result for display.

    Args:
        result: GitResult from git operation.
        operation: Name of the operation (for messages).

    Returns:
        Tuple of (is_error, message).
    """
    if result.success:
        message = result.stdout.strip() if result.stdout.strip() else f"{operation} completed successfully."
        # Include stderr if present (git often writes progress to stderr)
        if result.stderr.strip() and not result.stderr.startswith("From"):
            message += f"\n\n{result.stderr.strip()}"
        return False, message
    else:
        return True, result.stderr.strip() or f"{operation} failed with code {result.return_code}"


def run_git_fetch_dialog(path: str):
    """Run git fetch with live output dialog.

    Args:
        path: Path within a git repository.
    """
    repo_root = GitRepository.find_repo_root(path)
    if not repo_root:
        show_error("Not a Git Repository", "This directory is not part of a Git repository.")
        return

    dialog = LiveOutputDialog("Git Fetch", repo_root, ["fetch", "--progress", "origin"])
    dialog.run()


def run_git_pull_dialog(path: str):
    """Run git pull with live output dialog.

    Args:
        path: Path within a git repository.
    """
    repo_root = GitRepository.find_repo_root(path)
    if not repo_root:
        show_error("Not a Git Repository", "This directory is not part of a Git repository.")
        return

    dialog = LiveOutputDialog("Git Pull", repo_root, ["pull", "--progress", "origin"])
    dialog.run()


def run_git_push_dialog(path: str):
    """Run git push with live output dialog.

    Args:
        path: Path within a git repository.
    """
    repo_root = GitRepository.find_repo_root(path)
    if not repo_root:
        show_error("Not a Git Repository", "This directory is not part of a Git repository.")
        return

    dialog = LiveOutputDialog("Git Push", repo_root, ["push", "--progress", "origin"])
    dialog.run()
