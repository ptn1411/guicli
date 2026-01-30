"""
Unit tests for CV Module (Computer Vision).
"""

import os
import tempfile
import numpy as np
import cv2
import pytest

from guicli.cv_module import CVModule
from guicli.exceptions import ValidationError


class TestCVModule:
    """Test suite for CVModule class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.cv_module = CVModule()
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        """Clean up test fixtures."""
        # Clean up temp files
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def _create_test_image(self, width: int, height: int, color: tuple) -> np.ndarray:
        """Helper to create a test image."""
        image = np.zeros((height, width, 3), dtype=np.uint8)
        image[:] = color
        return image
    
    def _save_image(self, image: np.ndarray, filename: str) -> str:
        """Helper to save an image to temp directory."""
        path = os.path.join(self.temp_dir, filename)
        cv2.imwrite(path, image)
        return path
    
    def test_init(self):
        """Test CVModule initialization."""
        cv = CVModule()
        assert cv._cached_screenshot is None
        assert cv._cache_valid is False
    
    def test_find_template_invalid_threshold_too_low(self):
        """Test find_template raises error for threshold < 0.0."""
        template_path = self._save_image(
            self._create_test_image(10, 10, (255, 0, 0)),
            "template.png"
        )
        
        with pytest.raises(ValidationError) as exc_info:
            self.cv_module.find_template(template_path, threshold=-0.1)
        
        assert "threshold must be in range [0.0, 1.0]" in str(exc_info.value)
    
    def test_find_template_invalid_threshold_too_high(self):
        """Test find_template raises error for threshold > 1.0."""
        template_path = self._save_image(
            self._create_test_image(10, 10, (255, 0, 0)),
            "template.png"
        )
        
        with pytest.raises(ValidationError) as exc_info:
            self.cv_module.find_template(template_path, threshold=1.5)
        
        assert "threshold must be in range [0.0, 1.0]" in str(exc_info.value)
    
    def test_find_template_nonexistent_file(self):
        """Test find_template raises error for non-existent template file."""
        with pytest.raises(ValidationError) as exc_info:
            self.cv_module.find_template("/nonexistent/template.png")
        
        assert "Template file not found" in str(exc_info.value)
    
    def test_find_template_with_screenshot(self):
        """Test find_template with provided screenshot."""
        # Create a screenshot with a distinctive pattern in the center
        screenshot = self._create_test_image(200, 200, (100, 100, 100))
        # Create a unique pattern (checkerboard) in the center
        for i in range(75, 125, 10):
            for j in range(75, 125, 10):
                if (i + j) % 20 == 0:
                    screenshot[i:i+10, j:j+10] = (0, 0, 255)  # Red
                else:
                    screenshot[i:i+10, j:j+10] = (255, 255, 0)  # Yellow
        
        # Create template matching the pattern
        template = screenshot[75:125, 75:125].copy()
        template_path = self._save_image(template, "pattern.png")
        
        # Find the template
        result = self.cv_module.find_template(
            template_path,
            screenshot=screenshot,
            threshold=0.95
        )
        
        # Should find the center of the pattern
        assert result is not None
        x, y = result
        # Center should be around (100, 100)
        assert 95 <= x <= 105
        assert 95 <= y <= 105
    
    def test_find_template_not_found(self):
        """Test find_template returns None when template not found."""
        # Create a screenshot with a specific pattern
        screenshot = self._create_test_image(200, 200, (100, 100, 100))
        screenshot[50:100, 50:100] = (255, 0, 0)  # Blue square
        
        # Create a completely different pattern that won't match
        template = self._create_test_image(50, 50, (0, 255, 0))  # Green
        # Add some unique features to make it distinctive
        template[10:20, 10:20] = (255, 255, 255)  # White square
        template[30:40, 30:40] = (0, 0, 0)  # Black square
        template_path = self._save_image(template, "unique_template.png")
        
        # Try to find the template with high threshold
        result = self.cv_module.find_template(
            template_path,
            screenshot=screenshot,
            threshold=0.9
        )
        
        # Should not find anything
        assert result is None
    
    def test_find_template_template_larger_than_screenshot(self):
        """Test find_template raises error when template is larger than screenshot."""
        # Create small screenshot
        screenshot = self._create_test_image(50, 50, (100, 100, 100))
        
        # Create larger template
        template = self._create_test_image(100, 100, (0, 0, 255))
        template_path = self._save_image(template, "large_template.png")
        
        # Should raise validation error
        with pytest.raises(ValidationError) as exc_info:
            self.cv_module.find_template(
                template_path,
                screenshot=screenshot,
                threshold=0.8
            )
        
        assert "Template size" in str(exc_info.value)
        assert "is larger than" in str(exc_info.value)
    
    def test_find_all_templates(self):
        """Test find_all_templates finds multiple occurrences."""
        # Create a screenshot with multiple distinctive patterns
        screenshot = self._create_test_image(300, 300, (50, 50, 50))
        
        # Create a unique 30x30 pattern (small checkerboard)
        pattern = np.zeros((30, 30, 3), dtype=np.uint8)
        for i in range(0, 30, 10):
            for j in range(0, 30, 10):
                if (i + j) % 20 == 0:
                    pattern[i:i+10, j:j+10] = (255, 0, 0)  # Red
                else:
                    pattern[i:i+10, j:j+10] = (0, 255, 255)  # Cyan
        
        # Place pattern at 3 specific locations
        screenshot[50:80, 50:80] = pattern  # Pattern 1
        screenshot[50:80, 220:250] = pattern  # Pattern 2
        screenshot[220:250, 50:80] = pattern  # Pattern 3
        
        # Save pattern as template
        template_path = self._save_image(pattern, "pattern.png")
        
        # Find all templates with high threshold
        results = self.cv_module.find_all_templates(
            template_path,
            threshold=0.95,
            screenshot=screenshot
        )
        
        # Should find exactly 3 matches
        assert len(results) == 3
    
    def test_find_all_templates_invalid_threshold(self):
        """Test find_all_templates validates threshold range."""
        template_path = self._save_image(
            self._create_test_image(10, 10, (255, 0, 0)),
            "template.png"
        )
        
        with pytest.raises(ValidationError) as exc_info:
            self.cv_module.find_all_templates(template_path, threshold=2.0)
        
        assert "threshold must be in range [0.0, 1.0]" in str(exc_info.value)
    
    def test_capture_screen_invalid_region_negative_coords(self):
        """Test capture_screen raises error for negative region coordinates."""
        with pytest.raises(ValidationError) as exc_info:
            self.cv_module.capture_screen(region=(-10, 20, 100, 100))
        
        assert "Region coordinates must be >= 0" in str(exc_info.value)
    
    def test_capture_screen_invalid_region_zero_dimensions(self):
        """Test capture_screen raises error for zero region dimensions."""
        with pytest.raises(ValidationError) as exc_info:
            self.cv_module.capture_screen(region=(10, 20, 0, 100))
        
        assert "Region dimensions must be > 0" in str(exc_info.value)
    
    def test_invalidate_cache(self):
        """Test cache invalidation."""
        # Set up cache
        self.cv_module._cached_screenshot = np.zeros((100, 100, 3), dtype=np.uint8)
        self.cv_module._cache_valid = True
        
        # Invalidate cache
        self.cv_module.invalidate_cache()
        
        # Cache should be cleared
        assert self.cv_module._cache_valid is False
        assert self.cv_module._cached_screenshot is None
    
    def test_find_template_with_region(self):
        """Test find_template with region parameter."""
        # Create a screenshot with a red square
        screenshot = self._create_test_image(200, 200, (100, 100, 100))
        screenshot[75:125, 75:125] = (0, 0, 255)  # Red square at (75, 75)
        
        # Create template
        template = self._create_test_image(50, 50, (0, 0, 255))
        template_path = self._save_image(template, "red_square.png")
        
        # Find with region offset
        result = self.cv_module.find_template(
            template_path,
            screenshot=screenshot,
            threshold=0.9,
            region=(0, 0, 200, 200)
        )
        
        # Should find the template
        assert result is not None
