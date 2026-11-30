import os

# Read the controller while Dolphin has focus
os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"

# Silence pygame welcome message
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = ""

import subprocess
import sys
import pygame
import Quartz
from pygame.joystick import JoystickType


def focus_dolphin() -> bool:
    """
    Uses applescript to focus on the Mario Kart Wii window of Dolphin and resize it
    to 935 x 540 so that it does not have any black bars. Pins it to the top left so
    that notification banners stay out of screenshots.
    """
    applescript = """
    tell application "System Events"
        set dolphinProcess to first process whose name is "Dolphin"
        repeat with win in (every window of dolphinProcess)
            if exists (name of win) then
                if name of win contains "Mario Kart Wii" then
                    -- Raising reorders the windows and makes "win" point to a different one, so it
                    -- has to come last
                    set position of win to {0, 20}
                    set size of win to {935, 540}
                    perform action "AXRaise" of win
                    set frontmost of dolphinProcess to true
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
    options = (
        Quartz.kCGWindowListOptionOnScreenOnly  # type: ignore
        | Quartz.kCGWindowListExcludeDesktopElements  # type: ignore
    )
    windowList = Quartz.CGWindowListCopyWindowInfo(  # type: ignore
        options, Quartz.kCGNullWindowID  # type: ignore
    )
    for window in windowList:
        if window["kCGWindowOwnerName"] == "Dolphin" and "Mario Kart Wii" in window.get(
            "kCGWindowName", ""
        ):
            bounds = window["kCGWindowBounds"]
            return {
                "top": int(bounds["Y"]) + 28,
                "left": int(bounds["X"]),
                "width": int(bounds["Width"]),
                "height": int(bounds["Height"]) - 28,
            }
    return {}


def read_controller(joystick: JoystickType) -> dict:
    # Process events (necessary to update joystick state)
    pygame.event.pump()

    # Named by GameCube button, and Dolphin is set up with Xbox A/B and X/Y swapped
    return {
        "A": joystick.get_button(1),
        "B": joystick.get_button(0),
        "X": joystick.get_button(3),
        "Y": joystick.get_button(2),
        "Start": joystick.get_button(6),
        "L": joystick.get_button(9),
        "R": joystick.get_button(10),
        "Main Stick": (joystick.get_axis(0), joystick.get_axis(1)),
        "C Stick": (joystick.get_axis(2), joystick.get_axis(3)),
        "Left Trigger": joystick.get_axis(4),
        "Right Trigger": joystick.get_axis(5),
        "D-Pad Up": joystick.get_button(11),
        "D-Pad Down": joystick.get_button(12),
        "D-Pad Left": joystick.get_button(13),
        "D-Pad Right": joystick.get_button(14),
        "Left Stick Click": joystick.get_button(7),
        "Right Stick Click": joystick.get_button(8),
        "Share": joystick.get_button(15),
    }


def notify(message: str):
    """
    Prints a message and shows it as a desktop notification in the terminal.
    """
    print(message, flush=True)
    if sys.stdout.isatty():
        print(f"\033]9;{message}\a", end="", flush=True)
