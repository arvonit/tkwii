"""
Script for playing back a recorded episode. Run with the episode's folder or nothing
for the latest one. Use the --check flag to just validate the recording.

Controls:
Space to play/pause
Left/Right to step
Up/Down to speed up/down
Home/End to jump
"""

import os

# Silence pygame welcome message
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = ""

import sys
import pygame
from bisect import bisect_right
from pathlib import Path
from PIL import Image
from pygame.time import Clock
from episode import EPISODES_DIR, Episode

WHITE, GRAY, GREEN, AMBER = (
    (235, 235, 235),
    (70, 70, 70),
    (80, 200, 120),
    (255, 180, 50),
)


class Viewer:
    """
    Plays an episode next to its controller state.
    """

    def __init__(self, episode: Episode):
        self.episode = episode
        self.index = 0
        self.speed = 1.0
        self.playing = False
        self.time = episode.frames[0]["t"]
        self.times = [frame["t"] for frame in episode.frames]
        self.input_times = [input["t"] for input in episode.inputs]

    def run(self):
        pygame.init()
        pygame.display.set_caption(self.episode.path.name)
        self.screen = pygame.display.set_mode((1000, 620))
        self.font = pygame.font.Font(None, 22)
        clock = Clock()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if event.type == pygame.KEYDOWN:
                    self.handle_key(event.key)
            elapsed = clock.tick(60) / 1000
            if self.playing:
                self.advance(elapsed)
            self.draw()

    def handle_key(self, key: int):
        if key == pygame.K_SPACE:
            self.playing = not self.playing
        elif key == pygame.K_LEFT:
            self.step(self.index - 1)
        elif key == pygame.K_RIGHT:
            self.step(self.index + 1)
        elif key == pygame.K_HOME:
            self.step(0)
        elif key == pygame.K_END:
            self.step(len(self.times) - 1)
        elif key == pygame.K_UP:
            self.speed = min(self.speed * 2, 8)
        elif key == pygame.K_DOWN:
            self.speed = max(self.speed / 2, 0.125)

    def step(self, index: int):
        """
        Pauses on a frame.
        """
        self.playing = False
        self.index = max(0, min(index, len(self.times) - 1))
        self.time = self.times[self.index]

    def advance(self, elapsed: float):
        """
        Plays by recorded time, so that skipped frames show up as pauses.
        """
        self.time += elapsed * self.speed
        self.index = max(0, bisect_right(self.times, self.time) - 1)
        if self.index == len(self.times) - 1:
            self.step(self.index)

    def changes(self) -> list[dict]:
        """
        Input changes since the previous frame, including taps that no frame shows.
        """
        since = self.times[self.index - 1] if self.index else -1
        start = bisect_right(self.input_times, since)
        end = bisect_right(self.input_times, self.times[self.index])
        return self.episode.inputs[start:end]

    def draw(self):
        frame = self.episode.frames[self.index]
        changes = self.changes()
        self.screen.fill((25, 25, 25))
        image = pygame.image.load(self.episode.path / frame["file"])
        self.screen.blit(pygame.transform.smoothscale(image, (702, 384)), (10, 10))
        self.draw_text(
            f"{frame['t']:.2f}s  frame {self.index + 1}/{len(self.times)}  {self.speed:g}x  "
            f"{'playing' if self.playing else 'paused'}",
            (10, 405),
        )

        changed = {change["control"] for change in changes}
        for i, (name, value) in enumerate(frame["controller"].items()):
            y = 10 + i * 34
            self.draw_text(name, (730, y), AMBER if name in changed else WHITE)
            self.draw_control(value, 870, y)

        for i, change in enumerate(changes[-8:]):
            text = f"{change['t']:.3f}  {change['control']} = {change['value']}"
            self.draw_text(text, (10, 435 + i * 22), AMBER)
        pygame.display.flip()

    def draw_text(self, text: str, position: tuple[int, int], color=WHITE):
        self.screen.blit(self.font.render(text, True, color), position)

    def draw_control(self, value, x: int, y: int):
        if isinstance(value, list):
            center = (x + 13, y + 10)
            pygame.draw.circle(self.screen, GRAY, center, 14)
            dot = (center[0] + value[0] * 12, center[1] + value[1] * 12)
            pygame.draw.circle(self.screen, GREEN, dot, 4)
            self.draw_text(f"{value[0]:+.2f} {value[1]:+.2f}", (x + 35, y))
        elif isinstance(value, float):
            pygame.draw.rect(self.screen, GRAY, (x, y, 100, 16))
            pygame.draw.rect(self.screen, GREEN, (x, y, (value + 1) * 50, 16))
        else:
            pygame.draw.rect(self.screen, GREEN if value else GRAY, (x, y, 26, 16))


def check(episode: Episode) -> list[str]:
    """
    Prints a summary of an episode and returns its problems.
    """
    frames, problems = episode.frames, []
    if not episode.start:
        problems.append("missing start line")
    if not frames:
        return problems + ["no frames"]

    for frame in frames:
        try:
            with Image.open(episode.path / frame["file"]) as image:
                image.load()
        except OSError as error:
            problems.append(f"{frame['file']}: {error}")

    files = {f"frames/{file.name}" for file in (episode.path / "frames").iterdir()}
    if extra := files - {frame["file"] for frame in frames}:
        problems.append(f"{len(extra)} images without an entry")
    if not episode.stop:
        problems.append("missing stop line (the recorder crashed)")
    elif episode.stop["frames"] != len(frames):
        problems.append(
            f"stop line says {episode.stop['frames']} frames, found {len(frames)}"
        )

    steps = [b["t"] - a["t"] for a, b in zip(frames, frames[1:])]
    if any(step <= 0 for step in steps):
        problems.append("timestamps do not increase")
    duration = frames[-1]["t"] - frames[0]["t"]
    fps = len(steps) / duration if duration else 0
    gaps = sum(step > 1.5 / episode.start.get("fps", 15) for step in steps)
    print(f"{len(frames)} frames, {duration:.1f}s, {fps:.2f} fps, {gaps} gaps")
    print(
        f"{len(episode.inputs)} input changes, stop: {episode.stop and episode.stop['reason']}"
    )
    return problems


def main():
    args = [arg for arg in sys.argv[1:] if arg != "--check"]
    path = Path(args[0]) if args else max(EPISODES_DIR.glob("*/"), default=None)
    if path is None:
        sys.exit("No episodes found")
    episode = Episode.load(path)

    if "--check" in sys.argv:
        problems = check(episode)
        print("\n".join(problems) or "No problems found")
        sys.exit(bool(problems))
    if not episode.frames:
        sys.exit("This episode has no frames")
    Viewer(episode).run()


if __name__ == "__main__":
    main()
