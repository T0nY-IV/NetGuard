from concurrent.futures import CancelledError, Future, ThreadPoolExecutor
from threading import Event
from typing import Callable, Iterable


class ScanScheduler:
    def __init__(self, max_workers: int = 32):
        self.cancel_event = Event()
        self.executor = ThreadPoolExecutor(
            max_workers=max(1, min(max_workers, 64)),
            thread_name_prefix="netguard-scan",
        )

    def submit(self, function: Callable, *args) -> Future:
        if self.cancel_event.is_set():
            raise CancelledError()
        return self.executor.submit(function, *args)

    def submit_many(self, items: Iterable, function: Callable) -> list:
        futures = []
        for item in items:
            if self.cancel_event.is_set():
                break
            futures.append(self.submit(function, item))
        return futures

    def cancel(self) -> None:
        self.cancel_event.set()
        self.executor.shutdown(wait=False, cancel_futures=True)
