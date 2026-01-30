"""
Computer Vision module for template matching using OpenCV.
"""

from typing import Optional, Tuple, List
import os
import numpy as np
import cv2
import pyautogui

from guicli.exceptions import ValidationError, TemplateNotFoundError
from guicli.utils.retry import retry_operation


class CVModule:
    """
    Computer Vision module for finding UI elements using template matching.
    
    Uses OpenCV's matchTemplate with TM_CCOEFF_NORMED method for robust
    template matching. Supports caching screenshots to avoid redundant captures.
    """
    
    def __init__(self):
        """Initialize the CV module."""
        self._cached_screenshot: Optional[np.ndarray] = None
        self._cache_valid = False
    
    def find_template(
        self,
        template_path: str,
        screenshot: Optional[np.ndarray] = None,
        threshold: float = 0.8,
        region: Optional[Tuple[int, int, int, int]] = None,
        retries: int = 3
    ) -> Optional[Tuple[int, int]]:
        """
        Find a template image on the screen using template matching.
        
        Uses OpenCV's matchTemplate with TM_CCOEFF_NORMED method. Returns
        the center coordinates of the best match if confidence >= threshold.
        Automatically retries with exponential backoff if template not found.
        
        Args:
            template_path: Path to the template image file.
            screenshot: Optional pre-captured screenshot. If None, captures screen.
            threshold: Minimum confidence threshold (0.0 to 1.0). Default 0.8.
            region: Optional region to search (x, y, width, height). If None, searches full screen.
            retries: Number of retry attempts if template not found. Default 3.
        
        Returns:
            Tuple of (x, y) center coordinates of the best match, or None if not found.
        
        Raises:
            ValidationError: If template_path doesn't exist, threshold is out of range,
                           or region is invalid.
            TemplateNotFoundError: If template not found after all retries.
        """
        # Validate template path
        if not os.path.exists(template_path):
            raise ValidationError(f"Template file not found: '{template_path}'")
        
        # Validate threshold
        if not 0.0 <= threshold <= 1.0:
            raise ValidationError(
                f"threshold must be in range [0.0, 1.0], got {threshold}"
            )
        
        # Define the actual find operation
        def _find_once():
            # Invalidate cache to get fresh screenshot on retry
            self.invalidate_cache()
            
            # Load template image
            template = cv2.imread(template_path)
            if template is None:
                raise ValidationError(f"Failed to load template image: '{template_path}'")
            
            # Convert template to grayscale for faster matching
            template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
            template_height, template_width = template_gray.shape
            
            # Get screenshot
            current_screenshot = screenshot if screenshot is not None else self.capture_screen(region)
            
            # Convert screenshot to grayscale
            screenshot_gray = cv2.cvtColor(current_screenshot, cv2.COLOR_BGR2GRAY)
            
            # Validate screenshot is large enough for template
            screen_height, screen_width = screenshot_gray.shape
            if template_width > screen_width or template_height > screen_height:
                raise ValidationError(
                    f"Template size ({template_width}x{template_height}) is larger than "
                    f"screenshot size ({screen_width}x{screen_height})"
                )
            
            # Perform template matching
            result = cv2.matchTemplate(screenshot_gray, template_gray, cv2.TM_CCOEFF_NORMED)
            
            # Find the best match
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
            
            # Check if match meets threshold
            if max_val < threshold:
                raise TemplateNotFoundError(template_path, retries)
            
            # Calculate center coordinates of the match
            top_left_x, top_left_y = max_loc
            center_x = top_left_x + template_width // 2
            center_y = top_left_y + template_height // 2
            
            # Adjust coordinates if region was specified
            if region is not None:
                region_x, region_y, _, _ = region
                center_x += region_x
                center_y += region_y
            
            return (center_x, center_y)
        
        # Apply retry logic with exponential backoff (default 3 retries, 0.5s initial delay)
        try:
            return retry_operation(
                _find_once,
                retries=retries,
                initial_delay=0.5,
                backoff_factor=2.0,
                exceptions=(TemplateNotFoundError,)
            )
        except TemplateNotFoundError:
            # Return None instead of raising if template not found after retries
            return None
    
    def find_all_templates(
        self,
        template_path: str,
        threshold: float = 0.8,
        screenshot: Optional[np.ndarray] = None
    ) -> List[Tuple[int, int]]:
        """
        Find all occurrences of a template on the screen.
        
        Returns a list of center coordinates for all matches that meet
        the threshold requirement.
        
        Args:
            template_path: Path to the template image file.
            threshold: Minimum confidence threshold (0.0 to 1.0). Default 0.8.
            screenshot: Optional pre-captured screenshot. If None, captures screen.
        
        Returns:
            List of (x, y) center coordinates for all matches.
        
        Raises:
            ValidationError: If template_path doesn't exist or threshold is out of range.
        """
        # Validate template path
        if not os.path.exists(template_path):
            raise ValidationError(f"Template file not found: '{template_path}'")
        
        # Validate threshold
        if not 0.0 <= threshold <= 1.0:
            raise ValidationError(
                f"threshold must be in range [0.0, 1.0], got {threshold}"
            )
        
        # Load template image
        template = cv2.imread(template_path)
        if template is None:
            raise ValidationError(f"Failed to load template image: '{template_path}'")
        
        # Convert template to grayscale
        template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
        template_height, template_width = template_gray.shape
        
        # Get screenshot
        if screenshot is None:
            screenshot = self.capture_screen()
        
        # Convert screenshot to grayscale
        screenshot_gray = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
        
        # Perform template matching
        result = cv2.matchTemplate(screenshot_gray, template_gray, cv2.TM_CCOEFF_NORMED)
        
        # Find all locations where match value >= threshold
        locations = np.where(result >= threshold)
        
        # Convert to list of center coordinates
        matches = []
        for pt_y, pt_x in zip(*locations):
            center_x = pt_x + template_width // 2
            center_y = pt_y + template_height // 2
            matches.append((center_x, center_y))
        
        return matches
    
    def capture_screen(
        self,
        region: Optional[Tuple[int, int, int, int]] = None
    ) -> np.ndarray:
        """
        Capture a screenshot of the screen or a specific region.
        
        Caches the screenshot to avoid redundant captures when finding
        multiple templates on the same screen.
        
        Args:
            region: Optional region to capture (x, y, width, height).
                   If None, captures the full screen.
        
        Returns:
            Screenshot as a numpy array in BGR format (OpenCV format).
        
        Raises:
            ValidationError: If region coordinates are invalid.
        """
        # Validate region if provided
        if region is not None:
            x, y, width, height = region
            if x < 0 or y < 0:
                raise ValidationError(f"Region coordinates must be >= 0, got ({x}, {y})")
            if width <= 0 or height <= 0:
                raise ValidationError(f"Region dimensions must be > 0, got ({width}, {height})")
        
        # Check if we can use cached screenshot (only for full screen captures)
        if region is None and self._cache_valid and self._cached_screenshot is not None:
            return self._cached_screenshot
        
        # Capture screenshot
        if region is not None:
            x, y, width, height = region
            screenshot_pil = pyautogui.screenshot(region=(x, y, width, height))
        else:
            screenshot_pil = pyautogui.screenshot()
        
        # Convert PIL image to numpy array (RGB format)
        screenshot_rgb = np.array(screenshot_pil)
        
        # Convert RGB to BGR (OpenCV format)
        screenshot_bgr = cv2.cvtColor(screenshot_rgb, cv2.COLOR_RGB2BGR)
        
        # Cache full screen screenshots
        if region is None:
            self._cached_screenshot = screenshot_bgr
            self._cache_valid = True
        
        return screenshot_bgr
    
    def invalidate_cache(self) -> None:
        """
        Invalidate the cached screenshot.
        
        Call this when you know the screen has changed and want to force
        a fresh capture on the next find operation.
        """
        self._cache_valid = False
        self._cached_screenshot = None
