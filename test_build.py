#!/usr/bin/env python3
"""
Test script to validate guicli builds

This script tests that the built binaries work correctly
by running basic commands and checking outputs.

Usage:
    python test_build.py
    python test_build.py --binary dist/guicli
    python test_build.py --binary dist/guicli-noweb --no-web

Requirements: 12.7 (testing builds)
"""

import argparse
import platform
import subprocess
import sys
from pathlib import Path


class BuildTester:
    """Test guicli builds"""
    
    def __init__(self, binary_path, test_web=True):
        self.binary_path = Path(binary_path)
        self.test_web = test_web
        self.system = platform.system()
        self.passed = 0
        self.failed = 0
        
    def run_command(self, args, expect_success=True):
        """Run a command and check result"""
        cmd = [str(self.binary_path)] + args
        print(f"  Testing: {' '.join(cmd)}")
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if expect_success:
                if result.returncode == 0:
                    print("    ✓ PASS")
                    self.passed += 1
                    return True
                else:
                    print(f"    ✗ FAIL: Exit code {result.returncode}")
                    print(f"    Error: {result.stderr}")
                    self.failed += 1
                    return False
            else:
                if result.returncode != 0:
                    print("    ✓ PASS (expected failure)")
                    self.passed += 1
                    return True
                else:
                    print("    ✗ FAIL: Should have failed but succeeded")
                    self.failed += 1
                    return False
                    
        except subprocess.TimeoutExpired:
            print("    ✗ FAIL: Command timeout")
            self.failed += 1
            return False
        except Exception as e:
            print(f"    ✗ FAIL: {e}")
            self.failed += 1
            return False
            
    def test_help(self):
        """Test --help command"""
        print("\n1. Testing --help command...")
        return self.run_command(["--help"])
        
    def test_version(self):
        """Test --version command"""
        print("\n2. Testing --version command...")
        # Note: This might fail if --version is not implemented
        return self.run_command(["--version"], expect_success=False)
        
    def test_dry_run_click(self):
        """Test dry-run click command"""
        print("\n3. Testing dry-run click...")
        return self.run_command([
            "click",
            "--x", "100",
            "--y", "100",
            "--dry-run"
        ])
        
    def test_dry_run_move(self):
        """Test dry-run move command"""
        print("\n4. Testing dry-run move...")
        return self.run_command([
            "move",
            "--x", "200",
            "--y", "200",
            "--dry-run"
        ])
        
    def test_dry_run_type(self):
        """Test dry-run type command"""
        print("\n5. Testing dry-run type...")
        return self.run_command([
            "type",
            "--text", "Hello World",
            "--dry-run"
        ])
        
    def test_dry_run_wait(self):
        """Test dry-run wait command"""
        print("\n6. Testing dry-run wait...")
        return self.run_command([
            "wait",
            "--seconds", "1",
            "--dry-run"
        ])
        
    def test_invalid_command(self):
        """Test invalid command (should fail)"""
        print("\n7. Testing invalid command...")
        return self.run_command(["invalid-command"], expect_success=False)
        
    def test_web_commands(self):
        """Test web commands (if web support enabled)"""
        if not self.test_web:
            print("\n8. Skipping web commands (no-web build)")
            return True
            
        print("\n8. Testing dry-run web navigation...")
        return self.run_command([
            "web",
            "--url", "https://example.com",
            "--dry-run"
        ])
        
    def test_binary_exists(self):
        """Test that binary exists and is executable"""
        print("\n0. Checking binary...")
        
        if not self.binary_path.exists():
            print(f"    ✗ FAIL: Binary not found at {self.binary_path}")
            self.failed += 1
            return False
            
        if not self.binary_path.is_file():
            print(f"    ✗ FAIL: {self.binary_path} is not a file")
            self.failed += 1
            return False
            
        # Check if executable (Unix-like systems)
        if self.system != "Windows":
            import os
            if not os.access(self.binary_path, os.X_OK):
                print(f"    ✗ FAIL: Binary is not executable")
                self.failed += 1
                return False
                
        size_mb = self.binary_path.stat().st_size / (1024 * 1024)
        print(f"    ✓ Binary exists: {self.binary_path}")
        print(f"    ✓ Size: {size_mb:.1f} MB")
        
        # Check size expectations
        if self.test_web:
            if size_mb > 250:
                print(f"    ⚠ WARNING: Binary larger than expected (>250MB)")
        else:
            if size_mb > 100:
                print(f"    ⚠ WARNING: No-web binary larger than expected (>100MB)")
                
        self.passed += 1
        return True
        
    def run_all_tests(self):
        """Run all tests"""
        print("=" * 60)
        print("guicli Build Test Suite")
        print("=" * 60)
        print(f"Binary: {self.binary_path}")
        print(f"Platform: {self.system}")
        print(f"Web support: {'Yes' if self.test_web else 'No'}")
        print("=" * 60)
        
        # Run tests
        self.test_binary_exists()
        self.test_help()
        self.test_version()
        self.test_dry_run_click()
        self.test_dry_run_move()
        self.test_dry_run_type()
        self.test_dry_run_wait()
        self.test_invalid_command()
        self.test_web_commands()
        
        # Summary
        print("\n" + "=" * 60)
        print("Test Summary")
        print("=" * 60)
        print(f"Passed: {self.passed}")
        print(f"Failed: {self.failed}")
        print(f"Total:  {self.passed + self.failed}")
        print("=" * 60)
        
        if self.failed == 0:
            print("✓ All tests passed!")
            return True
        else:
            print(f"✗ {self.failed} test(s) failed")
            return False


def main():
    parser = argparse.ArgumentParser(
        description="Test guicli builds"
    )
    
    parser.add_argument(
        "--binary",
        default=None,
        help="Path to binary to test (auto-detect if not specified)"
    )
    
    parser.add_argument(
        "--no-web",
        action="store_true",
        help="Test no-web build (skip web commands)"
    )
    
    args = parser.parse_args()
    
    # Auto-detect binary if not specified
    if args.binary is None:
        system = platform.system()
        if args.no_web:
            if system == "Windows":
                binary_path = "dist/guicli-noweb.exe"
            else:
                binary_path = "dist/guicli-noweb"
        else:
            if system == "Windows":
                binary_path = "dist/guicli.exe"
            else:
                binary_path = "dist/guicli"
    else:
        binary_path = args.binary
        
    # Determine if web support should be tested
    test_web = not args.no_web and "noweb" not in str(binary_path).lower()
    
    # Run tests
    tester = BuildTester(binary_path, test_web)
    success = tester.run_all_tests()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
