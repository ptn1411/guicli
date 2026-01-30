# guicli Build System

This document describes how to build guicli binaries for Windows, macOS, and Linux.

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- PyInstaller
- Platform-specific requirements (see below)

## Quick Start

### Using Makefile (Unix-like systems)

```bash
# Build for current platform
make build-win      # Windows
make build-mac      # macOS
make build-linux    # Linux

# Build lightweight version (no web automation)
make build-no-web

# Clean build artifacts
make clean
```

### Using Python script (all platforms)

```bash
# Build for current platform
python build.py build-win      # Windows
python build.py build-mac      # macOS
python build.py build-linux    # Linux

# Build lightweight version
python build.py build-no-web

# Clean build artifacts
python build.py clean
```

## Platform-Specific Instructions

### Windows

**Requirements:**
- Windows 10/11
- Python 3.8+
- Visual C++ Redistributable (usually pre-installed)

**Build steps:**

```bash
# Install dependencies
python -m pip install -e .
python -m pip install pyinstaller

# Build
make build-win
# or
python build.py build-win
```

**Output:**
- Binary: `dist/guicli.exe`
- Size: ~150-200MB (with Chromium)

### macOS

**Requirements:**
- macOS 11+
- Python 3.8+
- Xcode Command Line Tools
- (Optional) Developer ID for code signing

**Build steps:**

```bash
# Install dependencies
python3 -m pip install -e .
python3 -m pip install pyinstaller

# Build without signing
make build-mac
# or
python3 build.py build-mac

# Build with code signing
make build-mac CODESIGN_IDENTITY="Developer ID Application: Your Name"
# or
python3 build.py build-mac --sign "Developer ID Application: Your Name"
```

**Output:**
- Binary: `dist/guicli`
- Size: ~150-200MB (with Chromium)

**Important:** Grant Accessibility permission:
System Preferences > Security & Privacy > Privacy > Accessibility

### Linux

**Requirements:**
- Ubuntu 20.04+ / Fedora 35+ / similar
- Python 3.8+
- X11 or Wayland
- System dependencies for Playwright

**Build steps:**

```bash
# Install dependencies
python3 -m pip install -e .
python3 -m pip install pyinstaller

# Build
make build-linux
# or
python3 build.py build-linux
```

**Output:**
- Binary: `dist/guicli`
- Size: ~150-200MB (with Chromium)

## Lightweight Build (No Web Automation)

For desktop-only automation without Playwright:

```bash
make build-no-web
# or
python build.py build-no-web
```

**Benefits:**
- Smaller binary size (~40-50MB)
- Faster build time
- No browser dependencies

**Limitations:**
- Web automation commands will not work
- Scripts with web actions will fail

## Testing Builds

After building, test the binary:

```bash
# Windows
dist\guicli.exe --help
dist\guicli.exe click --x 100 --y 100 --dry-run

# macOS/Linux
dist/guicli --help
dist/guicli click --x 100 --y 100 --dry-run
```

## Troubleshooting

### Build fails with "module not found"
- Ensure all dependencies are installed: `pip install -e .`
- Check hidden imports in `.spec` files

### Binary size too large
- Use `build-no-web` for smaller size
- Enable UPX compression (default)

### Playwright browsers not bundled
- Run `playwright install chromium` before building
- Check browser cache directory exists

### macOS code signing fails
- Verify Developer ID certificate is installed
- Use correct identity name from Keychain

## Requirements Validation

This build system satisfies:
- **12.1**: Windows build with PyInstaller
- **12.2**: macOS build with PyInstaller
- **12.3**: Linux build with PyInstaller
- **12.5**: Lightweight build without Playwright
- **12.6**: PyInstaller for binary creation
- **12.7**: Reasonable binary sizes (<200MB with browser, <50MB without)
