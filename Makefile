# TurtleGit Makefile
# Provides convenient commands for installation and development

.PHONY: install uninstall dev-install restart-nautilus check-deps clean help deb

# Package info
PACKAGE_NAME = turtlegit
VERSION = $(shell python3 -c "from turtlegit.version import VERSION; print(VERSION)")
ARCH = all

# Directories
DEB_BUILD_DIR = dist/$(PACKAGE_NAME)_$(VERSION)_$(ARCH)
INSTALL_DIR = $(DEB_BUILD_DIR)/usr/share/nautilus-python/extensions
LIB_DIR = $(DEB_BUILD_DIR)/usr/lib/python3/dist-packages/turtlegit

# Default target
help:
	@echo "TurtleGit - Git integration for Nautilus"
	@echo ""
	@echo "Available commands:"
	@echo "  make install          - Install TurtleGit extension (user)"
	@echo "  make uninstall        - Remove TurtleGit extension"
	@echo "  make restart-nautilus - Restart Nautilus to reload extensions"
	@echo "  make check-deps       - Check if dependencies are installed"
	@echo "  make deb              - Build Debian package (.deb)"
	@echo "  make clean            - Remove build artifacts"
	@echo ""
	@echo "Quick start:"
	@echo "  make check-deps       # Verify dependencies"
	@echo "  make install          # Install extension"
	@echo "  make restart-nautilus # Restart Nautilus"
	@echo ""
	@echo "To build and install .deb package:"
	@echo "  make deb"
	@echo "  sudo dpkg -i dist/$(PACKAGE_NAME)_*.deb"

# Install the extension (user install)
install:
	python3 install.py

# Uninstall the extension
uninstall:
	python3 install.py uninstall

# Development install (editable mode)
dev-install: install

# Restart Nautilus to reload extensions
restart-nautilus:
	@echo "Restarting Nautilus..."
	@nautilus -q 2>/dev/null || true
	@echo "Nautilus stopped. It will restart when you open a file manager window."

# Check dependencies
check-deps:
	@echo "Checking dependencies..."
	@python3 -c "import gi; gi.require_version('Nautilus', '4.0'); from gi.repository import Nautilus; print('  [OK] python3-nautilus')" 2>/dev/null || echo "  [MISSING] python3-nautilus - install with: sudo apt install python3-nautilus"
	@python3 -c "import gi; gi.require_version('Gtk', '4.0'); from gi.repository import Gtk; print('  [OK] GTK 4')" 2>/dev/null || echo "  [MISSING] GTK 4 - install with: sudo apt install gir1.2-gtk-4.0"
	@which git >/dev/null 2>&1 && echo "  [OK] git" || echo "  [MISSING] git - install with: sudo apt install git"
	@which meld >/dev/null 2>&1 && echo "  [OK] meld (optional)" || echo "  [INFO] meld (optional) - install with: sudo apt install meld"
	@echo ""
	@echo "If any dependencies are missing, install them with:"
	@echo "  sudo apt install python3-nautilus gir1.2-gtk-4.0 git"

# Build Debian package
deb: clean
	@echo "Building Debian package..."
	@echo "Package: $(PACKAGE_NAME)"
	@echo "Version: $(VERSION)"

	# Create directory structure
	@mkdir -p $(DEB_BUILD_DIR)/DEBIAN
	@mkdir -p $(INSTALL_DIR)
	@mkdir -p $(LIB_DIR)/git
	@mkdir -p $(LIB_DIR)/ui
	@mkdir -p $(LIB_DIR)/utils

	# Create control file
	@echo "Package: $(PACKAGE_NAME)" > $(DEB_BUILD_DIR)/DEBIAN/control
	@echo "Version: $(VERSION)" >> $(DEB_BUILD_DIR)/DEBIAN/control
	@echo "Section: vcs" >> $(DEB_BUILD_DIR)/DEBIAN/control
	@echo "Priority: optional" >> $(DEB_BUILD_DIR)/DEBIAN/control
	@echo "Architecture: $(ARCH)" >> $(DEB_BUILD_DIR)/DEBIAN/control
	@echo "Depends: python3, python3-nautilus, gir1.2-gtk-4.0, git, meld" >> $(DEB_BUILD_DIR)/DEBIAN/control
	@echo "Maintainer: TurtleGit <turtlegit@example.com>" >> $(DEB_BUILD_DIR)/DEBIAN/control
	@echo "Description: Git integration for Nautilus file manager" >> $(DEB_BUILD_DIR)/DEBIAN/control
	@echo " TurtleGit adds a context menu to Nautilus with common Git operations" >> $(DEB_BUILD_DIR)/DEBIAN/control
	@echo " including fetch, pull, push, commit, and branch switching." >> $(DEB_BUILD_DIR)/DEBIAN/control
	@echo " Similar to TortoiseGit on Windows." >> $(DEB_BUILD_DIR)/DEBIAN/control

	# Create postinst script (restart nautilus hint)
	@echo "#!/bin/sh" > $(DEB_BUILD_DIR)/DEBIAN/postinst
	@echo "set -e" >> $(DEB_BUILD_DIR)/DEBIAN/postinst
	@echo 'echo ""' >> $(DEB_BUILD_DIR)/DEBIAN/postinst
	@echo 'echo "TurtleGit installed successfully!"' >> $(DEB_BUILD_DIR)/DEBIAN/postinst
	@echo 'echo "Restart Nautilus to activate: nautilus -q"' >> $(DEB_BUILD_DIR)/DEBIAN/postinst
	@echo 'echo ""' >> $(DEB_BUILD_DIR)/DEBIAN/postinst
	@chmod 755 $(DEB_BUILD_DIR)/DEBIAN/postinst

	# Copy Python package files
	@cp turtlegit/__init__.py $(LIB_DIR)/
	@cp turtlegit/extension.py $(LIB_DIR)/
	@cp turtlegit/version.py $(LIB_DIR)/
	@cp turtlegit/git/__init__.py $(LIB_DIR)/git/
	@cp turtlegit/git/repository.py $(LIB_DIR)/git/
	@cp turtlegit/git/status.py $(LIB_DIR)/git/
	@cp turtlegit/ui/__init__.py $(LIB_DIR)/ui/
	@cp turtlegit/ui/dialogs.py $(LIB_DIR)/ui/
	@cp turtlegit/ui/commit_dialog.py $(LIB_DIR)/ui/
	@cp turtlegit/ui/branch_dialog.py $(LIB_DIR)/ui/
	@cp turtlegit/ui/diff_viewer.py $(LIB_DIR)/ui/
	@cp turtlegit/ui/about_dialog.py $(LIB_DIR)/ui/
	@cp turtlegit/utils/__init__.py $(LIB_DIR)/utils/
	@cp turtlegit/utils/async_runner.py $(LIB_DIR)/utils/

	# Create extension loader for system-wide install
	@echo '"""TurtleGit Extension Loader."""' > $(INSTALL_DIR)/turtlegit_extension.py
	@echo 'from turtlegit.extension import TurtleGitExtension' >> $(INSTALL_DIR)/turtlegit_extension.py

	# Build the package
	@dpkg-deb --build $(DEB_BUILD_DIR)
	@echo ""
	@echo "=================================================="
	@echo "Package built: dist/$(PACKAGE_NAME)_$(VERSION)_$(ARCH).deb"
	@echo "=================================================="
	@echo ""
	@echo "Install with:"
	@echo "  sudo dpkg -i dist/$(PACKAGE_NAME)_$(VERSION)_$(ARCH).deb"
	@echo ""
	@echo "Then restart Nautilus:"
	@echo "  nautilus -q"

# Clean build artifacts
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf turtlegit.egg-info/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
