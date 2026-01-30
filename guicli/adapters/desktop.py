"""
Desktop automation adapter using PyAutoGUI and pynput.
"""

from typing import Literal, Tuple, Optional
import time
import pyautogui
from pynput import keyboard

from guicli.exceptions import ValidationError, DesktopError, TemplateNotFoundError
from guicli.humanizer import Humanizer
from guicli.config import Config


class DesktopAdapter:
    """
    Adapter for desktop automation operations.
    
    Uses PyAutoGUI for mouse and keyboard operations, and pynput for
    cross-platform hotkey support. Integrates with Humanizer for natural
    human-like behavior.
    """
    
    def __init__(self, config: Optional[Config] = None, humanizer: Optional[Humanizer] = None):
        """
        Initialize the desktop adapter.
        
        Args:
            config: Configuration object. If None, uses default config.
            humanizer: Humanizer instance. If None, creates a new one.
        """
        # Disable PyAutoGUI's failsafe (we handle validation ourselves)
        pyautogui.FAILSAFE = False
        
        # Cache screen size for validation
        self._screen_width, self._screen_height = pyautogui.size()
        
        # Store config and humanizer
        self._config = config if config is not None else Config()
        self._humanizer = humanizer if humanizer is not None else Humanizer()
        
        # Lazy-load CV module to avoid circular imports
        self._cv_module = None
    
    def click(
        self,
        x: int,
        y: int,
        button: Literal["left", "right", "middle"] = "left",
        clicks: int = 1,
        jitter: Optional[int] = None
    ) -> None:
        """
        Click at the specified coordinates with humanization.
        
        Applies jitter to coordinates before clicking to simulate natural
        human behavior.
        
        Args:
            x: X coordinate (pixels from left edge).
            y: Y coordinate (pixels from top edge).
            button: Mouse button to click ("left", "right", or "middle").
            clicks: Number of clicks (1 for single, 2 for double, 3 for triple).
            jitter: Jitter amount in pixels. If None, uses config value.
        
        Raises:
            ValidationError: If coordinates are out of bounds or button type is invalid.
            DesktopError: If click operation fails.
        """
        # Validate coordinates
        self._validate_coordinates(x, y)
        
        # Validate button type
        valid_buttons = ["left", "right", "middle"]
        if button not in valid_buttons:
            raise ValidationError(
                f"Invalid button type '{button}'. Must be one of {valid_buttons}"
            )
        
        # Validate clicks
        if clicks < 1:
            raise ValidationError(f"clicks must be >= 1, got {clicks}")
        
        # Apply jitter to coordinates
        jitter_amount = jitter if jitter is not None else self._config.jitter
        humanized_x, humanized_y = self._humanizer.humanize_click(x, y, jitter_amount)
        
        # Validate humanized coordinates are still in bounds
        self._validate_coordinates(humanized_x, humanized_y)
        
        try:
            pyautogui.click(x=humanized_x, y=humanized_y, clicks=clicks, button=button)
        except Exception as e:
            raise DesktopError(f"Failed to click at ({x}, {y}): {e}")
    
    def move(
        self,
        x: int,
        y: int,
        duration: Optional[float] = None,
        speed: Optional[float] = None,
        jitter: Optional[int] = None
    ) -> None:
        """
        Move mouse cursor to the specified coordinates with humanization.
        
        Uses Bezier curve easing for natural movement instead of linear motion.
        
        Args:
            x: Target X coordinate.
            y: Target Y coordinate.
            duration: Time to take for the movement in seconds. If None, calculated from speed.
            speed: Speed multiplier (higher = faster). If None, uses config value.
            jitter: Jitter amount in pixels. If None, uses config value.
        
        Raises:
            ValidationError: If coordinates are out of bounds or duration is negative.
            DesktopError: If move operation fails.
        """
        # Validate coordinates
        self._validate_coordinates(x, y)
        
        # Get current position
        start_x, start_y = self.get_mouse_position()
        
        # Use config values if not provided
        speed_value = speed if speed is not None else self._config.speed
        jitter_amount = jitter if jitter is not None else self._config.jitter
        
        # Generate humanized path using Bezier curve
        path = self._humanizer.humanize_move(
            start=(start_x, start_y),
            end=(x, y),
            speed=speed_value,
            jitter=jitter_amount
        )
        
        # Calculate duration if not provided
        if duration is None:
            # Base duration on distance and speed
            distance = ((x - start_x) ** 2 + (y - start_y) ** 2) ** 0.5
            duration = max(0.1, distance / (500 * speed_value))  # 500 pixels per second at speed=1.0
        
        # Validate duration
        if duration < 0:
            raise ValidationError(f"duration must be >= 0, got {duration}")
        
        try:
            # Move along the path
            if len(path) > 1:
                # Calculate time per step
                time_per_step = duration / (len(path) - 1)
                
                for point_x, point_y in path:
                    # Validate each point is in bounds (skip if out of bounds)
                    try:
                        self._validate_coordinates(point_x, point_y)
                        pyautogui.moveTo(x=point_x, y=point_y, duration=0)
                        time.sleep(time_per_step)
                    except ValidationError:
                        # Skip points that are out of bounds
                        continue
            else:
                # Fallback to direct move if path is too short
                pyautogui.moveTo(x=x, y=y, duration=duration)
        except Exception as e:
            raise DesktopError(f"Failed to move to ({x}, {y}): {e}")
    
    def type_text(
        self,
        text: str,
        delay_min: Optional[float] = None,
        delay_max: Optional[float] = None
    ) -> None:
        """
        Type text at the current cursor position with humanization.
        
        Uses variable delays between keystrokes to simulate natural typing,
        with longer delays after punctuation and shorter delays for spaces.
        
        Args:
            text: Text to type.
            delay_min: Minimum delay between keystrokes. If None, uses config value.
            delay_max: Maximum delay between keystrokes. If None, uses config value.
        
        Raises:
            ValidationError: If text is empty or delays are invalid.
            DesktopError: If typing operation fails.
        """
        # Validate text
        if not text:
            raise ValidationError("text cannot be empty")
        
        # Use config values if not provided
        min_delay = delay_min if delay_min is not None else self._config.delay_min
        max_delay = delay_max if delay_max is not None else self._config.delay_max
        
        # Validate delays
        if min_delay < 0:
            raise ValidationError(f"delay_min must be >= 0, got {min_delay}")
        if max_delay < 0:
            raise ValidationError(f"delay_max must be >= 0, got {max_delay}")
        if min_delay > max_delay:
            raise ValidationError(
                f"delay_min ({min_delay}) must be <= delay_max ({max_delay})"
            )
        
        try:
            # Generate humanized typing delays
            typing_sequence = self._humanizer.humanize_typing(text, min_delay, max_delay)
            
            # Type each character with its delay
            for char, delay in typing_sequence:
                pyautogui.write(char, interval=0)
                time.sleep(delay)
        except ValidationError:
            raise
        except Exception as e:
            raise DesktopError(f"Failed to type text: {e}")
    
    def hotkey(self, *keys: str) -> None:
        """
        Press a combination of keys simultaneously.
        
        Uses pynput for cross-platform consistency.
        
        Args:
            *keys: Keys to press together (e.g., "ctrl", "c").
        
        Raises:
            ValidationError: If no keys provided or keys are invalid.
            DesktopError: If hotkey operation fails.
        """
        if not keys:
            raise ValidationError("At least one key must be provided")
        
        try:
            # Map common key names to pynput Key enum
            key_map = {
                'ctrl': keyboard.Key.ctrl,
                'control': keyboard.Key.ctrl,
                'alt': keyboard.Key.alt,
                'shift': keyboard.Key.shift,
                'cmd': keyboard.Key.cmd,
                'command': keyboard.Key.cmd,
                'win': keyboard.Key.cmd,
                'windows': keyboard.Key.cmd,
                'super': keyboard.Key.cmd,
                'tab': keyboard.Key.tab,
                'enter': keyboard.Key.enter,
                'return': keyboard.Key.enter,
                'esc': keyboard.Key.esc,
                'escape': keyboard.Key.esc,
                'space': keyboard.Key.space,
                'backspace': keyboard.Key.backspace,
                'delete': keyboard.Key.delete,
                'up': keyboard.Key.up,
                'down': keyboard.Key.down,
                'left': keyboard.Key.left,
                'right': keyboard.Key.right,
                'home': keyboard.Key.home,
                'end': keyboard.Key.end,
                'pageup': keyboard.Key.page_up,
                'pagedown': keyboard.Key.page_down,
                'f1': keyboard.Key.f1,
                'f2': keyboard.Key.f2,
                'f3': keyboard.Key.f3,
                'f4': keyboard.Key.f4,
                'f5': keyboard.Key.f5,
                'f6': keyboard.Key.f6,
                'f7': keyboard.Key.f7,
                'f8': keyboard.Key.f8,
                'f9': keyboard.Key.f9,
                'f10': keyboard.Key.f10,
                'f11': keyboard.Key.f11,
                'f12': keyboard.Key.f12,
            }
            
            # Convert keys to pynput format
            pynput_keys = []
            for key in keys:
                key_lower = key.lower()
                if key_lower in key_map:
                    pynput_keys.append(key_map[key_lower])
                elif len(key) == 1:
                    # Single character key
                    pynput_keys.append(key)
                else:
                    raise ValidationError(f"Unknown key: '{key}'")
            
            # Press all keys
            controller = keyboard.Controller()
            
            # Press all keys down
            for key in pynput_keys:
                controller.press(key)
            
            # Release all keys in reverse order
            for key in reversed(pynput_keys):
                controller.release(key)
        
        except ValidationError:
            raise
        except Exception as e:
            raise DesktopError(f"Failed to execute hotkey {keys}: {e}")
    
    def screenshot(self, path: str) -> str:
        """
        Capture a screenshot and save to file.
        
        Args:
            path: Path where screenshot should be saved.
        
        Returns:
            Path to the saved screenshot file.
        
        Raises:
            ValidationError: If path is empty.
            DesktopError: If screenshot operation fails.
        """
        if not path:
            raise ValidationError("path cannot be empty")
        
        try:
            screenshot = pyautogui.screenshot()
            screenshot.save(path)
            return path
        except Exception as e:
            raise DesktopError(f"Failed to capture screenshot: {e}")
    
    def get_screen_size(self) -> Tuple[int, int]:
        """
        Get the screen size.
        
        Returns:
            Tuple of (width, height) in pixels.
        """
        return (self._screen_width, self._screen_height)
    
    def get_mouse_position(self) -> Tuple[int, int]:
        """
        Get the current mouse cursor position.
        
        Returns:
            Tuple of (x, y) coordinates.
        """
        return pyautogui.position()
    
    def find_click(
        self,
        template_path: str,
        threshold: Optional[float] = None,
        retries: Optional[int] = None,
        timeout: Optional[int] = None,
        jitter: Optional[int] = None,
        button: Literal["left", "right", "middle"] = "left",
        clicks: int = 1
    ) -> Tuple[int, int]:
        """
        Find a template on screen and click it with humanization.
        
        Combines CVModule.find_template() with click() operation. Includes
        retry logic with configurable attempts and applies jitter after
        finding the template.
        
        Args:
            template_path: Path to the template image file.
            threshold: Minimum confidence threshold (0.0 to 1.0). Default 0.8.
            retries: Number of retry attempts. If None, uses config value.
            timeout: Total timeout in seconds. If None, uses config value.
            jitter: Jitter amount in pixels. If None, uses config value.
            button: Mouse button to click ("left", "right", or "middle").
            clicks: Number of clicks (1 for single, 2 for double, 3 for triple).
        
        Returns:
            Tuple of (x, y) coordinates where the template was found and clicked.
        
        Raises:
            ValidationError: If template_path doesn't exist or parameters are invalid.
            TemplateNotFoundError: If template not found after all retries.
            DesktopError: If click operation fails.
        """
        # Lazy-load CV module
        if self._cv_module is None:
            from guicli.cv_module import CVModule
            self._cv_module = CVModule()
        
        # Use config values if not provided
        threshold_value = threshold if threshold is not None else 0.8
        retries_value = retries if retries is not None else self._config.retries
        timeout_value = timeout if timeout is not None else self._config.timeout
        jitter_value = jitter if jitter is not None else self._config.jitter
        
        # Validate retries
        if retries_value < 0:
            raise ValidationError(f"retries must be >= 0, got {retries_value}")
        
        # Calculate retry delay based on timeout and retries
        if retries_value > 0:
            retry_delay = timeout_value / (retries_value + 1)
        else:
            retry_delay = 0
        
        # Attempt to find template with retries
        last_error = None
        for attempt in range(retries_value + 1):
            try:
                # Invalidate cache to get fresh screenshot
                self._cv_module.invalidate_cache()
                
                # Find template
                position = self._cv_module.find_template(
                    template_path=template_path,
                    threshold=threshold_value
                )
                
                if position is not None:
                    x, y = position
                    
                    # Click at the found position with jitter
                    self.click(
                        x=x,
                        y=y,
                        button=button,
                        clicks=clicks,
                        jitter=jitter_value
                    )
                    
                    return position
                
                # Template not found, prepare for retry
                if attempt < retries_value:
                    time.sleep(retry_delay)
            
            except ValidationError:
                # Re-raise validation errors immediately
                raise
            except Exception as e:
                last_error = e
                if attempt < retries_value:
                    time.sleep(retry_delay)
        
        # All retries exhausted
        if last_error is not None:
            raise TemplateNotFoundError(
                template_path=template_path,
                retries=retries_value
            ) from last_error
        else:
            raise TemplateNotFoundError(
                template_path=template_path,
                retries=retries_value
            )
    
    def _validate_coordinates(self, x: int, y: int) -> None:
        """
        Validate that coordinates are within screen bounds.
        
        Args:
            x: X coordinate to validate.
            y: Y coordinate to validate.
        
        Raises:
            ValidationError: If coordinates are out of bounds.
        """
        if x < 0 or x >= self._screen_width:
            raise ValidationError(
                f"X coordinate {x} is out of bounds. "
                f"Screen width is {self._screen_width} (valid range: 0-{self._screen_width-1})"
            )
        
        if y < 0 or y >= self._screen_height:
            raise ValidationError(
                f"Y coordinate {y} is out of bounds. "
                f"Screen height is {self._screen_height} (valid range: 0-{self._screen_height-1})"
            )

    def scroll(
        self,
        direction: Literal["up", "down", "left", "right"] = "down",
        amount: int = 3,
        x: Optional[int] = None,
        y: Optional[int] = None
    ) -> None:
        """
        Scroll the mouse wheel.
        
        Args:
            direction: Scroll direction ("up", "down", "left", "right").
            amount: Number of scroll units (positive integer).
            x: Optional X coordinate to scroll at. If None, scrolls at current position.
            y: Optional Y coordinate to scroll at. If None, scrolls at current position.
        
        Raises:
            ValidationError: If direction is invalid or amount is not positive.
            DesktopError: If scroll operation fails.
        """
        valid_directions = ["up", "down", "left", "right"]
        if direction not in valid_directions:
            raise ValidationError(
                f"Invalid direction '{direction}'. Must be one of {valid_directions}"
            )
        
        if amount < 1:
            raise ValidationError(f"amount must be >= 1, got {amount}")
        
        # Move to position if coordinates specified
        if x is not None and y is not None:
            self._validate_coordinates(x, y)
            pyautogui.moveTo(x, y)
        
        try:
            if direction == "up":
                pyautogui.scroll(amount)
            elif direction == "down":
                pyautogui.scroll(-amount)
            elif direction == "left":
                pyautogui.hscroll(-amount)
            elif direction == "right":
                pyautogui.hscroll(amount)
        except Exception as e:
            raise DesktopError(f"Failed to scroll {direction}: {e}")

    def drag(
        self,
        start_x: int,
        start_y: int,
        end_x: int,
        end_y: int,
        duration: float = 0.5,
        button: Literal["left", "right", "middle"] = "left"
    ) -> None:
        """
        Drag from one point to another.
        
        Args:
            start_x: Starting X coordinate.
            start_y: Starting Y coordinate.
            end_x: Ending X coordinate.
            end_y: Ending Y coordinate.
            duration: Time to take for the drag in seconds.
            button: Mouse button to use for dragging.
        
        Raises:
            ValidationError: If coordinates are out of bounds.
            DesktopError: If drag operation fails.
        """
        # Validate coordinates
        self._validate_coordinates(start_x, start_y)
        self._validate_coordinates(end_x, end_y)
        
        # Validate button
        valid_buttons = ["left", "right", "middle"]
        if button not in valid_buttons:
            raise ValidationError(
                f"Invalid button '{button}'. Must be one of {valid_buttons}"
            )
        
        if duration < 0:
            raise ValidationError(f"duration must be >= 0, got {duration}")
        
        try:
            # Move to start position
            pyautogui.moveTo(start_x, start_y)
            # Perform drag to end position
            pyautogui.drag(
                end_x - start_x,
                end_y - start_y,
                duration=duration,
                button=button
            )
        except Exception as e:
            raise DesktopError(f"Failed to drag from ({start_x}, {start_y}) to ({end_x}, {end_y}): {e}")

    def wait_for_image(
        self,
        template_path: str,
        threshold: float = 0.8,
        timeout: int = 30,
        interval: float = 0.5
    ) -> Tuple[int, int]:
        """
        Wait until a template image appears on screen.
        
        Args:
            template_path: Path to the template image file.
            threshold: Minimum confidence threshold (0.0 to 1.0).
            timeout: Maximum time to wait in seconds.
            interval: Time between checks in seconds.
        
        Returns:
            Tuple of (x, y) coordinates where the template was found.
        
        Raises:
            ValidationError: If template_path doesn't exist.
            TemplateNotFoundError: If template not found within timeout.
        """
        # Lazy-load CV module
        if self._cv_module is None:
            from guicli.cv_module import CVModule
            self._cv_module = CVModule()
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                # Invalidate cache to get fresh screenshot
                self._cv_module.invalidate_cache()
                
                # Find template
                position = self._cv_module.find_template(
                    template_path=template_path,
                    threshold=threshold
                )
                
                if position is not None:
                    return position
                
            except Exception:
                pass  # Continue waiting
            
            time.sleep(interval)
        
        # Timeout reached
        raise TemplateNotFoundError(
            template_path=template_path,
            retries=int(timeout / interval)
        )

