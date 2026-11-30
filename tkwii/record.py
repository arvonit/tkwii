import os

# Tell SDL to not open a window by setting the video driver to dummy
os.environ["SDL_VIDEODRIVER"] = "dummy"

import math
import shutil
import threading
import time
import mss
import pygame
import util
from datetime import datetime
from typing import Optional
from PIL import Image
from pygame import joystick
from pygame.joystick import JoystickType
from pygame.time import Clock
from episode import EPISODES_DIR, Episode
from window import DolphinWindow

FPS = 15
POLL_RATE = 120
IMAGE_SIZE = (468, 256)
SELECT_BUTTON = 4
DEBOUNCE = 0.5
HEALTH_CHECK_INTERVAL = 0.25
MIN_FREE_BYTES = 2_000_000_000


class Recorder:
    """
    Records an episode each time that Select turns recording on and then off.
    """

    def __init__(self, window: DolphinWindow):
        self.window = window
        self.joystick: Optional[JoystickType] = None
        self.episode: Optional[Episode] = None
        # Replaced on each poll and never modified, so threads can share it
        self.state: dict = {}
        self.select_down = False
        self.last_toggle = 0.0

    def run(self):
        clock = Clock()
        try:
            while self.handle_events():
                if self.joystick:
                    self.poll_input()
                if self.episode:
                    self.check_health()
                clock.tick(POLL_RATE)
        finally:
            if self.episode:
                self.stop("interrupted")

    def handle_events(self) -> bool:
        """
        Handles controller connections. Returns False when asked to quit.
        """
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.JOYDEVICEADDED and self.joystick is None:
                self.joystick = joystick.Joystick(event.device_index)
                print(f"{self.joystick.get_name()} connected")
            if event.type == pygame.JOYDEVICEREMOVED and self.joystick:
                if event.instance_id == self.joystick.get_instance_id():
                    print("Controller disconnected")
                    self.joystick = None
        return True

    def poll_input(self):
        """
        Logs each input that changes and toggles recording when Select is pressed.
        """
        state = util.read_controller(self.joystick)
        if self.episode:
            t = self.elapsed()
            for control, value in state.items():
                if value != self.state[control]:
                    self.episode.add_input(t, control, value)
        self.state = state

        select_down = bool(self.joystick.get_button(SELECT_BUTTON))
        if select_down and not self.select_down:
            self.toggle()
        self.select_down = select_down

    def toggle(self):
        if time.perf_counter() - self.last_toggle < DEBOUNCE:
            return
        if self.episode:
            self.stop("select")
        else:
            self.start()
        self.last_toggle = time.perf_counter()

    def start(self):
        if not self.window.focus():
            util.notify("Not recording: could not find and focus the game")
            return
        if problem := self.find_problem():
            util.notify(f"Not recording: {problem}")
            return

        # Focusing takes a while, so the last state is stale
        self.state = util.read_controller(self.joystick)
        self.start_time = time.perf_counter()
        self.episode = Episode.create(
            EPISODES_DIR / datetime.now().strftime("%Y-%m-%d_%H-%M-%S"),
            fps=FPS,
            controller=self.joystick.get_name(),
            bounds=self.window.bounds,
            initial=self.state,
        )
        self.skipped = 0
        self.capture_error = ""
        self.last_check = self.last_status = 0.0
        self.stopping = threading.Event()
        self.thread = threading.Thread(target=self.capture_loop, daemon=True)
        self.thread.start()
        util.notify("Recording started")

    def stop(self, reason: str):
        episode, self.episode = self.episode, None
        self.stopping.set()
        self.thread.join()

        # After a failure, the frames since the last good check can't be trusted
        if reason in ("select", "interrupted") and self.window.is_unobstructed():
            episode.commit_frames(self.elapsed())

        episode.close(self.elapsed(), reason, self.skipped)
        util.notify(f"Recording stopped ({reason}): {len(episode.frames)} frames")

    def elapsed(self) -> float:
        return time.perf_counter() - self.start_time

    def capture_loop(self):
        """
        Captures frames on a fixed schedule, skipping ones that it is too late for.
        """
        episode, slot = self.episode, 0
        try:
            # mss instances can't be shared between threads
            with mss.MSS() as sct:
                while not self.stopping.wait(max(0, slot / FPS - self.elapsed())):
                    t, state = self.elapsed(), self.state
                    shot = self.window.grab(sct)
                    t_end = self.elapsed()
                    image = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
                    episode.add_frame(t, t_end, image.resize(IMAGE_SIZE), state)
                    next_slot = max(slot + 1, math.ceil(self.elapsed() * FPS))
                    self.skipped += next_slot - slot - 1
                    slot = next_slot
        except Exception as error:
            self.capture_error = f"capture failed: {error}"

    def find_problem(self) -> Optional[str]:
        if self.joystick is None:
            return "controller disconnected"
        if not self.window.is_unobstructed():
            return "game window moved, closed, or covered"
        if shutil.disk_usage(EPISODES_DIR).free < MIN_FREE_BYTES:
            return "low disk space"

    def check_health(self):
        """
        Confirms the frames captured so far, or stops recording if something is wrong.
        """
        t = self.elapsed()
        if t - self.last_check < HEALTH_CHECK_INTERVAL and self.joystick:
            return
        self.last_check = t
        if problem := self.capture_error or self.find_problem():
            self.stop(problem)
            return

        self.episode.commit_frames(t)
        if t - self.last_status >= 1:
            self.last_status = t
            self.episode.flush()
            frames = len(self.episode.frames)
            print(
                f"{t:.0f}s  {frames} frames  {frames / t:.1f} fps  {self.skipped} skipped"
            )


def main():
    pygame.init()
    EPISODES_DIR.mkdir(parents=True, exist_ok=True)
    print("Press Select to start and stop recording, or Ctrl+C to quit")
    Recorder(DolphinWindow()).run()


if __name__ == "__main__":
    # Hide traceback
    try:
        main()
    except KeyboardInterrupt:
        pass
