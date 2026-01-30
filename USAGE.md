# guicli Usage Guide

Complete reference for all guicli commands with examples.

## Table of Contents

- [Desktop Commands](#desktop-commands)
- [Web Commands](#web-commands)
- [Computer Vision](#computer-vision)
- [Script Execution](#script-execution)
- [Global Options](#global-options)
- [Configuration](#configuration)

## Desktop Commands

### click - Click at coordinates

Click the mouse at specific screen coordinates.

**Syntax:**
```bash
guicli click --x X --y Y [OPTIONS]
```

**Options:**
- `--x X`: X coordinate (required)
- `--y Y`: Y coordinate (required)
- `--button BUTTON`: Mouse button - `left`, `right`, or `middle` (default: `left`)
- `--clicks N`: Number of clicks - 1, 2, or 3 (default: 1)
- `--jitter N`: Click jitter in pixels (default: 2)

**Examples:**
```bash
# Left click at (500, 400)
guicli click --x 500 --y 400

# Right click with more jitter
guicli click --x 500 --y 400 --button right --jitter 5

# Double-click
guicli click --x 500 --y 400 --clicks 2

# Triple-click with no jitter
guicli click --x 500 --y 400 --clicks 3 --jitter 0
```

### move - Move mouse cursor

Move the mouse cursor to specific coordinates with smooth easing.

**Syntax:**
```bash
guicli move --x X --y Y [OPTIONS]
```

**Options:**
- `--x X`: Target X coordinate (required)
- `--y Y`: Target Y coordinate (required)
- `--speed N`: Movement speed multiplier (default: 1.0)
- `--jitter N`: Final position jitter (default: 2)

**Examples:**
```bash
# Move to (800, 600)
guicli move --x 800 --y 600

# Move slowly
guicli move --x 800 --y 600 --speed 0.5

# Move quickly with no jitter
guicli move --x 800 --y 600 --speed 2.0 --jitter 0
```

### type - Type text

Type text at the current cursor position with human-like delays.

**Syntax:**
```bash
guicli type --text "TEXT" [OPTIONS]
```

**Options:**
- `--text TEXT`: Text to type (required)
- `--delay-min N`: Minimum delay between keystrokes in seconds (default: 0.05)
- `--delay-max N`: Maximum delay between keystrokes in seconds (default: 0.2)

**Examples:**
```bash
# Type text with default delays
guicli type --text "Hello World"

# Type quickly
guicli type --text "Hello World" --delay-min 0.02 --delay-max 0.08

# Type slowly and carefully
guicli type --text "Hello World" --delay-min 0.1 --delay-max 0.3

# Type with quotes (escape properly)
guicli type --text "She said \"Hello\""
```

### hotkey - Press key combination

Press a keyboard shortcut or key combination.

**Syntax:**
```bash
guicli hotkey --keys "KEY1+KEY2+..."
```

**Options:**
- `--keys KEYS`: Key combination separated by `+` (required)

**Supported Keys:**
- Modifiers: `ctrl`, `alt`, `shift`, `cmd` (macOS), `win` (Windows)
- Letters: `a-z`
- Numbers: `0-9`
- Function keys: `f1-f12`
- Special: `enter`, `tab`, `space`, `backspace`, `delete`, `esc`, `up`, `down`, `left`, `right`, `home`, `end`, `pageup`, `pagedown`

**Examples:**
```bash
# Copy
guicli hotkey --keys "ctrl+c"

# Paste
guicli hotkey --keys "ctrl+v"

# Select all
guicli hotkey --keys "ctrl+a"

# Save (Ctrl+Shift+S)
guicli hotkey --keys "ctrl+shift+s"

# macOS Command+Q
guicli hotkey --keys "cmd+q"

# Alt+F4 (Windows)
guicli hotkey --keys "alt+f4"
```

### screenshot - Capture screen

Take a screenshot of the entire screen or a region.

**Syntax:**
```bash
guicli screenshot --output PATH [OPTIONS]
```

**Options:**
- `--output PATH`: Output file path (required)
- `--region X,Y,W,H`: Capture specific region (optional)

**Examples:**
```bash
# Full screen screenshot
guicli screenshot --output screenshot.png

# Capture specific region (x=100, y=100, width=800, height=600)
guicli screenshot --output region.png --region 100,100,800,600

# Save to specific directory
guicli screenshot --output ~/Desktop/capture.png
```

### wait - Pause execution

Wait for a specified duration.

**Syntax:**
```bash
guicli wait --seconds N
```

**Options:**
- `--seconds N`: Duration in seconds (can be a range like "1-3")

**Examples:**
```bash
# Wait exactly 2 seconds
guicli wait --seconds 2

# Wait random duration between 1 and 3 seconds
guicli wait --seconds "1-3"

# Wait 0.5 seconds
guicli wait --seconds 0.5
```

## Web Commands

### web - Web automation

Automate browser interactions using Playwright.

**Syntax:**
```bash
guicli web --url URL [OPTIONS]
```

**Options:**
- `--url URL`: URL to navigate to (required)
- `--click SELECTOR`: Click element matching selector
- `--type SELECTOR TEXT`: Type text into element
- `--select SELECTOR VALUE`: Select option in dropdown
- `--screenshot PATH`: Take screenshot
- `--browser BROWSER`: Browser to use - `chromium`, `firefox`, or `webkit` (default: `chromium`)
- `--headless`: Run browser in headless mode
- `--timeout N`: Element timeout in seconds (default: 10)

**Selector Types:**
- CSS: `#id`, `.class`, `tag`, `[attribute=value]`
- XPath: `//div[@id='test']`
- Text: `text=Login`, `text=/regex/`
- Data attribute: `data-testid=submit`

**Examples:**
```bash
# Navigate to URL
guicli web --url https://example.com

# Navigate and click login button
guicli web --url https://example.com --click "text=Login"

# Type into username field
guicli web --url https://example.com --type "#username" "myuser"

# Select dropdown option
guicli web --url https://example.com --select "#country" "USA"

# Take screenshot
guicli web --url https://example.com --screenshot page.png

# Use Firefox in headless mode
guicli web --url https://example.com --browser firefox --headless

# Multiple actions (chain commands)
guicli web --url https://example.com --click "#login-btn"
guicli web --url https://example.com --type "#username" "user"
guicli web --url https://example.com --type "#password" "pass"
guicli web --url https://example.com --click "button[type=submit]"
```

## Computer Vision

### find - Find and locate template

Find a UI element using template matching (image recognition).

**Syntax:**
```bash
guicli find --template PATH [OPTIONS]
```

**Options:**
- `--template PATH`: Path to template image (required)
- `--threshold N`: Match confidence threshold 0.0-1.0 (default: 0.8)
- `--retries N`: Number of retry attempts (default: 3)
- `--timeout N`: Timeout in seconds (default: 10)
- `--click`: Click on found template (find-click action)
- `--region X,Y,W,H`: Search only in specific region

**Examples:**
```bash
# Find template and print coordinates
guicli find --template buttons/ok.png

# Find with higher confidence threshold
guicli find --template buttons/ok.png --threshold 0.9

# Find and click (find-click)
guicli find --template buttons/ok.png --click

# Find with more retries
guicli find --template buttons/ok.png --retries 5 --timeout 15

# Search in specific region
guicli find --template icon.png --region 0,0,800,600
```

**Template Image Tips:**
- Use PNG format for best results
- Capture templates at the same resolution as target screen
- Avoid templates with dynamic content (timestamps, counters)
- Include enough context but not too much background
- Test templates with different lighting/themes

## Script Execution

### run - Execute script file

Run a YAML or JSON script containing multiple automation steps.

**Syntax:**
```bash
guicli run --script PATH [OPTIONS]
```

**Options:**
- `--script PATH`: Path to script file (required)
- `--log PATH`: Log execution to JSONL file
- `--dry-run`: Preview actions without executing
- `--highlight`: Highlight click areas in dry-run mode
- `--no-log-text`: Don't log sensitive text

**Examples:**
```bash
# Run script
guicli run --script workflow.yaml

# Dry-run to preview
guicli run --script workflow.yaml --dry-run

# Run with logging
guicli run --script workflow.yaml --log execution.jsonl

# Run without logging sensitive text
guicli run --script workflow.yaml --no-log-text

# Dry-run with visual highlights
guicli run --script workflow.yaml --dry-run --highlight
```

See [SCRIPTING.md](SCRIPTING.md) for script format documentation.

## Global Options

These options can be used with any command:

### --speed N
Mouse movement speed multiplier (0.1-10.0, default: 1.0)
- Lower values = slower, more careful movement
- Higher values = faster movement
- Affects `move` and `click` commands

```bash
guicli move --x 500 --y 400 --speed 0.5  # Slow
guicli move --x 500 --y 400 --speed 2.0  # Fast
```

### --jitter N
Click position jitter in pixels (default: 2)
- Adds random offset to click coordinates
- Makes clicks appear more human-like
- Set to 0 for precise clicking

```bash
guicli click --x 500 --y 400 --jitter 5   # More random
guicli click --x 500 --y 400 --jitter 0   # Exact position
```

### --delay-min N, --delay-max N
Typing delay range in seconds (default: 0.05-0.2)
- Random delay between each keystroke
- Longer delays after punctuation
- Shorter delays for spaces

```bash
guicli type --text "Hello" --delay-min 0.1 --delay-max 0.3
```

### --timeout N
Operation timeout in seconds (default: 10)
- Applies to web element finding
- Applies to template matching
- Applies to navigation

```bash
guicli web --url https://slow-site.com --timeout 30
guicli find --template button.png --timeout 15
```

### --retries N
Number of retry attempts (default: 3)
- Applies to template matching
- Applies to web element finding
- Uses exponential backoff

```bash
guicli find --template button.png --retries 5
```

### --log PATH
Log execution to JSONL file
- One JSON object per line
- Includes timestamps, actions, results
- Includes screenshots on errors

```bash
guicli click --x 500 --y 400 --log actions.jsonl
```

### --no-log-text
Don't log sensitive text content
- Redacts text from type commands
- Redacts text from web type commands
- Shows "***" instead of actual text

```bash
guicli type --text "password123" --no-log-text --log secure.jsonl
```

### --dry-run
Preview actions without executing
- Shows what would be executed
- Validates all parameters
- Displays estimated duration
- No actual clicks, typing, or navigation

```bash
guicli run --script workflow.yaml --dry-run
```

### --highlight
Highlight click areas (dry-run mode only)
- Draws rectangles around click targets
- Visual preview of automation
- Only works with --dry-run

```bash
guicli run --script workflow.yaml --dry-run --highlight
```

## Configuration

### Config File Location

`~/.guicli/config.yaml`

### Config File Format

```yaml
defaults:
  jitter: 3
  speed: 1.0
  delay_min: 0.05
  delay_max: 0.2
  timeout: 10
  retries: 3
  retry_delay: 0.5

web:
  browser: chromium
  headless: false

logging:
  console: true
  file: null
  log_text: true
  screenshot_on_error: true

profiles:
  fast:
    jitter: 1
    speed: 2.0
    delay_min: 0.02
    delay_max: 0.08
  
  careful:
    jitter: 5
    speed: 0.5
    delay_min: 0.1
    delay_max: 0.3
    retries: 5
```

### Config Priority

1. CLI flags (highest priority)
2. Config file values
3. Hardcoded defaults (lowest priority)

### Using Profiles

```bash
# Use profile from config
guicli run --script workflow.yaml --profile fast
```

## Tips and Best Practices

### Desktop Automation
- Use `screenshot` to verify screen state before clicking
- Use `wait` between actions to let UI update
- Use higher `jitter` for more natural appearance
- Test coordinates on your specific screen resolution

### Web Automation
- Prefer text selectors over CSS when possible (more stable)
- Use `--timeout` for slow-loading pages
- Take screenshots at key points for debugging
- Use `--headless` for faster execution in production

### Template Matching
- Capture templates at target resolution
- Use threshold 0.8-0.9 for most cases
- Increase retries for elements that load slowly
- Test templates with different themes/lighting

### Scripting
- Use dry-run to test scripts before execution
- Add wait steps between actions
- Use comments to document complex workflows
- Break large workflows into smaller scripts

### Security
- Use `--no-log-text` when handling passwords
- Don't commit scripts with credentials
- Use environment variables for sensitive data
- Review logs before sharing

## Examples

### Example 1: Desktop Workflow
```bash
# Open application, click button, type text
guicli hotkey --keys "cmd+space"
guicli wait --seconds 1
guicli type --text "Calculator"
guicli hotkey --keys "enter"
guicli wait --seconds 2
guicli click --x 500 --y 400
```

### Example 2: Web Form Automation
```bash
# Fill and submit login form
guicli web --url https://example.com/login --type "#username" "myuser"
guicli web --url https://example.com/login --type "#password" "mypass"
guicli web --url https://example.com/login --click "button[type=submit]"
guicli web --url https://example.com/login --screenshot "logged-in.png"
```

### Example 3: Template-based Automation
```bash
# Find and click buttons using images
guicli find --template buttons/start.png --click
guicli wait --seconds 2
guicli find --template buttons/next.png --click
guicli wait --seconds 2
guicli find --template buttons/finish.png --click
```

### Example 4: Mixed Desktop and Web
```bash
# Open browser, navigate, interact
guicli hotkey --keys "cmd+space"
guicli type --text "Chrome"
guicli hotkey --keys "enter"
guicli wait --seconds 3
guicli web --url https://example.com --click "text=Sign In"
```

## Getting Help

```bash
# General help
guicli --help

# Command-specific help
guicli click --help
guicli web --help
guicli run --help
```

## See Also

- [README.md](README.md) - Installation and quick start
- [SCRIPTING.md](SCRIPTING.md) - Script format documentation
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Common issues and solutions
