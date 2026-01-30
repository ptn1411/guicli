"""Models package for guicli."""

from guicli.models.actions import (
    Action,
    DesktopClickAction,
    DesktopMoveAction,
    DesktopTypeAction,
    DesktopHotkeyAction,
    DesktopFindClickAction,
    DesktopScrollAction,
    DesktopDragAction,
    WebNavigateAction,
    WebClickAction,
    WebTypeAction,
    WebSelectAction,
    WebScrollAction,
    WaitAction,
    WaitForImageAction,
    ScreenshotAction,
)
from guicli.models.results import Result, FindResult

__all__ = [
    "Action",
    "DesktopClickAction",
    "DesktopMoveAction",
    "DesktopTypeAction",
    "DesktopHotkeyAction",
    "DesktopFindClickAction",
    "DesktopScrollAction",
    "DesktopDragAction",
    "WebNavigateAction",
    "WebClickAction",
    "WebTypeAction",
    "WebSelectAction",
    "WebScrollAction",
    "WaitAction",
    "WaitForImageAction",
    "ScreenshotAction",
    "Result",
    "FindResult",
]

