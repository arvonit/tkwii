import time
import Quartz
import util
from mss.base import MSSBase
from mss.screenshot import ScreenShot

# The recording dot spills past its screen's edge and Notification Center covers the
# whole screen with a see-through window whenever it shows a banner in the corner
IGNORED_WINDOWS = {"StatusIndicator", "Notification Center"}


class DolphinWindow:
    """
    The Mario Kart Wii window as a place to take screenshots of.
    """

    def __init__(self):
        self.bounds: dict[str, int] = {}

    def focus(self) -> bool:
        """
        Brings the game to the front and saves its bounds.
        """
        self.bounds = {}
        if util.focus_dolphin():
            time.sleep(0.5)  # Let the window finish moving
            self.bounds = util.get_dolphin_bounds()
        return bool(self.bounds)

    def is_unobstructed(self) -> bool:
        """
        Checks that the game is frontmost, has not moved, and has nothing on top of it.
        """
        if not self.bounds or util.get_dolphin_bounds() != self.bounds:
            return False

        # Windows are listed front to back
        windows = Quartz.CGWindowListCopyWindowInfo(  # type: ignore
            Quartz.kCGWindowListOptionOnScreenOnly  # type: ignore
            | Quartz.kCGWindowListExcludeDesktopElements,  # type: ignore
            Quartz.kCGNullWindowID,  # type: ignore
        )
        for window in windows:
            if window["kCGWindowLayer"] == 0:
                return "Mario Kart Wii" in window.get("kCGWindowName", "")
            if window.get("kCGWindowName") in IGNORED_WINDOWS:
                continue
            # Dialogs and the menu bar are above layer 0
            if window["kCGWindowAlpha"] > 0 and self.overlaps(
                window["kCGWindowBounds"]
            ):
                return False
        return False

    def overlaps(self, other: dict[str, float]) -> bool:
        return (
            other["X"] < self.bounds["left"] + self.bounds["width"]
            and other["X"] + other["Width"] > self.bounds["left"]
            and other["Y"] < self.bounds["top"] + self.bounds["height"]
            and other["Y"] + other["Height"] > self.bounds["top"]
        )

    def grab(self, sct: MSSBase) -> ScreenShot:
        return sct.grab(self.bounds)
