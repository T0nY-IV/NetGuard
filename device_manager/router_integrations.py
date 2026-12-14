from abc import ABC, abstractmethod
from typing import Any, Dict, List


class RouterIntegration(ABC):
    @abstractmethod
    def authenticate(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def get_router_info(self) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def get_connected_devices(self) -> List[dict]:
        raise NotImplementedError

    @abstractmethod
    def get_supported_actions(self) -> List[str]:
        raise NotImplementedError
