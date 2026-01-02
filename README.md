# TurtleGit

Git integration for Nautilus (GNOME Files) file manager, similar to TortoiseGit on Windows.

## Features

- **Git Fetch**: Fetch from remote with live output and cancel support
- **Git Pull**: Pull from remote with live output and cancel support
- **Git Push**: Push to remote with progress indicator
- **Git Commit**: Full commit dialog with:
  - Staged and unstaged file lists
  - Multi-selection with Shift/Ctrl support
  - Right-click context menus (stage, unstage, revert, show diff, diff with Meld)
  - Commit message editor
  - Commit and Commit+Push buttons
- **Switch Branch**: Filterable branch switcher with typeahead search
- **About**: Shows version and build number for debugging

## Requirements

- Debian/Ubuntu with GNOME and Nautilus file manager
- Python 3.8+
- System packages:
  - `python3-nautilus`
  - `gir1.2-gtk-4.0`
  - `git`
- Optional:
  - `meld` - For visual diff support

## Installation

### 1. Install Dependencies

```bash
sudo apt install python3-nautilus gir1.2-gtk-4.0 git

# Optional: for visual diff support
sudo apt install meld
```

### 2. Install TurtleGit

```bash
cd /path/to/TurtleGit
python3 install.py
```

### 3. Restart Nautilus

```bash
nautilus -q
```

Then open Nautilus and navigate to any Git repository. Right-click to see the TurtleGit menu.

## Uninstallation

```bash
python3 install.py uninstall
nautilus -q
```

## Usage

1. Open Nautilus and navigate to a directory inside a Git repository
2. Right-click on any file, folder, or the background
3. Select items from the "TurtleGit" submenu:
   - **Fetch** - Fetches updates from the remote
   - **Pull** - Pulls and merges updates from the remote
   - **Push** - Pushes commits to the remote
   - **Commit...** - Opens the commit dialog
   - **Switch Branch...** - Opens the branch switcher
   - **About** - Shows version and build info

### Commit Dialog

The commit dialog shows:
- **Commit Message** (top): Enter your commit message
- **Staged Files**: Files ready to be committed
- **Unstaged Files**: Modified files not yet staged

**Multi-selection**: Use Shift+Click or Ctrl+Click to select multiple files.

Right-click on files to:
- **Show Diff**: View changes in a syntax-highlighted diff viewer
- **Diff with Meld**: Open changes in Meld visual diff tool
- **Stage/Unstage**: Move files between staged and unstaged
- **Revert Changes**: Discard local changes (with confirmation)

For multi-selection, only Stage/Unstage and Revert are available.

### Branch Switcher

- Type in the search box to filter branches
- Click a branch and press "Switch" (or double-click) to checkout
- Remote branches are shown with their remote prefix

## Development

The project structure:

```
TurtleGit/
├── turtlegit/
│   ├── __init__.py
│   ├── extension.py        # Nautilus MenuProvider
│   ├── version.py          # Version and build number
│   ├── git/
│   │   ├── repository.py   # Git command wrapper
│   │   └── status.py       # Status parsing
│   ├── ui/
│   │   ├── dialogs.py      # LiveOutputDialog, progress dialogs
│   │   ├── commit_dialog.py
│   │   ├── branch_dialog.py
│   │   ├── diff_viewer.py
│   │   └── about_dialog.py
│   └── utils/
│       └── async_runner.py
├── install.py
├── setup.py
└── Makefile
```

For development, the installer uses the source directory directly - changes take effect after restarting Nautilus.

The build number auto-increments on each install to verify changes are loading.

## Troubleshooting

### Menu doesn't appear

1. Make sure you're in a Git repository
2. Check that dependencies are installed
3. Restart Nautilus: `nautilus -q`
4. Check for errors: run `nautilus --no-desktop` in a terminal

### "Not a Git Repository" error

The TurtleGit menu only appears when you're inside a Git repository (a directory containing `.git` or a subdirectory of one).

### Verifying changes are loading

Use TurtleGit > About to check the build number. It should increment each time you run `python3 install.py`.

## License

GPL-3.0
