"""Result models for guicli automation task execution."""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, Tuple
from guicli.models.actions import Action


@dataclass
class Result:
    """Result of an action execution.
    
    Attributes:
        success: Whether the action completed successfully
        action: The action that was executed
        duration_ms: Time taken to execute the action in milliseconds
        error: Error message if the action failed
        screenshot_path: Path to screenshot captured on error
        metadata: Additional metadata about the execution
    """
    success: bool
    action: Action
    duration_ms: int
    error: Optional[str] = None
    screenshot_path: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FindResult(Result):
    """Result of a template matching find operation.
    
    Extends Result with additional information about the found template.
    
    Attributes:
        position: (x, y) coordinates of the found template center
        confidence: Confidence score of the match (0.0 to 1.0)
    """
    position: Optional[Tuple[int, int]] = None
    confidence: Optional[float] = None
