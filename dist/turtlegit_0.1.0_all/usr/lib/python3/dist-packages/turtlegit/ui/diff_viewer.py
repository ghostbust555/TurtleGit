"""Simple diff display dialog."""

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, Pango


class DiffViewer(Gtk.Window):
    """Dialog for displaying git diff output."""

    def __init__(self, filepath: str, diff_text: str):
        """Create diff viewer dialog.

        Args:
            filepath: Path to the file being diffed.
            diff_text: Git diff output text.
        """
        super().__init__(title=f"Diff: {filepath}")

        self.set_default_size(1100, 800)
        self.set_modal(True)

        # Main box
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        main_box.set_margin_top(8)
        main_box.set_margin_bottom(8)
        main_box.set_margin_start(8)
        main_box.set_margin_end(8)
        self.set_child(main_box)

        # Header with filename
        header = Gtk.Label()
        header.set_markup(f"<b>{filepath}</b>")
        header.set_xalign(0)
        header.set_margin_start(4)
        main_box.append(header)

        # Scrolled text view for diff
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)

        self.text_view = Gtk.TextView()
        self.text_view.set_editable(False)
        self.text_view.set_cursor_visible(False)
        self.text_view.set_monospace(True)
        self.text_view.set_left_margin(8)
        self.text_view.set_right_margin(8)
        self.text_view.set_top_margin(8)
        self.text_view.set_bottom_margin(8)

        # Set up text buffer with tags for syntax highlighting
        buffer = self.text_view.get_buffer()
        self._setup_tags(buffer)
        self._set_diff_text(buffer, diff_text)

        scrolled.set_child(self.text_view)
        main_box.append(scrolled)

        # Close button
        button_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        button_box.set_halign(Gtk.Align.END)

        close_btn = Gtk.Button(label="Close")
        close_btn.connect("clicked", lambda b: self.close())
        button_box.append(close_btn)

        main_box.append(button_box)

    def _setup_tags(self, buffer: Gtk.TextBuffer):
        """Set up text tags for diff syntax highlighting."""
        # Added lines (green)
        buffer.create_tag("added",
            foreground="#2e7d32",
            background="#e8f5e9"
        )

        # Removed lines (red)
        buffer.create_tag("removed",
            foreground="#c62828",
            background="#ffebee"
        )

        # Header lines (blue/bold)
        buffer.create_tag("header",
            foreground="#1565c0",
            weight=Pango.Weight.BOLD
        )

        # Hunk headers (@@ lines)
        buffer.create_tag("hunk",
            foreground="#6a1b9a",
            style=Pango.Style.ITALIC
        )

        # File paths
        buffer.create_tag("filepath",
            foreground="#424242",
            weight=Pango.Weight.BOLD
        )

    def _set_diff_text(self, buffer: Gtk.TextBuffer, diff_text: str):
        """Set diff text with syntax highlighting.

        Args:
            buffer: Text buffer to populate.
            diff_text: Git diff output.
        """
        lines = diff_text.split("\n")

        for line in lines:
            end_iter = buffer.get_end_iter()

            if line.startswith("+++") or line.startswith("---"):
                buffer.insert_with_tags_by_name(end_iter, line + "\n", "filepath")
            elif line.startswith("@@"):
                buffer.insert_with_tags_by_name(end_iter, line + "\n", "hunk")
            elif line.startswith("diff ") or line.startswith("index "):
                buffer.insert_with_tags_by_name(end_iter, line + "\n", "header")
            elif line.startswith("+"):
                buffer.insert_with_tags_by_name(end_iter, line + "\n", "added")
            elif line.startswith("-"):
                buffer.insert_with_tags_by_name(end_iter, line + "\n", "removed")
            else:
                buffer.insert(end_iter, line + "\n")


def show_diff_dialog(filepath: str, diff_text: str):
    """Show a diff viewer dialog.

    Args:
        filepath: Path to the file being diffed.
        diff_text: Git diff output text.
    """
    dialog = DiffViewer(filepath, diff_text)
    dialog.present()
