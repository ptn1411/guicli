# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for guicli with full web automation support.

This build includes:
- Desktop automation (PyAutoGUI, pynput)
- Web automation (Playwright with Chromium)
- Computer vision (OpenCV)
- Script execution (YAML/JSON)

Build command:
    pyinstaller guicli.spec

Requirements: 12.1, 12.2, 12.3, 12.5, 12.6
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
        # Playwright and dependencies
        'playwright',
        'playwright.sync_api',
        'playwright._impl',
        'playwright._impl._api_structures',
        'playwright._impl._api_types',
        'playwright._impl._browser',
        'playwright._impl._browser_context',
        'playwright._impl._page',
        'playwright._impl._element_handle',
        'playwright._impl._frame',
        'playwright._impl._network',
        'greenlet',
        'greenlet._greenlet',
        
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
        
        # guicli modules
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
        'guicli.adapters.web',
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
    name='guicli',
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
#   - Chromium will be bundled separately via playwright install
#   - Binary size: ~150-200MB with browser
#   - Run: playwright install chromium after build
#
# macOS:
#   - May require code signing for distribution
#   - Grant Accessibility permission required
#   - Run: codesign -s "Developer ID" dist/guicli (optional)
#
# Linux:
#   - Requires X11 or Wayland for desktop automation
#   - May need additional system dependencies
#   - Run: playwright install chromium --with-deps
