#!/usr/bin/env python3
"""TurtleGit installation script.

This script installs the TurtleGit extension to Nautilus by:
1. Installing the Python package to user site-packages
2. Creating an extension loader in the Nautilus extensions directory

Usage:
    python install.py          # Install
    python install.py uninstall  # Uninstall
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path

# Extension configuration
EXTENSION_NAME = "turtlegit_extension.py"
EXTENSION_DIR = Path.home() / ".local" / "share" / "nautilus-python" / "extensions"

# The loader script that Nautilus will execute
EXTENSION_LOADER = '''"""TurtleGit Extension Loader.

This file is loaded by Nautilus and imports the TurtleGit extension.
"""

import sys
from pathlib import Path

# Add the package location to Python path
# This handles both pip install --user and development installs
import site

# Try user site-packages first
user_site = site.getusersitepackages()
if user_site and user_site not in sys.path:
    sys.path.insert(0, user_site)

# Also try the development location
# This path is set during installation based on where the source is located
dev_path = "__DEV_PATH__"
if dev_path and dev_path not in sys.path:
    sys.path.insert(0, dev_path)

# Import the extension class - this is what Nautilus looks for
try:
    from turtlegit.extension import TurtleGitExtension
except ImportError as e:
    print(f"TurtleGit: Failed to import extension: {e}", file=sys.stderr)
    raise
'''


def check_dependencies():
    """Check if required system packages are installed."""
    missing = []
    optional_missing = []

    # Check for python3-nautilus
    try:
        import gi
        gi.require_version("Nautilus", "4.0")
        from gi.repository import Nautilus
    except (ImportError, ValueError):
        missing.append("python3-nautilus (or gir1.2-nautilus-4.0)")

    # Check for GTK 4
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        from gi.repository import Gtk
    except (ImportError, ValueError):
        missing.append("gir1.2-gtk-4.0")

    # Check for meld (optional, for visual diffs)
    if not shutil.which("meld"):
        optional_missing.append("meld")

    if missing:
        print("Missing required dependencies:")
        for dep in missing:
            print(f"  - {dep}")
        print("\nInstall them with:")
        print("  sudo apt install python3-nautilus gir1.2-gtk-4.0")
        return False

    if optional_missing:
        print("Optional dependencies not found:")
        for dep in optional_missing:
            print(f"  - {dep}")
        print("\nFor visual diff support, install with:")
        print("  sudo apt install meld")
        print()

    return True


def increment_build():
    """Increment the build number in version.py."""
    script_dir = Path(__file__).parent.absolute()
    version_file = script_dir / "turtlegit" / "version.py"

    if version_file.exists():
        content = version_file.read_text()
        # Find and increment BUILD number
        import re
        match = re.search(r'BUILD = (\d+)', content)
        if match:
            old_build = int(match.group(1))
            new_build = old_build + 1
            content = re.sub(r'BUILD = \d+', f'BUILD = {new_build}', content)
            version_file.write_text(content)
            return new_build
    return 0


def install():
    """Install TurtleGit extension."""
    print("Installing TurtleGit...")

    # Increment build number
    build = increment_build()
    print(f"Build: {build}")

    # Check dependencies
    if not check_dependencies():
        print("\nPlease install missing dependencies and try again.")
        sys.exit(1)

    # Get source directory
    script_dir = Path(__file__).parent.absolute()
    print(f"Source directory: {script_dir}")

    # Create extension directory
    EXTENSION_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Extension directory: {EXTENSION_DIR}")

    # Write the extension loader with the actual dev path
    loader_path = EXTENSION_DIR / EXTENSION_NAME
    loader_content = EXTENSION_LOADER.replace("__DEV_PATH__", str(script_dir))
    loader_path.write_text(loader_content)
    print(f"Created extension loader: {loader_path}")

    # Install the package
    print(f"Installing package...")

    try:
        # Try pip install --user first
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--user", "-e", str(script_dir)],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print("Package installed successfully.")
        else:
            # If pip fails, the loader will use the dev path
            print("Note: pip install failed, using development path.")
            print(f"  stderr: {result.stderr}")
    except Exception as e:
        print(f"Note: pip install skipped ({e}), using development path.")

    print("\n" + "=" * 50)
    print("Installation complete!")
    print("=" * 50)
    print("\nTo activate the extension, restart Nautilus:")
    print("  nautilus -q")
    print("\nThen open Nautilus and right-click in a Git repository.")
    print("You should see a 'TurtleGit' menu item.")


def uninstall():
    """Uninstall TurtleGit extension."""
    print("Uninstalling TurtleGit...")

    # Remove extension loader
    loader_path = EXTENSION_DIR / EXTENSION_NAME
    if loader_path.exists():
        loader_path.unlink()
        print(f"Removed: {loader_path}")
    else:
        print(f"Extension not found at: {loader_path}")

    # Try to uninstall package
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "uninstall", "-y", "turtlegit"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print("Package uninstalled.")
    except Exception:
        pass

    print("\nUninstallation complete!")
    print("Restart Nautilus to apply changes: nautilus -q")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "uninstall":
        uninstall()
    else:
        install()


if __name__ == "__main__":
    main()
