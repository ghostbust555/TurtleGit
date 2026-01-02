"""About dialog for TurtleGit."""

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from turtlegit.version import VERSION, BUILD


class AboutDialog(Gtk.Window):
    """About dialog showing version information."""

    def __init__(self):
        super().__init__(title="About TurtleGit")

        self.set_default_size(400, 250)
        self.set_modal(True)
        self.set_resizable(False)

        # Main box
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        main_box.set_margin_top(24)
        main_box.set_margin_bottom(24)
        main_box.set_margin_start(24)
        main_box.set_margin_end(24)
        self.set_child(main_box)

        # Title
        title = Gtk.Label()
        title.set_markup("<span size='xx-large' weight='bold'>TurtleGit</span>")
        main_box.append(title)

        # Version info
        version_label = Gtk.Label()
        version_label.set_markup(f"<span size='large'>Version {VERSION}</span>")
        main_box.append(version_label)

        # Build number (prominent for debugging)
        build_label = Gtk.Label()
        build_label.set_markup(f"<span size='x-large' weight='bold' foreground='#3584e4'>Build {BUILD}</span>")
        main_box.append(build_label)

        # Description
        desc = Gtk.Label(label="Git integration for Nautilus file manager")
        desc.add_css_class("dim-label")
        main_box.append(desc)

        # Spacer
        spacer = Gtk.Box()
        spacer.set_vexpand(True)
        main_box.append(spacer)

        # Close button
        close_btn = Gtk.Button(label="Close")
        close_btn.connect("clicked", lambda b: self.close())
        close_btn.set_halign(Gtk.Align.CENTER)
        main_box.append(close_btn)


def show_about_dialog():
    """Show the about dialog."""
    dialog = AboutDialog()
    dialog.present()
