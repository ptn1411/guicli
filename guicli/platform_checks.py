"""
Platform-specific permission checks for guicli.
"""

import platform
import sys
from typing import Optional

from guicli.exceptions import PlatformError


def get_os_name() -> str:
    """
    Get the current operating system name.
    
    Returns:
        str: 'macos', 'windows', or 'linux'
    """
    system = platform.system().lower()
    if system == 'darwin':
        return 'macos'
    elif system == 'windows':
        return 'windows'
    elif system == 'linux':
        return 'linux'
    else:
        return system


def check_macos_accessibility() -> bool:
    """
    Check if the application has macOS Accessibility permission.
    
    This permission is required for PyAutoGUI and pynput to control
    mouse and keyboard on macOS.
    
    Returns:
        bool: True if permission is granted, False otherwise
        
    Raises:
        PlatformError: If running on macOS without Accessibility permission
    """
    if get_os_name() != 'macos':
        return True
    
    try:
        # Try to import and use PyObjC to check accessibility
        from Quartz import (
            CGWindowListCopyWindowInfo,
            kCGWindowListOptionOnScreenOnly,
            kCGNullWindowID
        )
        
        # Attempt to get window list - this requires Accessibility permission
        window_list = CGWindowListCopyWindowInfo(
            kCGWindowListOptionOnScreenOnly,
            kCGNullWindowID
        )
        
        # If we can get the window list, we have permission
        if window_list is not None:
            return True
        else:
            instructions = get_permission_instructions('macos')
            raise PlatformError(
                f"macOS Accessibility permission required.\n\n{instructions}"
            )
            
    except ImportError:
        # PyObjC not available, try alternative check using pyautogui
        try:
            import pyautogui
            # Try to get mouse position - this will fail without permission
            pyautogui.position()
            return True
        except Exception:
            instructions = get_permission_instructions('macos')
            raise PlatformError(
                f"macOS Accessibility permission required.\n\n{instructions}"
            )
    except Exception as e:
        # If we get any error accessing window info, assume no permission
        instructions = get_permission_instructions('macos')
        raise PlatformError(
            f"macOS Accessibility permission required.\n\n{instructions}"
        )


def check_windows_input_permission() -> bool:
    """
    Check if the application has Windows input simulation permission.
    
    On Windows, most applications can simulate input by default, but
    some security software or UAC settings may block it.
    
    Returns:
        bool: True if permission is available, False otherwise
        
    Raises:
        PlatformError: If running on Windows without input simulation permission
    """
    if get_os_name() != 'windows':
        return True
    
    try:
        import pyautogui
        
        # Try to get mouse position - basic check
        current_pos = pyautogui.position()
        
        # Try a minimal mouse movement to test input permission
        # Move by 0 pixels (no actual movement) to test if we can send input
        try:
            pyautogui.moveRel(0, 0, duration=0)
            return True
        except Exception as e:
            instructions = get_permission_instructions('windows')
            raise PlatformError(
                f"Windows input simulation permission required.\n\n{instructions}"
            )
            
    except ImportError:
        # PyAutoGUI not available
        raise PlatformError(
            "PyAutoGUI not installed. Please install guicli with desktop support."
        )
    except Exception as e:
        instructions = get_permission_instructions('windows')
        raise PlatformError(
            f"Windows input simulation permission required.\n\n{instructions}"
        )


def get_permission_instructions(os_name: str) -> str:
    """
    Get platform-specific instructions for granting required permissions.
    
    Args:
        os_name: Operating system name ('macos', 'windows', or 'linux')
        
    Returns:
        str: Detailed instructions for granting permissions
    """
    instructions = {
        'macos': """
macOS Accessibility Permission Instructions:

1. Open System Preferences (or System Settings on macOS 13+)
2. Go to Security & Privacy → Privacy → Accessibility
3. Click the lock icon to make changes (enter your password)
4. Find your terminal application in the list:
   - Terminal.app
   - iTerm2
   - VS Code
   - Or the application running guicli
5. Check the box next to the application to grant permission
6. If the application is not in the list, click the '+' button to add it
7. Restart your terminal or application
8. Run guicli again

Note: You may need to grant permission to both your terminal and Python.

For more information, visit:
https://support.apple.com/guide/mac-help/allow-accessibility-apps-control-mac-mh43185
""",
        'windows': """
Windows Input Simulation Permission Instructions:

1. Ensure you are running the terminal as Administrator:
   - Right-click on Command Prompt or PowerShell
   - Select "Run as administrator"

2. If using antivirus or security software:
   - Add guicli or Python to the allowed applications list
   - Check if "Input Monitoring" or similar features are blocking automation

3. Check User Account Control (UAC) settings:
   - Open Control Panel → User Accounts → Change User Account Control settings
   - Ensure UAC is not set to the highest level (which blocks automation)
   - Recommended: Set to second level from bottom

4. If using Windows Defender:
   - Open Windows Security → Virus & threat protection
   - Go to "Manage settings"
   - Add Python or guicli to exclusions if needed

5. Restart your terminal and try again

Note: Some enterprise environments may have policies that prevent input automation.
Contact your IT administrator if issues persist.
""",
        'linux': """
Linux Permission Instructions:

Most Linux distributions allow input automation by default. If you encounter issues:

1. Ensure your user is in the 'input' group:
   sudo usermod -a -G input $USER

2. For X11 systems:
   - Ensure XTEST extension is enabled
   - Check with: xdpyinfo | grep XTEST

3. For Wayland systems:
   - Some Wayland compositors restrict input automation
   - Consider switching to X11 session for automation
   - Or check compositor-specific settings

4. Check if running in a sandboxed environment:
   - Flatpak, Snap, or containers may restrict input access
   - Run guicli outside the sandbox or grant necessary permissions

5. Log out and log back in after making changes

For more help, consult your distribution's documentation.
"""
    }
    
    return instructions.get(os_name, f"No specific instructions available for OS: {os_name}")


def check_platform_permissions() -> bool:
    """
    Check platform-specific permissions based on current OS.
    
    This is a convenience function that calls the appropriate
    permission check for the current operating system.
    
    Returns:
        bool: True if all required permissions are granted
        
    Raises:
        PlatformError: If required permissions are missing
    """
    os_name = get_os_name()
    
    if os_name == 'macos':
        return check_macos_accessibility()
    elif os_name == 'windows':
        return check_windows_input_permission()
    elif os_name == 'linux':
        # Linux typically doesn't require special permission checks
        return True
    else:
        # Unknown OS - proceed with caution
        return True
