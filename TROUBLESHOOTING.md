# guicli Troubleshooting Guide

Common issues and solutions for guicli.

## Table of Contents

- [Installation Issues](#installation-issues)
- [Permission Issues](#permission-issues)
- [Desktop Automation Issues](#desktop-automation-issues)
- [Web Automation Issues](#web-automation-issues)
- [Template Matching Issues](#template-matching-issues)
- [Script Execution Issues](#script-execution-issues)
- [Performance Issues](#performance-issues)
- [Platform-Specific Issues](#platform-specific-issues)

## Installation Issues

### Issue: pip install fails with dependency errors

**Symptoms:**
```
ERROR: Could not find a version that satisfies the requirement...
```

**Solutions:**

1. **Update pip:**
   ```bash
   python -m pip install --upgrade pip
   ```

2. **Install with specific Python version:**
   ```bash
   python3.8 -m pip install guicli
   ```

3. **Install dependencies separately:**
   ```bash
   pip install pyautogui pynput playwright opencv-python pyyaml click
   pip install guicli
   ```

### Issue: Playwright browsers not installed

**Symptoms:**
```
Error: Executable doesn't exist at /path/to/chromium
```

**Solution:**
```bash
playwright install chromium
# Or install all browsers
playwright install
```

### Issue: OpenCV import error on Linux

**Symptoms:**
```
ImportError: libGL.so.1: cannot open shared object file
```

**Solution:**
```bash
# Ubuntu/Debian
sudo apt-get install libgl1-mesa-glx

# Fedora
sudo dnf install mesa-libGL
```

## Permission Issues

### macOS: Accessibility Permission Denied

**Symptoms:**
```
PlatformError: Accessibility permission required
```

**Solution:**

1. Open **System Preferences** → **Security & Privacy** → **Privacy**
2. Select **Accessibility** from the left sidebar
3. Click the lock icon and enter your password
4. Click **+** and add your terminal application (Terminal.app, iTerm2, etc.)
5. Check the box next to the terminal app
6. Restart your terminal

**Alternative for Python:**
If running from Python directly, add Python to Accessibility:
1. Find Python executable: `which python3`
2. Add that executable to Accessibility list

### macOS: Screen Recording Permission Denied

**Symptoms:**
Screenshots are black or fail silently

**Solution:**

1. Open **System Preferences** → **Security & Privacy** → **Privacy**
2. Select **Screen Recording** from the left sidebar
3. Add your terminal application
4. Restart your terminal

### Windows: Input Simulation Blocked

**Symptoms:**
Clicks and keystrokes don't work

**Solution:**

1. **Run as Administrator** (right-click → Run as administrator)
2. **Disable User Account Control (UAC) temporarily:**
   - Control Panel → User Accounts → Change User Account Control settings
   - Move slider to "Never notify"
   - Restart computer
3. **Check antivirus:** Some antivirus software blocks input simulation

### Linux: X11 Permission Issues

**Symptoms:**
```
Xlib: extension "XTEST" missing on display
```

**Solution:**

1. **Install X11 dependencies:**
   ```bash
   # Ubuntu/Debian
   sudo apt-get install xserver-xorg-core xserver-xorg-input-all

   # Fedora
   sudo dnf install xorg-x11-server-Xorg
   ```

2. **For Wayland users:**
   ```bash
   # Switch to X11 session or use XWayland
   # Log out and select "Ubuntu on Xorg" at login screen
   ```

## Desktop Automation Issues

### Issue: Clicks are offset or inaccurate

**Symptoms:**
Clicks land in wrong positions

**Solutions:**

1. **Check screen scaling:**
   - Windows: Display Settings → Scale should be 100%
   - macOS: System Preferences → Displays → Resolution should be "Default"
   - Linux: Display settings → Scale should be 100%

2. **Disable jitter for testing:**
   ```bash
   guicli click --x 500 --y 400 --jitter 0
   ```

3. **Verify coordinates:**
   ```bash
   # Get current mouse position
   python -c "import pyautogui; print(pyautogui.position())"
   ```

4. **Check multi-monitor setup:**
   - Coordinates are relative to primary monitor
   - Use `screenshot` to verify screen layout

### Issue: Hotkeys don't work

**Symptoms:**
Keyboard shortcuts are not triggered

**Solutions:**

1. **Check key names:**
   ```yaml
   # Correct
   keys: ["ctrl", "c"]
   
   # Incorrect
   keys: ["control", "c"]  # Wrong name
   ```

2. **Platform-specific modifiers:**
   ```yaml
   # macOS
   keys: ["cmd", "c"]
   
   # Windows/Linux
   keys: ["ctrl", "c"]
   ```

3. **Test with simple hotkey:**
   ```bash
   guicli hotkey --keys "ctrl+c"
   ```

### Issue: Typing is too fast or too slow

**Symptoms:**
Characters are missed or typing takes too long

**Solutions:**

1. **Adjust typing delays:**
   ```bash
   # Slower
   guicli type --text "Hello" --delay-min 0.1 --delay-max 0.3
   
   # Faster
   guicli type --text "Hello" --delay-min 0.02 --delay-max 0.05
   ```

2. **Check if application can keep up:**
   - Some applications have input lag
   - Add `wait` steps between typing

### Issue: Mouse movement is jerky

**Symptoms:**
Mouse doesn't move smoothly

**Solutions:**

1. **Adjust speed:**
   ```bash
   # Slower, smoother
   guicli move --x 800 --y 600 --speed 0.5
   ```

2. **Check system performance:**
   - Close other applications
   - Check CPU usage

## Web Automation Issues

### Issue: Browser doesn't launch

**Symptoms:**
```
WebError: Failed to launch browser
```

**Solutions:**

1. **Reinstall Playwright browsers:**
   ```bash
   playwright install --force chromium
   ```

2. **Try different browser:**
   ```bash
   guicli web --url https://example.com --browser firefox
   ```

3. **Check browser path:**
   ```bash
   playwright install --help
   ```

4. **Run in headless mode:**
   ```bash
   guicli web --url https://example.com --headless
   ```

### Issue: Element not found

**Symptoms:**
```
ElementNotFoundError: Element '#username' not found after 10s timeout
```

**Solutions:**

1. **Increase timeout:**
   ```bash
   guicli web --url https://example.com --click "#button" --timeout 30
   ```

2. **Wait for page to load:**
   ```yaml
   - type: web.navigate
     url: "https://example.com"
   
   - type: wait
     seconds: 3
   
   - type: web.click
     selector: "#button"
   ```

3. **Try different selector:**
   ```yaml
   # CSS selector
   selector: "#login-button"
   
   # Text selector (more reliable)
   selector: "text=Login"
   
   # XPath
   selector: "//button[@id='login']"
   ```

4. **Check if element is in iframe:**
   - Elements in iframes require special handling
   - Use browser DevTools to inspect element

### Issue: Navigation timeout

**Symptoms:**
```
WebError: Navigation timeout exceeded
```

**Solutions:**

1. **Increase navigation timeout:**
   ```yaml
   - type: web.navigate
     url: "https://slow-site.com"
     timeout: 60
   ```

2. **Check internet connection:**
   ```bash
   ping example.com
   ```

3. **Try headless mode:**
   ```bash
   guicli web --url https://example.com --headless
   ```

### Issue: Screenshots are blank

**Symptoms:**
Web screenshots are empty or black

**Solutions:**

1. **Wait for page to render:**
   ```yaml
   - type: web.navigate
     url: "https://example.com"
   
   - type: wait
     seconds: 3
   
   - type: web.screenshot
     output: "page.png"
   ```

2. **Use full page screenshot:**
   ```yaml
   - type: web.screenshot
     output: "page.png"
     full_page: true
   ```

## Template Matching Issues

### Issue: Template not found

**Symptoms:**
```
TemplateNotFoundError: Template 'button.png' not found after 3 retries
```

**Solutions:**

1. **Verify template file exists:**
   ```bash
   ls -la buttons/ok.png
   ```

2. **Check template quality:**
   - Template should be clear and distinct
   - Avoid templates with dynamic content (timestamps, counters)
   - Capture at same resolution as target screen

3. **Lower threshold:**
   ```yaml
   - type: desktop.find_click
     template: "button.png"
     threshold: 0.7  # Lower = more lenient
   ```

4. **Increase retries and timeout:**
   ```yaml
   - type: desktop.find_click
     template: "button.png"
     retries: 5
     timeout: 15
   ```

5. **Add wait before finding:**
   ```yaml
   - type: wait
     seconds: 2
   
   - type: desktop.find_click
     template: "button.png"
   ```

### Issue: Wrong element matched

**Symptoms:**
Template matching finds wrong element

**Solutions:**

1. **Increase threshold:**
   ```yaml
   - type: desktop.find_click
     template: "button.png"
     threshold: 0.9  # Higher = more strict
   ```

2. **Use more specific template:**
   - Include more context in template image
   - Make template more unique

3. **Use region to limit search:**
   ```yaml
   - type: desktop.find_click
     template: "button.png"
     region: [0, 0, 800, 600]  # Search only in this area
   ```

### Issue: Template matching is slow

**Symptoms:**
Finding templates takes too long

**Solutions:**

1. **Use smaller templates:**
   - Crop template to minimum necessary size
   - Remove unnecessary background

2. **Use region to limit search:**
   ```yaml
   - type: desktop.find_click
     template: "button.png"
     region: [400, 300, 600, 400]
   ```

3. **Lower threshold:**
   ```yaml
   threshold: 0.75  # Faster matching
   ```

## Script Execution Issues

### Issue: Script parsing error

**Symptoms:**
```
ScriptError: Invalid YAML syntax at line 15
```

**Solutions:**

1. **Check YAML syntax:**
   - Use proper indentation (2 or 4 spaces, not tabs)
   - Quote strings with special characters
   - Use YAML validator online

2. **Common YAML mistakes:**
   ```yaml
   # Wrong: tabs instead of spaces
   steps:
   	- type: desktop.click
   
   # Correct: spaces for indentation
   steps:
     - type: desktop.click
   
   # Wrong: missing quotes
   text: Hello: World
   
   # Correct: quoted string
   text: "Hello: World"
   ```

3. **Try JSON format:**
   - JSON has stricter syntax checking
   - Easier to validate

### Issue: Script stops unexpectedly

**Symptoms:**
Script execution stops before completing all steps

**Solutions:**

1. **Check logs:**
   ```bash
   guicli run --script workflow.yaml --log execution.jsonl
   # Review execution.jsonl for errors
   ```

2. **Run with dry-run first:**
   ```bash
   guicli run --script workflow.yaml --dry-run
   ```

3. **Add error handling:**
   - Increase retries for unreliable steps
   - Add longer waits between steps

4. **Test steps individually:**
   ```bash
   # Test each step separately
   guicli click --x 500 --y 400
   guicli type --text "Hello"
   ```

### Issue: Steps execute in wrong order

**Symptoms:**
Actions happen out of sequence

**Solutions:**

1. **Add wait steps:**
   ```yaml
   - type: desktop.click
     x: 500
     y: 400
   
   - type: wait
     seconds: 2  # Wait for UI to update
   
   - type: desktop.type
     text: "Hello"
   ```

2. **Check script structure:**
   - Ensure steps are in correct order
   - Verify indentation is correct

## Performance Issues

### Issue: High CPU usage

**Symptoms:**
guicli uses excessive CPU

**Solutions:**

1. **Close unnecessary applications**

2. **Use headless mode for web:**
   ```bash
   guicli web --url https://example.com --headless
   ```

3. **Reduce template matching frequency:**
   - Use fixed coordinates when possible
   - Increase wait times between finds

### Issue: High memory usage

**Symptoms:**
Memory usage grows over time

**Solutions:**

1. **Break large scripts into smaller ones:**
   ```bash
   guicli run --script part1.yaml
   guicli run --script part2.yaml
   guicli run --script part3.yaml
   ```

2. **Close browser between scripts:**
   - Each web session creates new browser instance
   - Browser is cleaned up at end of script

3. **Limit screenshot frequency:**
   - Screenshots consume memory
   - Only capture when necessary

### Issue: Slow execution

**Symptoms:**
Scripts take too long to run

**Solutions:**

1. **Reduce humanization delays:**
   ```yaml
   config:
     jitter: 1
     speed: 2.0
     delay_min: 0.02
     delay_max: 0.05
   ```

2. **Remove unnecessary waits:**
   ```yaml
   # Only wait when necessary
   - type: wait
     seconds: 1  # Not 5
   ```

3. **Use headless browser:**
   ```yaml
   config:
     browser: chromium
     headless: true
   ```

## Platform-Specific Issues

### Windows

**Issue: Antivirus blocks execution**

**Solution:**
- Add guicli to antivirus exceptions
- Temporarily disable real-time protection for testing

**Issue: High DPI scaling causes offset clicks**

**Solution:**
- Set display scaling to 100%
- Or adjust coordinates proportionally

### macOS

**Issue: "guicli" cannot be opened because the developer cannot be verified**

**Solution:**
```bash
# Remove quarantine attribute
xattr -d com.apple.quarantine guicli

# Or allow in System Preferences
# System Preferences → Security & Privacy → General → "Open Anyway"
```

**Issue: Keyboard shortcuts don't work in some apps**

**Solution:**
- Some apps require Accessibility permission
- Grant permission to both Terminal and Python

### Linux

**Issue: Wayland compatibility**

**Solution:**
```bash
# Switch to X11 session
# Or set environment variable
export GDK_BACKEND=x11
guicli click --x 500 --y 400
```

**Issue: Missing dependencies**

**Solution:**
```bash
# Ubuntu/Debian
sudo apt-get install python3-tk python3-dev scrot xdotool

# Fedora
sudo dnf install python3-tkinter python3-devel scrot xdotool
```

## Getting More Help

### Enable Debug Logging

```bash
# Set environment variable
export GUICLI_DEBUG=1
guicli run --script workflow.yaml --log debug.jsonl
```

### Collect Diagnostic Information

```bash
# System information
uname -a
python --version
pip list | grep -E "pyautogui|playwright|opencv"

# Screen information
python -c "import pyautogui; print(pyautogui.size())"

# Test basic functionality
guicli click --x 100 --y 100 --dry-run
```

### Report Issues

When reporting issues, include:

1. **Operating system and version**
2. **Python version**: `python --version`
3. **guicli version**: `guicli --version`
4. **Full error message**
5. **Steps to reproduce**
6. **Script file (if applicable)**
7. **Log file**: `--log output.jsonl`

Submit issues at: https://github.com/yourusername/guicli/issues

## See Also

- [README.md](README.md) - Installation and quick start
- [USAGE.md](USAGE.md) - Command reference
- [SCRIPTING.md](SCRIPTING.md) - Script format documentation
