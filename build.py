#!/usr/bin/env python3
"""
Cross-platform build script for guicli
Alternative to Makefile for platforms without make

Usage:
    python build.py --help
    python build.py build-win
    python build.py build-mac --sign "Developer ID"
    python build.py build-linux
    python build.py build-no-web
    python build.py clean

Requirements: 12.1, 12.2, 12.3, 12.5, 12.6, 12.7
"""

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


class BuildSystem:
    """Cross-platform build system for guicli"""
    
    def __init__(self):
        self.root_dir = Path(__file__).parent
        self.dist_dir = self.root_dir / "dist"
        self.build_dir = self.root_dir / "build"
        self.spec_file = self.root_dir / "guicli.spec"
        self.spec_file_noweb = self.root_dir / "guicli-noweb.spec"
        self.system = platform.system()
        
    def clean(self):
        """Remove build artifacts"""
        print("Cleaning build artifacts...")
        
        if self.build_dir.exists():
            shutil.rmtree(self.build_dir)
            print(f"  Removed {self.build_dir}")
            
        if self.dist_dir.exists():
            shutil.rmtree(self.dist_dir)
            print(f"  Removed {self.dist_dir}")
            
        print("Clean complete.")
        
    def run_command(self, cmd, check=True, shell=False):
        """Run a shell command"""
        print(f"  Running: {' '.join(cmd) if isinstance(cmd, list) else cmd}")
        result = subprocess.run(
            cmd,
            check=check,
            shell=shell,
            capture_output=False,
            text=True
        )
        return result.returncode == 0
        
    def install_deps(self):
        """Install Python dependencies"""
        print("Installing Python dependencies...")
        
        self.run_command([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
        self.run_command([sys.executable, "-m", "pip", "install", "-e", "."])
        self.run_command([sys.executable, "-m", "pip", "install", "pyinstaller"])
        
        print("Dependencies installed.")
        
    def install_playwright(self):
        """Install Playwright browsers"""
        print("Installing Playwright browsers...")
        
        self.run_command([sys.executable, "-m", "playwright", "install", "chromium"])
        
        print("Playwright browsers installed.")
        
    def get_playwright_cache_dir(self):
        """Get Playwright cache directory based on OS"""
        if self.system == "Windows":
            return Path.home() / "AppData" / "Local" / "ms-playwright"
        elif self.system == "Darwin":
            return Path.home() / "Library" / "Caches" / "ms-playwright"
        else:  # Linux
            return Path.home() / ".cache" / "ms-playwright"
            
    def copy_playwright_browsers(self):
        """Copy Playwright browsers to dist directory"""
        print("Copying Playwright browsers to dist...")
        
        cache_dir = self.get_playwright_cache_dir()
        if not cache_dir.exists():
            print(f"  WARNING: Playwright cache not found at {cache_dir}")
            print("  Browsers may need to be installed separately")
            return False
            
        dest_dir = self.dist_dir / "ms-playwright"
        dest_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            shutil.copytree(cache_dir, dest_dir, dirs_exist_ok=True)
            print(f"  Copied browsers from {cache_dir}")
            return True
        except Exception as e:
            print(f"  WARNING: Failed to copy browsers: {e}")
            return False
            
    def build_windows(self):
        """Build for Windows"""
        print("Building guicli for Windows...")
        print(f"Platform: {self.system}")
        print(f"Spec file: {self.spec_file}")
        print()
        
        # Step 1: Clean
        print("Step 1: Cleaning previous builds...")
        self.clean()
        
        # Step 2: PyInstaller
        print("Step 2: Running PyInstaller...")
        if not self.run_command([
            sys.executable, "-m", "PyInstaller",
            str(self.spec_file),
            "--clean",
            "--noconfirm"
        ]):
            print("ERROR: PyInstaller failed")
            return False
            
        # Step 3: Install Playwright
        print("Step 3: Installing Playwright Chromium...")
        self.install_playwright()
        
        # Step 4: Copy browsers
        print("Step 4: Copying Playwright browsers to dist...")
        self.copy_playwright_browsers()
        
        print()
        print("Build complete!")
        print(f"Binary location: {self.dist_dir / 'guicli.exe'}")
        print("Binary size: ~150-200MB (with Chromium)")
        print()
        print("To test the build:")
        print(f"  {self.dist_dir / 'guicli.exe'} --help")
        print()
        
        return True
        
    def build_macos(self, codesign_identity=None):
        """Build for macOS"""
        print("Building guicli for macOS...")
        print(f"Platform: {self.system}")
        print(f"Spec file: {self.spec_file}")
        print()
        
        # Step 1: Clean
        print("Step 1: Cleaning previous builds...")
        self.clean()
        
        # Step 2: PyInstaller
        print("Step 2: Running PyInstaller...")
        if not self.run_command([
            sys.executable, "-m", "PyInstaller",
            str(self.spec_file),
            "--clean",
            "--noconfirm"
        ]):
            print("ERROR: PyInstaller failed")
            return False
            
        # Step 3: Install Playwright
        print("Step 3: Installing Playwright Chromium...")
        self.install_playwright()
        
        # Step 4: Copy browsers
        print("Step 4: Copying Playwright browsers to dist...")
        self.copy_playwright_browsers()
        
        # Step 5: Set permissions
        print("Step 5: Setting executable permissions...")
        binary_path = self.dist_dir / "guicli"
        os.chmod(binary_path, 0o755)
        
        # Step 6: Code signing (optional)
        if codesign_identity:
            print("Step 6: Code signing (optional)...")
            if self.run_command([
                "codesign",
                "-s", codesign_identity,
                "--force",
                "--deep",
                str(binary_path)
            ], check=False):
                print("Code signing complete.")
            else:
                print("WARNING: Code signing failed")
        else:
            print("Step 6: Skipping code signing (no identity provided)")
            print("To enable signing, use --sign option:")
            print('  python build.py build-mac --sign "Developer ID Application: Your Name"')
            
        print()
        print("Build complete!")
        print(f"Binary location: {binary_path}")
        print("Binary size: ~150-200MB (with Chromium)")
        print()
        print("IMPORTANT: Grant Accessibility permission before running:")
        print("  System Preferences > Security & Privacy > Privacy > Accessibility")
        print()
        print("To test the build:")
        print(f"  {binary_path} --help")
        print()
        
        return True
        
    def build_linux(self):
        """Build for Linux"""
        print("Building guicli for Linux...")
        print(f"Platform: {self.system}")
        print(f"Spec file: {self.spec_file}")
        print()
        
        # Step 1: Clean
        print("Step 1: Cleaning previous builds...")
        self.clean()
        
        # Step 2: PyInstaller
        print("Step 2: Running PyInstaller...")
        if not self.run_command([
            sys.executable, "-m", "PyInstaller",
            str(self.spec_file),
            "--clean",
            "--noconfirm"
        ]):
            print("ERROR: PyInstaller failed")
            return False
            
        # Step 3: Install Playwright with deps
        print("Step 3: Installing Playwright Chromium with dependencies...")
        self.run_command([
            sys.executable, "-m", "playwright",
            "install", "chromium", "--with-deps"
        ])
        
        # Step 4: Copy browsers
        print("Step 4: Copying Playwright browsers to dist...")
        self.copy_playwright_browsers()
        
        # Step 5: Set permissions
        print("Step 5: Setting executable permissions...")
        binary_path = self.dist_dir / "guicli"
        os.chmod(binary_path, 0o755)
        
        print()
        print("Build complete!")
        print(f"Binary location: {binary_path}")
        print("Binary size: ~150-200MB (with Chromium)")
        print()
        print("IMPORTANT: Ensure X11 or Wayland is available for desktop automation")
        print()
        print("To test the build:")
        print(f"  {binary_path} --help")
        print()
        
        return True
        
    def build_no_web(self):
        """Build lightweight version without web automation"""
        print("Building guicli (no-web) - Lightweight version...")
        print(f"Platform: {self.system}")
        print(f"Spec file: {self.spec_file_noweb}")
        print()
        print("This build EXCLUDES:")
        print("  - Playwright web automation")
        print("  - Chromium browser bundle")
        print()
        
        # Step 1: Clean
        print("Step 1: Cleaning previous builds...")
        self.clean()
        
        # Step 2: PyInstaller
        print("Step 2: Running PyInstaller...")
        if not self.run_command([
            sys.executable, "-m", "PyInstaller",
            str(self.spec_file_noweb),
            "--clean",
            "--noconfirm"
        ]):
            print("ERROR: PyInstaller failed")
            return False
            
        # Step 3: Set permissions (Unix-like systems)
        if self.system != "Windows":
            print("Step 3: Setting executable permissions...")
            binary_path = self.dist_dir / "guicli-noweb"
            os.chmod(binary_path, 0o755)
            
        print()
        print("Build complete!")
        
        if self.system == "Windows":
            binary_path = self.dist_dir / "guicli-noweb.exe"
        else:
            binary_path = self.dist_dir / "guicli-noweb"
            
        print(f"Binary location: {binary_path}")
        print("Binary size: ~40-50MB (without Chromium)")
        print()
        print("To test the build:")
        print(f"  {binary_path} --help")
        print()
        print("LIMITATIONS:")
        print("  - Web automation commands will NOT work")
        print("  - Use only for desktop automation workflows")
        print()
        
        return True


def main():
    parser = argparse.ArgumentParser(
        description="Cross-platform build script for guicli",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        "command",
        choices=[
            "build-win", "build-mac", "build-linux",
            "build-all", "build-no-web",
            "clean", "install-deps", "install-playwright"
        ],
        help="Build command to execute"
    )
    
    parser.add_argument(
        "--sign",
        metavar="IDENTITY",
        help="Code signing identity for macOS (optional)"
    )
    
    args = parser.parse_args()
    
    builder = BuildSystem()
    
    try:
        if args.command == "clean":
            builder.clean()
            
        elif args.command == "install-deps":
            builder.install_deps()
            
        elif args.command == "install-playwright":
            builder.install_playwright()
            
        elif args.command == "build-win":
            if builder.system != "Windows":
                print(f"WARNING: Building for Windows on {builder.system}")
                print("Cross-compilation may not work correctly")
            success = builder.build_windows()
            sys.exit(0 if success else 1)
            
        elif args.command == "build-mac":
            if builder.system != "Darwin":
                print(f"WARNING: Building for macOS on {builder.system}")
                print("Cross-compilation may not work correctly")
            success = builder.build_macos(args.sign)
            sys.exit(0 if success else 1)
            
        elif args.command == "build-linux":
            if builder.system != "Linux":
                print(f"WARNING: Building for Linux on {builder.system}")
                print("Cross-compilation may not work correctly")
            success = builder.build_linux()
            sys.exit(0 if success else 1)
            
        elif args.command == "build-all":
            print("Building for detected platform...")
            print(f"Detected OS: {builder.system}")
            print()
            
            if builder.system == "Windows":
                success = builder.build_windows()
            elif builder.system == "Darwin":
                success = builder.build_macos(args.sign)
            elif builder.system == "Linux":
                success = builder.build_linux()
            else:
                print(f"ERROR: Unsupported platform: {builder.system}")
                sys.exit(1)
                
            sys.exit(0 if success else 1)
            
        elif args.command == "build-no-web":
            success = builder.build_no_web()
            sys.exit(0 if success else 1)
            
    except KeyboardInterrupt:
        print("\nBuild interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\nERROR: Build failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
