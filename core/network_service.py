from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Optional

from core.network_models import NetworkInfo
from platforms.platform_factory import get_network_provider


class NetworkService:
    def __init__(self, provider=None):
        self.provider = provider or get_network_provider()
        self._latest: Optional[NetworkInfo] = None
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="netguard-network")

    def collect(self) -> NetworkInfo:
        self._latest = self.provider.collect()
        return self._latest

    def collect_async(self, callback: Callable[[NetworkInfo], None]) -> None:
        future = self._executor.submit(self.collect)
        future.add_done_callback(
            lambda completed: callback(completed.result())
            if completed.exception() is None
            else callback(NetworkInfo())
        )

    @property
    def latest(self) -> Optional[NetworkInfo]:
        return self._latest
