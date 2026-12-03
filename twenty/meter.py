"""Records every model call (time and tokens). Provided by the course; extended
with a failure counter so the report can show when the AI fell back to scripted lines."""
import threading
from dataclasses import dataclass


@dataclass(frozen=True)
class Call:
    seconds: float
    input_tokens: int
    output_tokens: int


class Meter:
    def __init__(self):
        self.calls: list[Call] = []
        self.failures = 0
        self.lock = threading.Lock()

    def record(self, seconds: float, input_tokens: int, output_tokens: int) -> None:
        with self.lock:
            self.calls.append(Call(seconds, input_tokens, output_tokens))

    def fail(self) -> None:
        with self.lock:
            self.failures += 1


meter = Meter()
