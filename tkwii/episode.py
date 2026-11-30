import json
from pathlib import Path
from threading import RLock
from typing import Optional
from PIL import Image

EPISODES_DIR = Path(__file__).parent.parent / "data" / "episodes"


class Episode:
    """
    One recording, stored as a folder of frames and an out.jsonl file.

    An "episode" is the standard imitation learning term for one recorded, continuous
    run of observations (frames) and actions (controller inputs). Timestamps are
    recorded as seconds since the start of the episode.
    """

    def __init__(self, path: Path):
        self.path = path
        self.start: dict = {}
        self.frames: list[dict] = []
        self.inputs: list[dict] = []
        self.stop: Optional[dict] = None  # Stays None if the recorder crashes
        self.pending: list[dict] = []
        self.lock = RLock()

    @classmethod
    def create(cls, path: Path, **info) -> "Episode":
        """
        Starts a new episode on disk.
        """
        episode = cls(path)
        (path / "frames").mkdir(parents=True)
        episode.file = open(path / "out.jsonl", "w")
        episode.start = episode.write("start", **info)
        episode.flush()
        return episode

    @classmethod
    def load(cls, path: Path) -> "Episode":
        """
        Reads an episode from disk, ignoring a last line cut off by a crash.
        """
        episode = cls(path)
        lines = (path / "out.jsonl").read_text().split("\n")
        # Every complete line ends with a newline, so the last item is empty or cut off
        for entry in map(json.loads, lines[:-1]):
            if entry["type"] == "frame":
                episode.frames.append(entry)
            elif entry["type"] == "input":
                episode.inputs.append(entry)
            elif entry["type"] == "start":
                episode.start = entry
            elif entry["type"] == "stop":
                episode.stop = entry
        episode.frames.sort(key=lambda frame: frame["t"])
        episode.inputs.sort(key=lambda input: input["t"])
        return episode

    def write(self, type: str, **entry) -> dict:
        entry = {"type": type, **entry}
        with self.lock:
            self.file.write(json.dumps(entry) + "\n")
        return entry

    def flush(self):
        with self.lock:
            self.file.flush()

    def add_input(self, t: float, control: str, value):
        self.inputs.append(self.write("input", t=t, control=control, value=value))

    def add_frame(self, t: float, t_end: float, image: Image.Image, controller: dict):
        """
        Saves a frame, but holds its entry until `commit_frames` confirms that it is
        good.
        """
        with self.lock:
            file = f"frames/{len(self.frames) + len(self.pending):06}.jpg"
        image.save(self.path / file, quality=90)
        with self.lock:
            self.pending.append(
                {"t": t, "t_end": t_end, "file": file, "controller": controller}
            )

    def commit_frames(self, t: float):
        """
        Keeps the held frames that were captured by the given time.
        """
        with self.lock:
            while self.pending and self.pending[0]["t_end"] <= t:
                self.frames.append(self.write("frame", **self.pending.pop(0)))

    def close(self, t: float, reason: str, skipped: int):
        """
        Ends the episode and deletes any frames that were never committed.
        """
        with self.lock:
            for frame in self.pending:
                (self.path / frame["file"]).unlink(missing_ok=True)
            self.pending.clear()
            self.stop = self.write(
                "stop", t=t, reason=reason, frames=len(self.frames), skipped=skipped
            )
            self.file.close()
