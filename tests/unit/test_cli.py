"""Unit tests for CLI interface."""

import pytest
from click.testing import CliRunner

from guicli.cli import cli


class TestCLI:
    """Test CLI commands and options."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.runner = CliRunner()
    
    def test_cli_help(self):
        """Test main CLI help command."""
        result = self.runner.invoke(cli, ['--help'])
        assert result.exit_code == 0
        assert 'guicli - CLI tool for human-like UI automation' in result.output
        assert 'Commands:' in result.output
    
    def test_cli_version(self):
        """Test CLI version command."""
        result = self.runner.invoke(cli, ['--version'])
        assert result.exit_code == 0
        assert '0.1.0' in result.output
    
    def test_click_help(self):
        """Test click command help."""
        result = self.runner.invoke(cli, ['click', '--help'])
        assert result.exit_code == 0
        assert 'Click at specified coordinates' in result.output
        assert '--x' in result.output
        assert '--y' in result.output
    
    def test_click_dry_run(self):
        """Test click command in dry-run mode."""
        result = self.runner.invoke(cli, ['click', '--x', '100', '--y', '200', '--dry-run'])
        assert result.exit_code == 0
        assert '[DRY RUN]' in result.output
        assert '(100, 200)' in result.output
    
    def test_move_help(self):
        """Test move command help."""
        result = self.runner.invoke(cli, ['move', '--help'])
        assert result.exit_code == 0
        assert 'Move mouse to specified coordinates' in result.output
    
    def test_move_dry_run(self):
        """Test move command in dry-run mode."""
        result = self.runner.invoke(cli, ['move', '--x', '500', '--y', '300', '--dry-run'])
        assert result.exit_code == 0
        assert '[DRY RUN]' in result.output
        assert '(500, 300)' in result.output
    
    def test_type_help(self):
        """Test type command help."""
        result = self.runner.invoke(cli, ['type', '--help'])
        assert result.exit_code == 0
        assert 'Type text with human-like delays' in result.output
    
    def test_type_dry_run(self):
        """Test type command in dry-run mode."""
        result = self.runner.invoke(cli, ['type', '--text', 'Hello World', '--dry-run'])
        assert result.exit_code == 0
        assert '[DRY RUN]' in result.output
        assert 'Hello World' in result.output
    
    def test_hotkey_help(self):
        """Test hotkey command help."""
        result = self.runner.invoke(cli, ['hotkey', '--help'])
        assert result.exit_code == 0
        assert 'Execute hotkey combination' in result.output
    
    def test_hotkey_dry_run(self):
        """Test hotkey command in dry-run mode."""
        result = self.runner.invoke(cli, ['hotkey', '--keys', 'ctrl+c', '--dry-run'])
        assert result.exit_code == 0
        assert '[DRY RUN]' in result.output
        assert 'ctrl+c' in result.output
    
    def test_wait_help(self):
        """Test wait command help."""
        result = self.runner.invoke(cli, ['wait', '--help'])
        assert result.exit_code == 0
        assert 'Wait for specified duration' in result.output
    
    def test_wait_dry_run(self):
        """Test wait command in dry-run mode."""
        result = self.runner.invoke(cli, ['wait', '--seconds', '2', '--dry-run'])
        assert result.exit_code == 0
        assert '[DRY RUN]' in result.output
        assert '2 seconds' in result.output
    
    def test_wait_range_dry_run(self):
        """Test wait command with range in dry-run mode."""
        result = self.runner.invoke(cli, ['wait', '--seconds', '1-3', '--dry-run'])
        assert result.exit_code == 0
        assert '[DRY RUN]' in result.output
        assert '1-3 seconds' in result.output
    
    def test_screenshot_help(self):
        """Test screenshot command help."""
        result = self.runner.invoke(cli, ['screenshot', '--help'])
        assert result.exit_code == 0
        assert 'Capture screenshot' in result.output
    
    def test_screenshot_dry_run(self):
        """Test screenshot command in dry-run mode."""
        result = self.runner.invoke(cli, ['screenshot', '--output', 'test.png', '--dry-run'])
        assert result.exit_code == 0
        assert '[DRY RUN]' in result.output
        assert 'test.png' in result.output
    
    def test_find_help(self):
        """Test find command help."""
        result = self.runner.invoke(cli, ['find', '--help'])
        assert result.exit_code == 0
        assert 'Find and click template image' in result.output
    
    def test_web_help(self):
        """Test web command help."""
        result = self.runner.invoke(cli, ['web', '--help'])
        assert result.exit_code == 0
        assert 'Web automation with Playwright' in result.output
    
    def test_web_dry_run(self):
        """Test web command in dry-run mode."""
        result = self.runner.invoke(cli, ['web', '--url', 'https://example.com', '--dry-run'])
        assert result.exit_code == 0
        assert '[DRY RUN]' in result.output
        assert 'https://example.com' in result.output
    
    def test_run_help(self):
        """Test run command help."""
        result = self.runner.invoke(cli, ['run', '--help'])
        assert result.exit_code == 0
        assert 'Execute automation script' in result.output
    
    def test_run_dry_run(self):
        """Test run command with example script in dry-run mode."""
        result = self.runner.invoke(cli, [
            'run',
            '--script', 'tests/fixtures/scripts/example_script.yaml',
            '--dry-run'
        ])
        assert result.exit_code == 0
        assert '[DRY RUN]' in result.output
        assert 'Script steps:' in result.output
    
    def test_global_flags(self):
        """Test global flags are accepted."""
        result = self.runner.invoke(cli, [
            'click',
            '--x', '100',
            '--y', '200',
            '--speed', '2.0',
            '--jitter', '5',
            '--delay-min', '0.1',
            '--delay-max', '0.3',
            '--timeout', '20',
            '--retries', '5',
            '--dry-run'
        ])
        assert result.exit_code == 0
        assert '[DRY RUN]' in result.output
    
    def test_click_missing_required_args(self):
        """Test click command fails without required arguments."""
        result = self.runner.invoke(cli, ['click'])
        assert result.exit_code != 0
        assert 'Missing option' in result.output or 'required' in result.output.lower()
    
    def test_type_missing_text(self):
        """Test type command fails without text."""
        result = self.runner.invoke(cli, ['type'])
        assert result.exit_code != 0
        assert 'Missing option' in result.output or 'required' in result.output.lower()
    
    def test_web_missing_url(self):
        """Test web command fails without URL."""
        result = self.runner.invoke(cli, ['web'])
        assert result.exit_code != 0
        assert 'Missing option' in result.output or 'required' in result.output.lower()
