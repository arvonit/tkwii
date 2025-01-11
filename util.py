import os

# Silence pygame welcome message
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = ""

import subprocess
import pygame
import AppKit
import Quartz
from pygame.joystick import JoystickType


def focus_dolphin() -> bool:
    """
    Uses applescript to focus on the Mario Kart Wii window of Dolphin and resize it
    to 935 x 540 so that it does not have any black bars.
    """
    applescript = """
    tell application "System Events"
        set dolphinProcess to first process whose name is "Dolphin"
        repeat with win in (every window of dolphinProcess)
            if exists (name of win) then
                if name of win contains "Mario Kart Wii" then
                    -- Bring to foreground
                    set frontmost of dolphinProcess to true
                    perform action "AXRaise" of win
                    -- Resize it
                    set size of win to {935, 540}
                    -- set position to {0, 20}
                    return true
                end if
            end if
        end repeat
        return false
    end tell
    """

    try:
        result = subprocess.run(
            ["osascript", "-e", applescript], capture_output=True, text=True, check=True
        )
        if "true" in result.stdout:
            return True
        else:
            print("Dolphin game window not found")
            return False
    except subprocess.CalledProcessError:
        print("Failed to focus on the Dolphin game window")
        return False


def get_dolphin_bounds() -> dict[str, int]:
    """
    Gets the bounds and position of the dolphin window. This is used to find the region
    of the screen to take screenshots of.
    """
    ws = AppKit.NSWorkspace.sharedWorkspace()  # type: ignore
    for app in ws.runningApplications():
        if app.localizedName() == "Dolphin":
            options = (
                Quartz.kCGWindowListOptionOnScreenOnly  # type: ignore
                | Quartz.kCGWindowListExcludeDesktopElements  # type: ignore
            )
            windowList = Quartz.CGWindowListCopyWindowInfo(  # type: ignore
                options, Quartz.kCGNullWindowID  # type: ignore
            )
            for window in windowList:
                if window[
                    "kCGWindowOwnerName"
                ] == "Dolphin" and "Mario Kart Wii" in window.get("kCGWindowName", ""):
                    bounds = window["kCGWindowBounds"]
                    # print(window)
                    return {
                        "top": bounds["Y"] + 28,
                        "left": bounds["X"],
                        "width": bounds["Width"],
                        "height": bounds["Height"] - 28,
                    }
    return {}


# def take_screenshot():
#     screenshot = sct.grab(bounds)
#     return screenshot


def read_controller(joystick: JoystickType) -> dict:
    # Process events (necessary to update joystick state)
    pygame.event.pump()

    return {
        "A": joystick.get_button(1),
        "B": joystick.get_button(0),
        "X": joystick.get_button(3),
        "Y": joystick.get_button(2),
        "Main Stick": (joystick.get_axis(0), joystick.get_axis(1)),
        "C Stick": (joystick.get_axis(2), joystick.get_axis(3)),
        "Left Trigger": joystick.get_axis(4),
        "Right Trigger": joystick.get_axis(5),
        "D-Pad Up": joystick.get_button(11),
        "D-Pad Down": joystick.get_button(12),
        "D-Pad Left": joystick.get_button(13),
        "D-Pad Right": joystick.get_button(14),
    }
