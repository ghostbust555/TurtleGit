# TurtleGit

A Nautilus (GNOME Files) extension providing Git integration similar to TortoiseGit on Windows.

## Overview

TurtleGit adds a context menu to Nautilus file manager with common Git operations:
- **Fetch** - Fetch from remote with live output and cancel support
- **Pull** - Pull from remote with live output and cancel support
- **Push** - Push to remote with progress indicator
- **Commit** - Full commit dialog with staged/unstaged file lists, multi-selection, and Meld integration
- **Switch Branch** - Filterable branch switcher with typeahead search
- **About** - Version and build number display

## Technology Stack

- **Language**: Python 3 with `nautilus-python` bindings
- **UI Framework**: GTK 4 native dialogs
- **Git Operations**: subprocess wrapper (no external dependencies like GitPython)
- **Visual Diff**: Meld integration (optional)

## Project Structure

```
turtlegit/
├── __init__.py
├── extension.py           # Nautilus MenuProvider entry point
├── version.py             # VERSION and BUILD constants (auto-incremented)
├── git/
│   ├── __init__.py
│   ├── repository.py      # Git command wrapper (GitRepository class)
│   └── status.py          # File status parsing (staged/unstaged)
├── ui/
│   ├── __init__.py
│   ├── dialogs.py         # LiveOutputDialog, ProgressDialog, ResultDialog
│   ├── commit_dialog.py   # Commit dialog with file lists and context menus
│   ├── branch_dialog.py   # Branch switcher with filter
│   ├── diff_viewer.py     # Syntax-highlighted diff display
│   └── about_dialog.py    # About dialog showing version/build
└── utils/
    ├── __init__.py
    └── async_runner.py    # Threading for non-blocking git operations
```

## Installation

```bash
# Install dependencies
sudo apt install python3-nautilus gir1.2-gtk-4.0

# Optional: for visual diff support
sudo apt install meld

# Install extension
python3 install.py

# Restart Nautilus
nautilus -q
```

To uninstall:
```bash
python3 install.py uninstall
nautilus -q
```

## Development

### Testing Changes

After modifying code:
```bash
python3 install.py && nautilus -q
```

The build number auto-increments on install. Check TurtleGit > About to verify changes loaded.

### Extension Loading

The extension is installed to `~/.local/share/nautilus-python/extensions/turtlegit_extension.py` which is a loader script that adds the development source directory to `sys.path` and imports the actual extension.

### Key Technical Notes

1. **GTK 4 Required**: Nautilus 43+ uses GTK 4, not GTK 3. All UI code must use GTK 4 APIs.

2. **GType Registration**: Do NOT use `__gtype_name__` on GObject subclasses. When Nautilus reloads the extension, previously registered type names cause silent failures. Let GObject auto-generate names.

3. **Thread Safety**: Git operations run in background threads. Use `GLib.idle_add()` to safely update GTK UI from callbacks.

4. **Process Completion**: Use `subprocess.communicate()` for reliable process completion detection (not readline loops).

5. **Right-Click Menus (GTK 4)**:
   ```python
   gesture = Gtk.GestureClick.new()
   gesture.set_button(3)  # Right mouse button
   gesture.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
   gesture.connect("pressed", self._on_right_click, ...)
   widget.add_controller(gesture)
   ```

6. **Multi-Selection (GTK 4)**:
   ```python
   selection = Gtk.MultiSelection.new(model)
   listview = Gtk.ListView.new(selection, factory)
   # Get selected items via selection.get_selection() bitset
   ```

7. **Git Status Parsing**: `git status --porcelain=v1` wraps paths with spaces in quotes. The status parser strips these quotes.

8. **SearchEntry Placeholder (GTK 4)**: Use `search_entry.props.placeholder_text = "..."` not `set_placeholder_text()`.

### Debugging

Errors in the extension are logged to stderr. To see them:
```bash
nautilus --no-desktop
```

The branch activation handler includes try/except with traceback for debugging silent failures.

## Dependencies

System packages (Debian/Ubuntu):
- `python3-nautilus` - Python bindings for Nautilus extensions
- `gir1.2-gtk-4.0` - GTK 4 GObject introspection data

Optional:
- `meld` - Visual diff tool for "Diff with Meld" feature

## File Descriptions

### extension.py
Main entry point implementing `Nautilus.MenuProvider`. Creates the TurtleGit submenu with Fetch, Pull, Push, Commit, Switch Branch, and About items.

### version.py
Contains `VERSION` (semantic version) and `BUILD` (auto-incremented integer) constants.

### git/repository.py
`GitRepository` class wrapping git CLI commands via subprocess. Methods: `fetch()`, `pull()`, `push()`, `commit()`, `get_branches()`, `checkout()`, `stage_file()`, `unstage_file()`, `revert_file()`, `get_diff()`.

### git/status.py
`RepositoryStatus` class parsing `git status --porcelain=v1` output into `StatusEntry` objects with staged/unstaged file lists.

### ui/dialogs.py
- `LiveOutputDialog` - Shows streaming git output with cancel button (used for fetch/pull/push)
- `ProgressDialog` - Simple spinner dialog for short operations
- `ResultDialog` - Success/error result display
- `run_git_fetch_dialog()`, `run_git_pull_dialog()`, `run_git_push_dialog()` - Convenience functions

### ui/commit_dialog.py
Full commit dialog with:
- Commit message text area (top)
- Staged files ListView with multi-selection and context menu
- Unstaged files ListView with multi-selection and context menu
- Context menu: Show Diff, Diff with Meld, Stage/Unstage, Revert
- Multi-selection shows only Stage/Unstage and Revert options
- Buttons: Cancel, Commit, Commit and Push

### ui/branch_dialog.py
Branch switcher with:
- Current branch display
- Search entry for filtering (uses `props.placeholder_text`)
- ListView of all branches (local + remote)
- Double-click or Switch button to change branches

### ui/diff_viewer.py
Syntax-highlighted diff display with color coding for added/removed lines, headers, and hunk markers.

### ui/about_dialog.py
Simple about dialog showing TurtleGit version and build number.

### install.py
Installation script that:
- Checks dependencies (python3-nautilus, gtk4, optionally meld)
- Increments build number in version.py
- Creates extension loader in `~/.local/share/nautilus-python/extensions/`
- Supports `uninstall` argument
