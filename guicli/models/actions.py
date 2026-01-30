"""Action models for guicli automation tasks."""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List, Literal, Union, Tuple


@dataclass
class Action:
    """Base action class for all automation actions."""
    type: str = ""
    params: Dict[str, Any] = field(default_factory=dict)
    humanize: Optional[Dict[str, Any]] = None


@dataclass
class DesktopClickAction(Action):
    """Desktop click action with coordinates and button type."""
    x: int = 0
    y: int = 0
    button: Literal["left", "right", "middle"] = "left"
    clicks: int = 1
    jitter: int = 2
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "desktop.click"
        self.params = {
            "x": self.x,
            "y": self.y,
            "button": self.button,
            "clicks": self.clicks,
            "jitter": self.jitter
        }


@dataclass
class DesktopMoveAction(Action):
    """Desktop mouse move action with coordinates and speed."""
    x: int = 0
    y: int = 0
    speed: float = 1.0
    jitter: int = 2
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "desktop.move"
        self.params = {
            "x": self.x,
            "y": self.y,
            "speed": self.speed,
            "jitter": self.jitter
        }


@dataclass
class DesktopTypeAction(Action):
    """Desktop typing action with text and delays."""
    text: str = ""
    delay_min: float = 0.05
    delay_max: float = 0.2
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "desktop.type"
        self.params = {
            "text": self.text,
            "delay_min": self.delay_min,
            "delay_max": self.delay_max
        }


@dataclass
class DesktopHotkeyAction(Action):
    """Desktop hotkey action with key combination."""
    keys: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "desktop.hotkey"
        self.params = {
            "keys": self.keys
        }


@dataclass
class DesktopFindClickAction(Action):
    """Desktop find and click action using template matching."""
    template: str = ""
    threshold: float = 0.8
    retries: int = 3
    timeout: int = 10
    jitter: int = 2
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "desktop.find_click"
        self.params = {
            "template": self.template,
            "threshold": self.threshold,
            "retries": self.retries,
            "timeout": self.timeout,
            "jitter": self.jitter
        }


@dataclass
class WebNavigateAction(Action):
    """Web navigation action to a URL."""
    url: str = ""
    timeout: int = 30
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "web.navigate"
        self.params = {
            "url": self.url,
            "timeout": self.timeout
        }


@dataclass
class WebClickAction(Action):
    """Web click action on an element using selector."""
    selector: str = ""
    timeout: int = 10
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "web.click"
        self.params = {
            "selector": self.selector,
            "timeout": self.timeout
        }


@dataclass
class WebTypeAction(Action):
    """Web typing action into an element using selector."""
    selector: str = ""
    text: str = ""
    delay: float = 0.1
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "web.type"
        self.params = {
            "selector": self.selector,
            "text": self.text,
            "delay": self.delay
        }


@dataclass
class WebSelectAction(Action):
    """Web select action to choose an option in a dropdown."""
    selector: str = ""
    value: str = ""
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "web.select"
        self.params = {
            "selector": self.selector,
            "value": self.value
        }


@dataclass
class WaitAction(Action):
    """Wait action with duration in seconds or range for random wait."""
    seconds: Union[float, Tuple[float, float]] = 1.0
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "wait"
        self.params = {
            "seconds": self.seconds
        }


@dataclass
class ScreenshotAction(Action):
    """Screenshot action to capture screen or web page."""
    output: str = ""
    full_page: bool = False
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "screenshot"
        self.params = {
            "output": self.output,
            "full_page": self.full_page
        }


@dataclass
class DesktopScrollAction(Action):
    """Desktop scroll action for mouse wheel scrolling."""
    direction: Literal["up", "down", "left", "right"] = "down"
    amount: int = 3  # Number of scroll units
    x: Optional[int] = None  # Optional: scroll at specific coordinates
    y: Optional[int] = None
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "desktop.scroll"
        self.params = {
            "direction": self.direction,
            "amount": self.amount,
            "x": self.x,
            "y": self.y
        }


@dataclass
class DesktopDragAction(Action):
    """Desktop drag action to drag from one point to another."""
    start_x: int = 0
    start_y: int = 0
    end_x: int = 0
    end_y: int = 0
    duration: float = 0.5
    button: Literal["left", "right", "middle"] = "left"
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "desktop.drag"
        self.params = {
            "start_x": self.start_x,
            "start_y": self.start_y,
            "end_x": self.end_x,
            "end_y": self.end_y,
            "duration": self.duration,
            "button": self.button
        }


@dataclass
class WaitForImageAction(Action):
    """Wait until a template image appears on screen."""
    template: str = ""
    threshold: float = 0.8
    timeout: int = 30
    interval: float = 0.5  # Check interval in seconds
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "wait_for_image"
        self.params = {
            "template": self.template,
            "threshold": self.threshold,
            "timeout": self.timeout,
            "interval": self.interval
        }


@dataclass
class WebScrollAction(Action):
    """Web page scroll action."""
    direction: Literal["up", "down"] = "down"
    amount: int = 300  # Pixels to scroll
    selector: Optional[str] = None  # Optional: scroll within element
    
    def __post_init__(self):
        """Set action type and params after initialization."""
        if not self.type:
            self.type = "web.scroll"
        self.params = {
            "direction": self.direction,
            "amount": self.amount,
            "selector": self.selector
        }

