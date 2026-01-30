"""
CLI entry point for guicli.

Provides command-line interface for human-like UI automation
on desktop and web platforms.
"""

import sys
from typing import Optional
import click

from guicli.config import Config, ConfigManager
from guicli.logger import Logger
from guicli.orchestrator import Orchestrator
from guicli.models.actions import (
    DesktopClickAction,
    DesktopMoveAction,
    DesktopTypeAction,
    DesktopHotkeyAction,
    DesktopFindClickAction,
    WebNavigateAction,
    WebClickAction,
    WebTypeAction,
    WaitAction,
    ScreenshotAction,
)
from guicli.script_parser import ScriptParser
from guicli.exceptions import GuiCLIError
from guicli.utils.shutdown import setup_signal_handlers, register_orchestrator, unregister_orchestrator


# Global flags that apply to all commands
GLOBAL_OPTIONS = [
    click.option('--speed', type=float, default=None, help='Mouse movement speed (0.1-10.0, default: 1.0)'),
    click.option('--jitter', type=int, default=None, help='Click jitter in pixels (default: 2)'),
    click.option('--delay-min', type=float, default=None, help='Minimum typing delay in seconds (default: 0.05)'),
    click.option('--delay-max', type=float, default=None, help='Maximum typing delay in seconds (default: 0.2)'),
    click.option('--timeout', type=int, default=None, help='Operation timeout in seconds (default: 10)'),
    click.option('--retries', type=int, default=None, help='Number of retries for operations (default: 3)'),
    click.option('--log', type=click.Path(), default=None, help='Path to log file (JSONL format)'),
    click.option('--no-log-text', is_flag=True, default=False, help='Redact sensitive text from logs'),
    click.option('--dry-run', is_flag=True, default=False, help='Preview actions without executing'),
    click.option('--highlight', is_flag=True, default=False, help='Highlight click locations (dry-run only)'),
]


def add_global_options(func):
    """Decorator to add global options to a command."""
    for option in reversed(GLOBAL_OPTIONS):
        func = option(func)
    return func


def create_config_from_cli(
    speed: Optional[float],
    jitter: Optional[int],
    delay_min: Optional[float],
    delay_max: Optional[float],
    timeout: Optional[int],
    retries: Optional[int],
    no_log_text: bool,
    dry_run: bool,
    highlight: bool,
) -> Config:
    """
    Create Config object from CLI arguments.
    
    Loads config file and merges with CLI arguments.
    CLI arguments take precedence over config file.
    """
    # Load config from file (or defaults if file doesn't exist)
    try:
        config = ConfigManager.load_config()
    except Exception as e:
        click.echo(f"Warning: Failed to load config file: {e}", err=True)
        config = Config()
    
    # Merge with CLI arguments
    cli_args = {
        'speed': speed,
        'jitter': jitter,
        'delay_min': delay_min,
        'delay_max': delay_max,
        'timeout': timeout,
        'retries': retries,
        'log_text': not no_log_text,
        'dry_run': dry_run,
        'highlight': highlight,
    }
    
    config = ConfigManager.merge_with_cli_args(config, cli_args)
    return config


def create_orchestrator(config: Config, log_path: Optional[str]) -> Orchestrator:
    """Create Orchestrator with logger configured and register for shutdown."""
    logger = Logger(
        console=True,
        file_path=log_path,
        log_text=config.log_text,
        screenshot_on_error=config.screenshot_on_error
    )
    orchestrator = Orchestrator(config=config, logger=logger)
    
    # Register orchestrator for graceful shutdown
    register_orchestrator(orchestrator)
    
    return orchestrator


@click.group()
@click.version_option(version='0.1.0', prog_name='guicli')
def cli():
    """
    guicli - CLI tool for human-like UI automation.
    
    Automate desktop and web interactions with natural human-like behavior
    including mouse movement easing, click jitter, and typing delays.
    
    Examples:
    
      # Click at coordinates
      guicli click --x 500 --y 400
      
      # Type text with humanization
      guicli type --text "Hello World" --delay-min 0.08 --delay-max 0.15
      
      # Find and click template
      guicli find --template button.png --threshold 0.85
      
      # Web automation
      guicli web --url https://example.com --click "text=Login"
      
      # Run script
      guicli run --script automation.yaml --log output.jsonl
    """
    pass


@cli.command(name='click')
@click.option('--x', type=int, required=True, help='X coordinate')
@click.option('--y', type=int, required=True, help='Y coordinate')
@click.option('--button', type=click.Choice(['left', 'right', 'middle']), default='left', help='Mouse button (default: left)')
@click.option('--clicks', type=int, default=1, help='Number of clicks (default: 1)')
@add_global_options
def click_cmd(x, y, button, clicks, speed, jitter, delay_min, delay_max, timeout, retries, log, no_log_text, dry_run, highlight):
    """
    Click at specified coordinates.
    
    Examples:
    
      # Left click at (500, 400)
      guicli click --x 500 --y 400
      
      # Right click with custom jitter
      guicli click --x 300 --y 200 --button right --jitter 5
      
      # Double click
      guicli click --x 100 --y 100 --clicks 2
    """
    config = create_config_from_cli(speed, jitter, delay_min, delay_max, timeout, retries, no_log_text, dry_run, highlight)
    
    if dry_run:
        click.echo(f"[DRY RUN] Would click at ({x}, {y}) with button={button}, clicks={clicks}, jitter={config.jitter}")
        return 0
    
    action = DesktopClickAction(x=x, y=y, button=button, clicks=clicks, jitter=config.jitter)
    
    try:
        with create_orchestrator(config, log) as orchestrator:
            result = orchestrator.execute_action(action)
            if result.success:
                click.echo(f"Clicked at ({x}, {y})")
                return 0
            else:
                click.echo(f"Error: {result.error}", err=True)
                return 1
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        return 1


@cli.command()
@click.option('--x', type=int, required=True, help='X coordinate')
@click.option('--y', type=int, required=True, help='Y coordinate')
@add_global_options
def move(x, y, speed, jitter, delay_min, delay_max, timeout, retries, log, no_log_text, dry_run, highlight):
    """
    Move mouse to specified coordinates.
    
    Examples:
    
      # Move to (800, 600)
      guicli move --x 800 --y 600
      
      # Move with custom speed
      guicli move --x 400 --y 300 --speed 2.0
    """
    config = create_config_from_cli(speed, jitter, delay_min, delay_max, timeout, retries, no_log_text, dry_run, highlight)
    
    if dry_run:
        click.echo(f"[DRY RUN] Would move to ({x}, {y}) with speed={config.speed}, jitter={config.jitter}")
        return 0
    
    action = DesktopMoveAction(x=x, y=y, speed=config.speed, jitter=config.jitter)
    
    try:
        with create_orchestrator(config, log) as orchestrator:
            result = orchestrator.execute_action(action)
            if result.success:
                click.echo(f"Moved to ({x}, {y})")
                return 0
            else:
                click.echo(f"Error: {result.error}", err=True)
                return 1
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        return 1


@cli.command(name='type')
@click.option('--text', type=str, required=True, help='Text to type')
@add_global_options
def type_cmd(text, speed, jitter, delay_min, delay_max, timeout, retries, log, no_log_text, dry_run, highlight):
    """
    Type text with human-like delays.
    
    Examples:
    
      # Type text with default delays
      guicli type --text "Hello World"
      
      # Type with custom delays
      guicli type --text "username@example.com" --delay-min 0.08 --delay-max 0.15
    """
    config = create_config_from_cli(speed, jitter, delay_min, delay_max, timeout, retries, no_log_text, dry_run, highlight)
    
    if dry_run:
        click.echo(f"[DRY RUN] Would type: '{text}' with delay_min={config.delay_min}, delay_max={config.delay_max}")
        return 0
    
    action = DesktopTypeAction(text=text, delay_min=config.delay_min, delay_max=config.delay_max)
    
    try:
        with create_orchestrator(config, log) as orchestrator:
            result = orchestrator.execute_action(action)
            if result.success:
                click.echo(f"Typed text (length: {len(text)})")
                return 0
            else:
                click.echo(f"Error: {result.error}", err=True)
                return 1
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        return 1


@cli.command()
@click.option('--keys', type=str, required=True, help='Key combination (e.g., "ctrl+c" or "alt+tab")')
@add_global_options
def hotkey(keys, speed, jitter, delay_min, delay_max, timeout, retries, log, no_log_text, dry_run, highlight):
    """
    Execute hotkey combination.
    
    Examples:
    
      # Copy (Ctrl+C)
      guicli hotkey --keys "ctrl+c"
      
      # Switch window (Alt+Tab)
      guicli hotkey --keys "alt+tab"
      
      # Save (Ctrl+S)
      guicli hotkey --keys "ctrl+s"
    """
    config = create_config_from_cli(speed, jitter, delay_min, delay_max, timeout, retries, no_log_text, dry_run, highlight)
    
    # Parse keys string into list
    keys_list = [k.strip() for k in keys.split('+')]
    
    if dry_run:
        click.echo(f"[DRY RUN] Would press hotkey: {'+'.join(keys_list)}")
        return 0
    
    action = DesktopHotkeyAction(keys=keys_list)
    
    try:
        with create_orchestrator(config, log) as orchestrator:
            result = orchestrator.execute_action(action)
            if result.success:
                click.echo(f"Pressed hotkey: {'+'.join(keys_list)}")
                return 0
            else:
                click.echo(f"Error: {result.error}", err=True)
                return 1
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        return 1


@cli.command()
@click.option('--seconds', type=str, required=True, help='Seconds to wait (e.g., "2" or "1-3" for random)')
@add_global_options
def wait(seconds, speed, jitter, delay_min, delay_max, timeout, retries, log, no_log_text, dry_run, highlight):
    """
    Wait for specified duration.
    
    Examples:
    
      # Wait 2 seconds
      guicli wait --seconds 2
      
      # Wait random 1-3 seconds
      guicli wait --seconds "1-3"
    """
    config = create_config_from_cli(speed, jitter, delay_min, delay_max, timeout, retries, no_log_text, dry_run, highlight)
    
    # Parse seconds (single value or range)
    if '-' in seconds:
        parts = seconds.split('-')
        wait_value = (float(parts[0]), float(parts[1]))
        display = f"{parts[0]}-{parts[1]} seconds"
    else:
        wait_value = float(seconds)
        display = f"{seconds} seconds"
    
    if dry_run:
        click.echo(f"[DRY RUN] Would wait: {display}")
        return 0
    
    action = WaitAction(seconds=wait_value)
    
    try:
        with create_orchestrator(config, log) as orchestrator:
            result = orchestrator.execute_action(action)
            if result.success:
                actual = result.metadata.get('actual_wait_seconds', wait_value)
                click.echo(f"Waited {actual:.2f} seconds")
                return 0
            else:
                click.echo(f"Error: {result.error}", err=True)
                return 1
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        return 1


@cli.command()
@click.option('--output', type=click.Path(), required=True, help='Output file path')
@add_global_options
def screenshot(output, speed, jitter, delay_min, delay_max, timeout, retries, log, no_log_text, dry_run, highlight):
    """
    Capture screenshot.
    
    Examples:
    
      # Capture desktop screenshot
      guicli screenshot --output screen.png
      
      # Capture with logging
      guicli screenshot --output capture.png --log actions.jsonl
    """
    config = create_config_from_cli(speed, jitter, delay_min, delay_max, timeout, retries, no_log_text, dry_run, highlight)
    
    if dry_run:
        click.echo(f"[DRY RUN] Would capture screenshot to: {output}")
        return 0
    
    action = ScreenshotAction(output=output, full_page=False)
    
    try:
        with create_orchestrator(config, log) as orchestrator:
            result = orchestrator.execute_action(action)
            if result.success:
                click.echo(f"Screenshot saved to: {output}")
                return 0
            else:
                click.echo(f"Error: {result.error}", err=True)
                return 1
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        return 1


@cli.command()
@click.option('--template', type=click.Path(exists=True), required=True, help='Path to template image')
@click.option('--threshold', type=float, default=0.8, help='Match threshold (0.0-1.0, default: 0.8)')
@add_global_options
def find(template, threshold, speed, jitter, delay_min, delay_max, timeout, retries, log, no_log_text, dry_run, highlight):
    """
    Find and click template image on screen.
    
    Examples:
    
      # Find and click button
      guicli find --template button.png
      
      # Find with custom threshold and retries
      guicli find --template icon.png --threshold 0.85 --retries 5
    """
    config = create_config_from_cli(speed, jitter, delay_min, delay_max, timeout, retries, no_log_text, dry_run, highlight)
    
    if dry_run:
        click.echo(f"[DRY RUN] Would find and click template: {template} (threshold={threshold}, retries={config.retries})")
        return 0
    
    action = DesktopFindClickAction(
        template=template,
        threshold=threshold,
        retries=config.retries,
        timeout=config.timeout,
        jitter=config.jitter
    )
    
    try:
        with create_orchestrator(config, log) as orchestrator:
            result = orchestrator.execute_action(action)
            if result.success:
                if hasattr(result, 'position') and result.position:
                    x, y = result.position
                    click.echo(f"Found and clicked template at ({x}, {y})")
                else:
                    click.echo("Found and clicked template")
                return 0
            else:
                click.echo(f"Error: {result.error}", err=True)
                return 1
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        return 1


@cli.command()
@click.option('--url', type=str, required=True, help='URL to navigate to')
@click.option('--click', 'click_selector', type=str, default=None, help='Selector to click after navigation')
@click.option('--type', 'type_spec', type=str, default=None, help='Type text: "selector:text"')
@click.option('--browser', type=click.Choice(['chromium', 'firefox', 'webkit', 'chrome', 'edge']), default=None, help='Browser to use (default: chromium)')
@add_global_options
def web(url, click_selector, type_spec, browser, speed, jitter, delay_min, delay_max, timeout, retries, log, no_log_text, dry_run, highlight):
    """
    Web automation with Playwright.
    
    Examples:
    
      # Navigate to URL
      guicli web --url https://example.com
      
      # Navigate and click element
      guicli web --url https://example.com --click "text=Login"
      
      # Navigate and type text
      guicli web --url https://example.com --type "#username:myuser"
      
      # Use Firefox browser
      guicli web --url https://example.com --browser firefox
    """
    config = create_config_from_cli(speed, jitter, delay_min, delay_max, timeout, retries, no_log_text, dry_run, highlight)
    
    # Override browser if specified
    if browser:
        config.browser = browser
    
    if dry_run:
        actions_desc = [f"Navigate to {url}"]
        if click_selector:
            actions_desc.append(f"Click: {click_selector}")
        if type_spec:
            actions_desc.append(f"Type: {type_spec}")
        click.echo(f"[DRY RUN] Would execute web actions:\n  " + "\n  ".join(actions_desc))
        return 0
    
    try:
        with create_orchestrator(config, log) as orchestrator:
            # Navigate
            nav_action = WebNavigateAction(url=url, timeout=config.timeout)
            result = orchestrator.execute_action(nav_action)
            if not result.success:
                click.echo(f"Error navigating: {result.error}", err=True)
                return 1
            click.echo(f"Navigated to: {url}")
            
            # Click if specified
            if click_selector:
                click_action = WebClickAction(selector=click_selector, timeout=config.timeout)
                result = orchestrator.execute_action(click_action)
                if not result.success:
                    click.echo(f"Error clicking: {result.error}", err=True)
                    return 1
                click.echo(f"Clicked: {click_selector}")
            
            # Type if specified
            if type_spec:
                # Parse "selector:text" format
                if ':' not in type_spec:
                    click.echo("Error: --type must be in format 'selector:text'", err=True)
                    return 1
                selector, text = type_spec.split(':', 1)
                type_action = WebTypeAction(selector=selector, text=text, delay=config.delay_min)
                result = orchestrator.execute_action(type_action)
                if not result.success:
                    click.echo(f"Error typing: {result.error}", err=True)
                    return 1
                click.echo(f"Typed into: {selector}")
            
            return 0
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        return 1


@cli.command()
@click.option('--script', type=click.Path(exists=True), required=True, help='Path to script file (YAML or JSON)')
@add_global_options
def run(script, speed, jitter, delay_min, delay_max, timeout, retries, log, no_log_text, dry_run, highlight):
    """
    Execute automation script.
    
    Scripts can be in YAML or JSON format and contain a sequence of actions.
    
    Examples:
    
      # Run YAML script
      guicli run --script automation.yaml
      
      # Run with logging
      guicli run --script workflow.yaml --log execution.jsonl
      
      # Dry run to preview
      guicli run --script test.yaml --dry-run
    """
    config = create_config_from_cli(speed, jitter, delay_min, delay_max, timeout, retries, no_log_text, dry_run, highlight)
    
    try:
        # Parse script
        parser = ScriptParser()
        parsed_script = parser.parse(script)
        
        click.echo(f"Loaded script: {script}")
        click.echo(f"Version: {parsed_script.version}")
        click.echo(f"Steps: {len(parsed_script.steps)}")
        
        if dry_run:
            click.echo("\n[DRY RUN] Script steps:")
            
            # Create orchestrator for validation and estimation
            with create_orchestrator(config, log) as orchestrator:
                # Validate and display each step
                for i, step in enumerate(parsed_script.steps, 1):
                    click.echo(f"\n  Step {i}: {step.type}")
                    for key, value in step.params.items():
                        # Redact text if no_log_text is enabled
                        if key == "text" and not config.log_text:
                            value = "***"
                        click.echo(f"    {key}: {value}")
                
                # Estimate and display total duration
                estimated_duration = orchestrator.estimate_script_duration(parsed_script)
                click.echo(f"\nEstimated duration: ~{estimated_duration:.1f} seconds")
            
            return 0
        
        # Execute script
        with create_orchestrator(config, log) as orchestrator:
            click.echo("\nExecuting script...")
            results = orchestrator.execute_script(parsed_script)
            
            # Report results
            successful = sum(1 for r in results if r.success)
            failed = len(results) - successful
            
            click.echo(f"\nExecution complete:")
            click.echo(f"  Successful: {successful}/{len(parsed_script.steps)}")
            if failed > 0:
                click.echo(f"  Failed: {failed}")
                return 1
            
            return 0
    
    except GuiCLIError as e:
        click.echo(f"Error: {e}", err=True)
        return 1
    except Exception as e:
        click.echo(f"Unexpected error: {e}", err=True)
        return 1


def main():
    """Main entry point for guicli CLI."""
    # Setup signal handlers for graceful shutdown
    setup_signal_handlers()
    
    try:
        sys.exit(cli())
    except KeyboardInterrupt:
        click.echo("\nInterrupted by user", err=True)
        sys.exit(130)
    except Exception as e:
        click.echo(f"Fatal error: {e}", err=True)
        sys.exit(1)
    finally:
        # Unregister orchestrator on exit
        unregister_orchestrator()


if __name__ == "__main__":
    main()
