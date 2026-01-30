# guicli Scripting Guide

Learn how to write automation scripts in YAML or JSON format for guicli.

## Table of Contents

- [Script Format](#script-format)
- [Script Structure](#script-structure)
- [Step Types](#step-types)
- [Configuration](#configuration)
- [Advanced Features](#advanced-features)
- [Examples](#examples)
- [Best Practices](#best-practices)

## Script Format

guicli supports two script formats:

- **YAML** (recommended) - More readable, supports comments
- **JSON** - Stricter syntax, better for programmatic generation

The format is auto-detected based on file extension (`.yaml`, `.yml`, or `.json`).

## Script Structure

### Basic Structure

```yaml
version: "1.0"

config:
  # Global configuration (optional)
  jitter: 3
  speed: 1.0
  timeout: 10

steps:
  # List of actions to perform
  - type: desktop.click
    x: 500
    y: 400
  
  - type: wait
    seconds: 2
  
  - type: desktop.type
    text: "Hello World"
```

### Required Fields

- `version`: Script format version (currently "1.0")
- `steps`: Array of action steps

### Optional Fields

- `config`: Global configuration overrides
- `metadata`: Custom metadata (name, description, author, etc.)

## Step Types

### Desktop Steps

#### desktop.click

Click the mouse at specific coordinates.

```yaml
- type: desktop.click
  x: 500
  y: 400
  button: left        # Optional: left, right, middle (default: left)
  clicks: 1           # Optional: 1, 2, 3 (default: 1)
  jitter: 2           # Optional: override global jitter
```

#### desktop.move

Move the mouse cursor.

```yaml
- type: desktop.move
  x: 800
  y: 600
  speed: 1.0          # Optional: override global speed
  jitter: 2           # Optional: final position jitter
```

#### desktop.type

Type text at current cursor position.

```yaml
- type: desktop.type
  text: "Hello World"
  delay_min: 0.05     # Optional: minimum keystroke delay
  delay_max: 0.2      # Optional: maximum keystroke delay
```

#### desktop.hotkey

Press keyboard shortcut.

```yaml
- type: desktop.hotkey
  keys: ["ctrl", "c"]  # Array of keys to press together
```

Common hotkeys:
```yaml
# Copy
- type: desktop.hotkey
  keys: ["ctrl", "c"]

# Paste
- type: desktop.hotkey
  keys: ["ctrl", "v"]

# Save
- type: desktop.hotkey
  keys: ["ctrl", "shift", "s"]

# macOS Command+Q
- type: desktop.hotkey
  keys: ["cmd", "q"]
```

#### desktop.find_click

Find UI element using template image and click it.

```yaml
- type: desktop.find_click
  template: "buttons/ok.png"
  threshold: 0.8      # Optional: match confidence (0.0-1.0)
  retries: 3          # Optional: number of retry attempts
  timeout: 10         # Optional: timeout in seconds
  jitter: 2           # Optional: click jitter
  region: [0, 0, 800, 600]  # Optional: search region [x, y, w, h]
```

#### desktop.screenshot

Capture screenshot.

```yaml
- type: desktop.screenshot
  output: "screenshot.png"
  region: [100, 100, 800, 600]  # Optional: capture region [x, y, w, h]
```

### Web Steps

#### web.navigate

Navigate to URL.

```yaml
- type: web.navigate
  url: "https://example.com"
  timeout: 30         # Optional: navigation timeout
```

#### web.click

Click web element.

```yaml
- type: web.click
  selector: "text=Login"
  timeout: 10         # Optional: element timeout
```

Selector examples:
```yaml
# CSS selector
- type: web.click
  selector: "#login-button"

# XPath
- type: web.click
  selector: "//button[@id='login']"

# Text content
- type: web.click
  selector: "text=Sign In"

# Data attribute
- type: web.click
  selector: "data-testid=submit-btn"
```

#### web.type

Type text into web element.

```yaml
- type: web.type
  selector: "#username"
  text: "myuser"
  delay: 0.1          # Optional: delay between keystrokes
```

#### web.select

Select option in dropdown.

```yaml
- type: web.select
  selector: "#country"
  value: "USA"
```

#### web.screenshot

Capture web page screenshot.

```yaml
- type: web.screenshot
  output: "page.png"
  full_page: true     # Optional: capture full page (default: false)
```

### Utility Steps

#### wait

Pause execution.

```yaml
# Fixed duration
- type: wait
  seconds: 2

# Random duration (between 1 and 3 seconds)
- type: wait
  seconds: "1-3"
```

## Configuration

### Global Configuration

Set default values for all steps in the `config` section:

```yaml
config:
  # Humanization
  jitter: 3           # Click jitter in pixels
  speed: 1.0          # Mouse movement speed multiplier
  delay_min: 0.05     # Minimum typing delay
  delay_max: 0.2      # Maximum typing delay
  
  # Timeouts and retries
  timeout: 10         # Default timeout in seconds
  retries: 3          # Number of retry attempts
  retry_delay: 0.5    # Delay between retries
  
  # Web browser
  browser: chromium   # Browser: chromium, firefox, webkit
  headless: false     # Run browser in headless mode
  
  # Logging
  log_text: true      # Log text content
  screenshot_on_error: true  # Capture screenshot on errors
```

### Step-Level Configuration

Override global config for specific steps:

```yaml
config:
  jitter: 2
  speed: 1.0

steps:
  # Use global config
  - type: desktop.click
    x: 500
    y: 400
  
  # Override jitter for this step
  - type: desktop.click
    x: 600
    y: 500
    jitter: 5
  
  # Override speed for this step
  - type: desktop.move
    x: 800
    y: 600
    speed: 0.5
```

### Humanization Settings

Control how "human-like" the automation appears:

```yaml
# Fast and robotic
config:
  jitter: 0
  speed: 3.0
  delay_min: 0.01
  delay_max: 0.03

# Slow and careful
config:
  jitter: 5
  speed: 0.5
  delay_min: 0.1
  delay_max: 0.3

# Balanced (default)
config:
  jitter: 2
  speed: 1.0
  delay_min: 0.05
  delay_max: 0.2
```

## Advanced Features

### Comments

YAML supports comments (JSON does not):

```yaml
steps:
  # Open application
  - type: desktop.hotkey
    keys: ["cmd", "space"]
  
  - type: wait
    seconds: 1
  
  # Type application name
  - type: desktop.type
    text: "Calculator"
```

### Metadata

Add custom metadata to scripts:

```yaml
version: "1.0"

metadata:
  name: "Login Workflow"
  description: "Automated login process"
  author: "Your Name"
  created: "2024-01-15"
  tags: ["login", "authentication"]

steps:
  # ... steps here
```

### Environment Variables

Reference environment variables in scripts (requires preprocessing):

```yaml
steps:
  - type: web.type
    selector: "#username"
    text: "${USERNAME}"  # Will be replaced with env var
  
  - type: web.type
    selector: "#password"
    text: "${PASSWORD}"
```

### Conditional Execution

Use multiple scripts with conditional logic:

```yaml
# main.yaml
steps:
  - type: desktop.find_click
    template: "buttons/login.png"
    on_success: "login_flow.yaml"
    on_failure: "error_handler.yaml"
```

(Note: This feature may require custom implementation)

## Examples

### Example 1: Simple Desktop Workflow

```yaml
version: "1.0"

metadata:
  name: "Open Calculator"
  description: "Opens calculator and performs calculation"

config:
  jitter: 3
  speed: 1.0

steps:
  # Open Spotlight (macOS) or Start Menu (Windows)
  - type: desktop.hotkey
    keys: ["cmd", "space"]
  
  - type: wait
    seconds: 1
  
  # Type application name
  - type: desktop.type
    text: "Calculator"
  
  # Press Enter
  - type: desktop.hotkey
    keys: ["enter"]
  
  # Wait for app to open
  - type: wait
    seconds: 2
  
  # Click buttons
  - type: desktop.click
    x: 500
    y: 400
  
  - type: desktop.click
    x: 550
    y: 400
```

### Example 2: Web Form Automation

```yaml
version: "1.0"

metadata:
  name: "Login Form"
  description: "Automated login to example.com"

config:
  browser: chromium
  headless: false
  timeout: 15

steps:
  # Navigate to login page
  - type: web.navigate
    url: "https://example.com/login"
  
  # Wait for page to load
  - type: wait
    seconds: 2
  
  # Fill username
  - type: web.type
    selector: "#username"
    text: "myuser"
  
  # Fill password
  - type: web.type
    selector: "#password"
    text: "mypassword"
  
  # Select country
  - type: web.select
    selector: "#country"
    value: "USA"
  
  # Click login button
  - type: web.click
    selector: "button[type=submit]"
  
  # Wait for redirect
  - type: wait
    seconds: 3
  
  # Take screenshot of logged-in page
  - type: web.screenshot
    output: "logged_in.png"
    full_page: true
```

### Example 3: Template-Based Automation

```yaml
version: "1.0"

metadata:
  name: "UI Navigation"
  description: "Navigate UI using template matching"

config:
  jitter: 3
  retries: 5
  timeout: 15

steps:
  # Find and click Start button
  - type: desktop.find_click
    template: "templates/start_button.png"
    threshold: 0.85
  
  - type: wait
    seconds: "2-3"
  
  # Find and click Next button
  - type: desktop.find_click
    template: "templates/next_button.png"
    threshold: 0.85
  
  - type: wait
    seconds: "2-3"
  
  # Find and click Finish button
  - type: desktop.find_click
    template: "templates/finish_button.png"
    threshold: 0.85
  
  # Take screenshot of result
  - type: desktop.screenshot
    output: "result.png"
```

### Example 4: Mixed Desktop and Web

```yaml
version: "1.0"

metadata:
  name: "Mixed Workflow"
  description: "Combines desktop and web automation"

config:
  jitter: 2
  speed: 1.0
  browser: chromium

steps:
  # Desktop: Open browser
  - type: desktop.hotkey
    keys: ["cmd", "space"]
  
  - type: wait
    seconds: 1
  
  - type: desktop.type
    text: "Chrome"
  
  - type: desktop.hotkey
    keys: ["enter"]
  
  - type: wait
    seconds: 3
  
  # Web: Navigate and interact
  - type: web.navigate
    url: "https://example.com"
  
  - type: web.click
    selector: "text=Sign In"
  
  - type: wait
    seconds: 2
  
  # Desktop: Take screenshot
  - type: desktop.screenshot
    output: "browser_state.png"
```

### Example 5: Data Entry Workflow

```yaml
version: "1.0"

metadata:
  name: "Data Entry"
  description: "Fill form with multiple fields"

config:
  delay_min: 0.08
  delay_max: 0.15
  jitter: 3

steps:
  # Click first field
  - type: desktop.click
    x: 500
    y: 300
  
  # Enter first name
  - type: desktop.type
    text: "John"
  
  # Tab to next field
  - type: desktop.hotkey
    keys: ["tab"]
  
  # Enter last name
  - type: desktop.type
    text: "Doe"
  
  # Tab to next field
  - type: desktop.hotkey
    keys: ["tab"]
  
  # Enter email
  - type: desktop.type
    text: "john.doe@example.com"
  
  # Tab to next field
  - type: desktop.hotkey
    keys: ["tab"]
  
  # Enter phone
  - type: desktop.type
    text: "555-1234"
  
  # Submit form
  - type: desktop.hotkey
    keys: ["enter"]
```

## Best Practices

### 1. Use Descriptive Metadata

```yaml
metadata:
  name: "Clear, descriptive name"
  description: "What this script does and when to use it"
  author: "Your Name"
  version: "1.0"
```

### 2. Add Comments

```yaml
steps:
  # Step 1: Open application
  - type: desktop.hotkey
    keys: ["cmd", "space"]
  
  # Step 2: Wait for Spotlight to appear
  - type: wait
    seconds: 1
```

### 3. Use Appropriate Waits

```yaml
# Wait for UI to update
- type: desktop.click
  x: 500
  y: 400

- type: wait
  seconds: 2  # Give UI time to respond

- type: desktop.type
  text: "Hello"
```

### 4. Handle Errors Gracefully

```yaml
# Use higher retries for unreliable elements
- type: desktop.find_click
  template: "button.png"
  retries: 5
  timeout: 15
```

### 5. Use Templates for Dynamic UIs

Prefer template matching over fixed coordinates when UI elements move:

```yaml
# Good: Works even if button moves
- type: desktop.find_click
  template: "ok_button.png"

# Bad: Breaks if window is resized
- type: desktop.click
  x: 500
  y: 400
```

### 6. Organize Templates

```
project/
├── script.yaml
└── templates/
    ├── buttons/
    │   ├── ok.png
    │   ├── cancel.png
    │   └── submit.png
    └── icons/
        ├── settings.png
        └── help.png
```

### 7. Test with Dry-Run

```bash
# Always test before running
guicli run --script workflow.yaml --dry-run

# Then run for real
guicli run --script workflow.yaml
```

### 8. Use Logging

```bash
# Log execution for debugging
guicli run --script workflow.yaml --log execution.jsonl
```

### 9. Secure Sensitive Data

```yaml
# Don't hardcode passwords
- type: desktop.type
  text: "password123"  # BAD

# Use environment variables or prompt user
- type: desktop.type
  text: "${PASSWORD}"  # BETTER
```

### 10. Break Large Scripts

Instead of one huge script:
```
workflows/
├── 01_login.yaml
├── 02_navigate.yaml
├── 03_data_entry.yaml
└── 04_submit.yaml
```

Run sequentially:
```bash
guicli run --script workflows/01_login.yaml
guicli run --script workflows/02_navigate.yaml
guicli run --script workflows/03_data_entry.yaml
guicli run --script workflows/04_submit.yaml
```

## JSON Format

Same structure as YAML, but in JSON syntax:

```json
{
  "version": "1.0",
  "config": {
    "jitter": 3,
    "speed": 1.0,
    "timeout": 10
  },
  "steps": [
    {
      "type": "desktop.click",
      "x": 500,
      "y": 400,
      "button": "left"
    },
    {
      "type": "wait",
      "seconds": 2
    },
    {
      "type": "desktop.type",
      "text": "Hello World"
    }
  ]
}
```

## Validation

Scripts are validated before execution:

- Required fields must be present
- Field types must be correct
- Values must be in valid ranges
- Template files must exist
- Selectors must have valid syntax

Validation errors show:
- Line number (YAML only)
- Field name
- Error description
- Valid values/ranges

## See Also

- [README.md](README.md) - Installation and quick start
- [USAGE.md](USAGE.md) - Command reference
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Common issues
