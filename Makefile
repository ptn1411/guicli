# Makefile for guicli - Cross-platform build automation
# Requirements: 12.1, 12.2, 12.3, 12.5, 12.6, 12.7

.PHONY: help clean build-win build-mac build-linux build-all build-no-web test install-deps install-playwright

# Default target
help:
	@echo "guicli Build System"
	@echo "==================="
	@echo ""
	@echo "Available targets:"
	@echo "  build-win       - Build Windows binary with Playwright"
	@echo "  build-mac       - Build macOS binary with Playwright (optional signing)"
	@echo "  build-linux     - Build Linux binary with Playwright"
	@echo "  build-all       - Build for all platforms (requires platform-specific environments)"
	@echo "  build-no-web    - Build lightweight binary without Playwright"
	@echo "  clean           - Remove build artifacts"
	@echo "  test            - Run test suite"
	@echo "  install-deps    - Install Python dependencies"
	@echo "  install-playwright - Install Playwright browsers"
	@echo ""
	@echo "Environment variables:"
	@echo "  CODESIGN_IDENTITY - macOS code signing identity (optional)"
	@echo "  UPX_ENABLED       - Enable UPX compression (default: yes)"
	@echo ""

# Detect operating system
ifeq ($(OS),Windows_NT)
    DETECTED_OS := Windows
    PYTHON := python
    RM := rmdir /s /q
    MKDIR := mkdir
    SEP := \\
else
    DETECTED_OS := $(shell uname -s)
    PYTHON := python3
    RM := rm -rf
    MKDIR := mkdir -p
    SEP := /
endif

# Configuration
DIST_DIR := dist
BUILD_DIR := build
SPEC_FILE := guicli.spec
SPEC_FILE_NOWEB := guicli-noweb.spec
UPX_ENABLED ?= yes
CODESIGN_IDENTITY ?=

# Clean build artifacts
clean:
	@echo "Cleaning build artifacts..."
	$(RM) $(BUILD_DIR) 2>nul || true
	$(RM) $(DIST_DIR) 2>nul || true
	@echo "Clean complete."

# Install Python dependencies
install-deps:
	@echo "Installing Python dependencies..."
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -e .
	$(PYTHON) -m pip install pyinstaller
	@echo "Dependencies installed."

# Install Playwright browsers
install-playwright:
	@echo "Installing Playwright browsers..."
	$(PYTHON) -m playwright install chromium
	@echo "Playwright browsers installed."

# Run test suite
test:
	@echo "Running test suite..."
	$(PYTHON) -m pytest tests/ -v
	@echo "Tests complete."

# Build for Windows
build-win:
	@echo "Building guicli for Windows..."
	@echo "Platform: Windows"
	@echo "Spec file: $(SPEC_FILE)"
	@echo ""
	
	@echo "Step 1: Cleaning previous builds..."
	-$(RM) $(BUILD_DIR) 2>nul
	-$(RM) $(DIST_DIR) 2>nul
	
	@echo "Step 2: Running PyInstaller..."
	$(PYTHON) -m PyInstaller $(SPEC_FILE) --clean --noconfirm
	
	@echo "Step 3: Installing Playwright Chromium..."
	$(PYTHON) -m playwright install chromium
	
	@echo "Step 4: Copying Playwright browsers to dist..."
	@if exist "%USERPROFILE%\AppData\Local\ms-playwright" ( \
		xcopy /E /I /Y "%USERPROFILE%\AppData\Local\ms-playwright" "$(DIST_DIR)\ms-playwright" \
	)
	
	@echo ""
	@echo "Build complete!"
	@echo "Binary location: $(DIST_DIR)\guicli.exe"
	@echo "Binary size: ~150-200MB (with Chromium)"
	@echo ""
	@echo "To test the build:"
	@echo "  $(DIST_DIR)\guicli.exe --help"
	@echo ""

# Build for macOS
build-mac:
	@echo "Building guicli for macOS..."
	@echo "Platform: macOS"
	@echo "Spec file: $(SPEC_FILE)"
	@echo ""
	
	@echo "Step 1: Cleaning previous builds..."
	$(RM) $(BUILD_DIR)
	$(RM) $(DIST_DIR)
	
	@echo "Step 2: Running PyInstaller..."
	$(PYTHON) -m PyInstaller $(SPEC_FILE) --clean --noconfirm
	
	@echo "Step 3: Installing Playwright Chromium..."
	$(PYTHON) -m playwright install chromium
	
	@echo "Step 4: Copying Playwright browsers to dist..."
	@if [ -d "$$HOME/Library/Caches/ms-playwright" ]; then \
		$(MKDIR) $(DIST_DIR)/ms-playwright; \
		cp -R $$HOME/Library/Caches/ms-playwright/* $(DIST_DIR)/ms-playwright/; \
	fi
	
	@echo "Step 5: Setting executable permissions..."
	chmod +x $(DIST_DIR)/guicli
	
	@if [ -n "$(CODESIGN_IDENTITY)" ]; then \
		echo "Step 6: Code signing (optional)..."; \
		codesign -s "$(CODESIGN_IDENTITY)" --force --deep $(DIST_DIR)/guicli; \
		echo "Code signing complete."; \
	else \
		echo "Step 6: Skipping code signing (CODESIGN_IDENTITY not set)"; \
		echo "To enable signing, set CODESIGN_IDENTITY environment variable:"; \
		echo "  export CODESIGN_IDENTITY=\"Developer ID Application: Your Name\""; \
	fi
	
	@echo ""
	@echo "Build complete!"
	@echo "Binary location: $(DIST_DIR)/guicli"
	@echo "Binary size: ~150-200MB (with Chromium)"
	@echo ""
	@echo "IMPORTANT: Grant Accessibility permission before running:"
	@echo "  System Preferences > Security & Privacy > Privacy > Accessibility"
	@echo ""
	@echo "To test the build:"
	@echo "  $(DIST_DIR)/guicli --help"
	@echo ""

# Build for Linux
build-linux:
	@echo "Building guicli for Linux..."
	@echo "Platform: Linux"
	@echo "Spec file: $(SPEC_FILE)"
	@echo ""
	
	@echo "Step 1: Cleaning previous builds..."
	$(RM) $(BUILD_DIR)
	$(RM) $(DIST_DIR)
	
	@echo "Step 2: Running PyInstaller..."
	$(PYTHON) -m PyInstaller $(SPEC_FILE) --clean --noconfirm
	
	@echo "Step 3: Installing Playwright Chromium with dependencies..."
	$(PYTHON) -m playwright install chromium --with-deps
	
	@echo "Step 4: Copying Playwright browsers to dist..."
	@if [ -d "$$HOME/.cache/ms-playwright" ]; then \
		$(MKDIR) $(DIST_DIR)/ms-playwright; \
		cp -R $$HOME/.cache/ms-playwright/* $(DIST_DIR)/ms-playwright/; \
	fi
	
	@echo "Step 5: Setting executable permissions..."
	chmod +x $(DIST_DIR)/guicli
	
	@echo ""
	@echo "Build complete!"
	@echo "Binary location: $(DIST_DIR)/guicli"
	@echo "Binary size: ~150-200MB (with Chromium)"
	@echo ""
	@echo "IMPORTANT: Ensure X11 or Wayland is available for desktop automation"
	@echo ""
	@echo "To test the build:"
	@echo "  $(DIST_DIR)/guicli --help"
	@echo ""

# Build for all platforms (requires platform-specific environments)
build-all:
	@echo "Building guicli for all platforms..."
	@echo ""
	@echo "WARNING: This target requires running on each platform separately"
	@echo "or using cross-compilation tools (not recommended for Python binaries)"
	@echo ""
	@echo "Recommended approach:"
	@echo "  1. Run 'make build-win' on Windows"
	@echo "  2. Run 'make build-mac' on macOS"
	@echo "  3. Run 'make build-linux' on Linux"
	@echo ""
	@echo "Attempting to build for detected platform: $(DETECTED_OS)"
	@echo ""
ifeq ($(DETECTED_OS),Windows)
	$(MAKE) build-win
else ifeq ($(DETECTED_OS),Darwin)
	$(MAKE) build-mac
else ifeq ($(DETECTED_OS),Linux)
	$(MAKE) build-linux
else
	@echo "ERROR: Unsupported platform: $(DETECTED_OS)"
	@exit 1
endif

# Build lightweight version without web automation
build-no-web:
	@echo "Building guicli (no-web) - Lightweight version..."
	@echo "Platform: $(DETECTED_OS)"
	@echo "Spec file: $(SPEC_FILE_NOWEB)"
	@echo ""
	@echo "This build EXCLUDES:"
	@echo "  - Playwright web automation"
	@echo "  - Chromium browser bundle"
	@echo ""
	
	@echo "Step 1: Cleaning previous builds..."
ifeq ($(DETECTED_OS),Windows)
	-$(RM) $(BUILD_DIR) 2>nul
	-$(RM) $(DIST_DIR) 2>nul
else
	$(RM) $(BUILD_DIR)
	$(RM) $(DIST_DIR)
endif
	
	@echo "Step 2: Running PyInstaller..."
	$(PYTHON) -m PyInstaller $(SPEC_FILE_NOWEB) --clean --noconfirm
	
ifeq ($(DETECTED_OS),Windows)
	@echo ""
	@echo "Build complete!"
	@echo "Binary location: $(DIST_DIR)\guicli-noweb.exe"
	@echo "Binary size: ~40-50MB (without Chromium)"
	@echo ""
	@echo "To test the build:"
	@echo "  $(DIST_DIR)\guicli-noweb.exe --help"
else
	@echo "Step 3: Setting executable permissions..."
	chmod +x $(DIST_DIR)/guicli-noweb
	
	@echo ""
	@echo "Build complete!"
	@echo "Binary location: $(DIST_DIR)/guicli-noweb"
	@echo "Binary size: ~40-50MB (without Chromium)"
	@echo ""
	@echo "To test the build:"
	@echo "  $(DIST_DIR)/guicli-noweb --help"
endif
	@echo ""
	@echo "LIMITATIONS:"
	@echo "  - Web automation commands will NOT work"
	@echo "  - Use only for desktop automation workflows"
	@echo ""
