# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for guicli WITHOUT web automation support.

This lightweight build includes:
- Desktop automation (PyAutoGUI, pynput)
- Computer vision (OpenCV)
- Script execution (YAML/JSON)

This build EXCLUDES:
- Playwright and web automation features
- Chromium browser bundle

Use this for smaller binary size when web automation is not needed.

Build command:
    pyinstaller guicli-noweb.spec

Requirements: 12.5, 12.6
"""

block_cipher = None

a = Analysis(
    ['guicli/cli.py'],
    pathex=[],
    binaries=[],
    datas=[
        # Include template directory if it exists
        # ('guicli/templates', 'templates'),
    ],
    hiddenimports=[
        # OpenCV
        'cv2',
        'numpy',
        
        # PyAutoGUI and dependencies
        'pyautogui',
        'pyscreeze',
        'pytweening',
        'pymsgbox',
        'pygetwindow',
        'pyrect',
        'pyperclip',
        
        # pynput
        'pynput',
        'pynput.keyboard',
        'pynput.mouse',
        'pynput._util',
        
        # YAML parser
        'yaml',
        
        # Click CLI framework
        'click',
        
        # Standard library modules that might need explicit import
        'json',
        'pathlib',
        'dataclasses',
        'typing',
        'enum',
        'abc',
        
        # guicli modules (excluding web adapter)
        'guicli',
        'guicli.cli',
        'guicli.config',
        'guicli.logger',
        'guicli.orchestrator',
        'guicli.humanizer',
        'guicli.cv_module',
        'guicli.script_parser',
        'guicli.validation',
        'guicli.exceptions',
        'guicli.platform_checks',
        'guicli.memory_manager',
        'guicli.adapters',
        'guicli.adapters.desktop',
        # Note: guicli.adapters.web is excluded
        'guicli.models',
        'guicli.models.actions',
        'guicli.models.results',
        'guicli.utils',
        'guicli.utils.retry',
        'guicli.utils.shutdown',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Exclude Playwright and web automation
        'playwright',
        'playwright.sync_api',
        'playwright._impl',
        'greenlet',
        
        # Exclude test modules
        'pytest',
        'hypothesis',
        'unittest',
        '_pytest',
        
        # Exclude development tools
        'black',
        'flake8',
        'mypy',
        
        # Exclude unnecessary standard library modules
        'tkinter',
        'test',
        'distutils',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='guicli-noweb',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

# Platform-specific notes:
# 
# Windows:
#   - Binary size: ~40-50MB without browser
#   - Significantly smaller than full build
#
# macOS:
#   - May require code signing for distribution
#   - Grant Accessibility permission required
#   - Run: codesign -s "Developer ID" dist/guicli-noweb (optional)
#
# Linux:
#   - Requires X11 or Wayland for desktop automation
#   - May need additional system dependencies
#
# Limitations:
#   - Web automation commands (web.navigate, web.click, etc.) will not work
#   - Scripts containing web actions will fail with appropriate error message
#   - Use this build only for desktop automation workflows
