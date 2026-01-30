"""
Humanizer module for creating human-like behavior in UI automation.

This module provides functionality to make automated actions appear more natural
by adding randomization, easing curves, and variable delays.
"""

import random
import time
from typing import List, Tuple


class Humanizer:
    """
    Humanizer class for creating natural, human-like behavior in automation.
    
    This class provides methods to:
    - Add jitter (random offset) to click coordinates
    - Generate smooth Bezier curve paths for mouse movement
    - Create variable typing delays with punctuation awareness
    - Add random sleep delays between actions
    """
    
    def humanize_click(self, x: int, y: int, jitter: int = 2) -> Tuple[int, int]:
        """
        Apply random jitter to click coordinates.
        
        Args:
            x: Target x coordinate
            y: Target y coordinate
            jitter: Maximum pixel offset in each direction (default: 2)
            
        Returns:
            Tuple of (x, y) with jitter applied
            
        Example:
            >>> humanizer = Humanizer()
            >>> new_x, new_y = humanizer.humanize_click(100, 200, jitter=5)
            >>> # new_x will be in range [95, 105], new_y in [195, 205]
        """
        offset_x = random.randint(-jitter, jitter)
        offset_y = random.randint(-jitter, jitter)
        return (x + offset_x, y + offset_y)
    
    def humanize_move(
        self,
        start: Tuple[int, int],
        end: Tuple[int, int],
        speed: float = 1.0,
        jitter: int = 2
    ) -> List[Tuple[int, int]]:
        """
        Generate a smooth Bezier curve path for mouse movement.
        
        Creates a natural-looking curved path from start to end using a cubic
        Bezier curve with two randomly placed control points. The number of
        steps is adjusted based on distance and speed.
        
        Args:
            start: Starting (x, y) coordinates
            end: Ending (x, y) coordinates
            speed: Speed multiplier (higher = faster, fewer steps) (default: 1.0)
            jitter: Jitter to apply to final position (default: 2)
            
        Returns:
            List of (x, y) coordinate tuples forming the path
            
        Example:
            >>> humanizer = Humanizer()
            >>> path = humanizer.humanize_move((0, 0), (100, 100), speed=1.0)
            >>> # Returns curved path with ~50 points
        """
        # Apply jitter to end position
        end_x, end_y = self.humanize_click(end[0], end[1], jitter)
        end = (end_x, end_y)
        
        # Calculate distance to determine number of steps
        distance = ((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2) ** 0.5
        
        # Adjust steps based on distance and speed
        # More steps for longer distances, fewer for higher speed
        base_steps = max(10, int(distance / 10))
        steps = max(10, int(base_steps / speed))
        
        # Generate two random control points for Bezier curve
        # Control points are placed roughly 1/3 and 2/3 along the path
        # with random perpendicular offset for natural curve
        cp1_x = start[0] + (end[0] - start[0]) * random.uniform(0.2, 0.4)
        cp1_y = start[1] + (end[1] - start[1]) * random.uniform(0.2, 0.4)
        
        # Add perpendicular offset to control points
        offset1 = random.uniform(-distance * 0.2, distance * 0.2)
        cp1_x += offset1
        cp1_y += offset1
        
        cp2_x = start[0] + (end[0] - start[0]) * random.uniform(0.6, 0.8)
        cp2_y = start[1] + (end[1] - start[1]) * random.uniform(0.6, 0.8)
        
        offset2 = random.uniform(-distance * 0.2, distance * 0.2)
        cp2_x += offset2
        cp2_y += offset2
        
        cp1 = (cp1_x, cp1_y)
        cp2 = (cp2_x, cp2_y)
        
        # Generate Bezier curve points
        curve = []
        for i in range(steps + 1):
            t = i / steps
            
            # Cubic Bezier formula: B(t) = (1-t)³*P0 + 3*(1-t)²*t*P1 + 3*(1-t)*t²*P2 + t³*P3
            x = (
                (1 - t) ** 3 * start[0] +
                3 * (1 - t) ** 2 * t * cp1[0] +
                3 * (1 - t) * t ** 2 * cp2[0] +
                t ** 3 * end[0]
            )
            
            y = (
                (1 - t) ** 3 * start[1] +
                3 * (1 - t) ** 2 * t * cp1[1] +
                3 * (1 - t) * t ** 2 * cp2[1] +
                t ** 3 * end[1]
            )
            
            curve.append((int(x), int(y)))
        
        return curve
    
    def humanize_typing(
        self,
        text: str,
        delay_min: float = 0.05,
        delay_max: float = 0.2
    ) -> List[Tuple[str, float]]:
        """
        Generate variable typing delays for each character.
        
        Creates realistic typing patterns by:
        - Random delays between delay_min and delay_max for each character
        - Longer delays after punctuation marks
        - Shorter delays for spaces
        
        Args:
            text: Text to type
            delay_min: Minimum delay between characters in seconds (default: 0.05)
            delay_max: Maximum delay between characters in seconds (default: 0.2)
            
        Returns:
            List of (character, delay) tuples
            
        Example:
            >>> humanizer = Humanizer()
            >>> typing = humanizer.humanize_typing("Hi there!", 0.05, 0.2)
            >>> # Returns [('H', 0.12), ('i', 0.08), (' ', 0.04), ...]
            >>> # Delay after '!' will be longer (0.15-0.50)
        """
        delays = []
        
        for char in text:
            # Generate base delay
            base_delay = random.uniform(delay_min, delay_max)
            
            # Adjust delay based on character type
            if char in '.!?,;:':
                # Longer delay after punctuation (1.5x to 2.5x)
                base_delay *= random.uniform(1.5, 2.5)
            elif char == ' ':
                # Shorter delay for spaces (0.5x to 0.8x)
                base_delay *= random.uniform(0.5, 0.8)
            
            delays.append((char, base_delay))
        
        return delays
    
    def random_sleep(self, min_sec: float, max_sec: float) -> None:
        """
        Sleep for a random duration between min_sec and max_sec.
        
        Args:
            min_sec: Minimum sleep duration in seconds
            max_sec: Maximum sleep duration in seconds
            
        Example:
            >>> humanizer = Humanizer()
            >>> humanizer.random_sleep(1.0, 3.0)  # Sleeps 1-3 seconds
        """
        duration = random.uniform(min_sec, max_sec)
        time.sleep(duration)
