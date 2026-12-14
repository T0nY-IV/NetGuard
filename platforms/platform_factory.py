import logging
import os
import sys

from platforms.windows_network import WindowsNetworkProvider

logger = logging.getLogger("NetGuard")


def get_network_provider():
    if sys.platform == "android" or "ANDROID_ARGUMENT" in os.environ:
        from platforms.android_network import AndroidNetworkProvider
        logger.info("Using Android network provider (sys.platform=%s)", sys.platform)
        return AndroidNetworkProvider()
    if sys.platform.startswith("win"):
        return WindowsNetworkProvider()
    return WindowsNetworkProvider()
