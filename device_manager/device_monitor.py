import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from device_manager.device_history import DeviceHistory
from device_manager.device_repository import DeviceRepository
from scanners.port_scanner import check_tcp_port
from device_manager.device_notifications import DeviceNotificationManager


class DeviceMonitor:
    def __init__(self, connection, failure_threshold: int = 2):
        self.repository = DeviceRepository(connection)
        self.history = DeviceHistory(connection)
        self.failure_threshold = max(1, failure_threshold)
        self._failures = {}
        self._successes = {}
        self.cancel_event = threading.Event()
        self.thread = None
        self.notifications = DeviceNotificationManager()

    def check_device(self, device: dict) -> str:
        ports = (80, 443, 22, 3389, 445, 8080)
        started = time.perf_counter()
        status = "Offline"
        response_time = None
        for port in ports:
            result = check_tcp_port(device["ip_address"], port, timeout=0.5)
            if result.state == "Open":
                status = "Online"
                response_time = result.response_time_ms
                break
        else:
            response_time = (time.perf_counter() - started) * 1000

        device_id = device["id"]
        if status == "Online":
            self._failures[device_id] = 0
            self._successes[device_id] = self._successes.get(device_id, 0) + 1
        else:
            self._successes[device_id] = 0
            self._failures[device_id] = self._failures.get(device_id, 0) + 1

        stable_status = device.get("availability_status") or "Unknown"
        if self._successes.get(device_id, 0) >= 1:
            stable_status = "Online"
        elif self._failures.get(device_id, 0) >= self.failure_threshold:
            stable_status = "Offline"
        else:
            stable_status = "Unknown"

        old_status = device.get("availability_status") or "Unknown"
        if stable_status != old_status:
            self.repository.set_availability(device_id, stable_status)
            self.history.record(
                device_id,
                "Availability changed",
                "Availability was updated after repeated conservative observations.",
                old_status,
                stable_status,
            )
            if device.get("trust_status") == "Trusted" and stable_status == "Offline":
                self.notifications.notify_once(
                    f"trusted-offline:{device_id}",
                    "Trusted device unavailable",
                    "A previously trusted device is no longer responding.",
                )
            if old_status == "Offline" and stable_status == "Online":
                self.notifications.notify_once(
                    f"device-online:{device_id}",
                    "Device available again",
                    "A previously offline device is responding.",
                )
        self.repository.record_monitoring(
            device_id,
            status,
            response_time,
        )
        return stable_status

    def refresh_all(self) -> list:
        devices = self.repository.get_all()
        results = []
        executor = ThreadPoolExecutor(max_workers=16, thread_name_prefix="netguard-monitor")
        futures = {
            executor.submit(self.check_device, device): device["id"]
            for device in devices
            if not self.cancel_event.is_set()
        }
        try:
            for future in as_completed(futures):
                if self.cancel_event.is_set():
                    break
                try:
                    results.append((futures[future], future.result()))
                except Exception:
                    results.append((futures[future], "Unknown"))
        finally:
            executor.shutdown(wait=True, cancel_futures=True)
        return results

    def start(self, interval_seconds: int = 300) -> None:
        if self.thread and self.thread.is_alive():
            return
        self.cancel_event.clear()

        def run():
            while not self.cancel_event.is_set():
                self.refresh_all()
                self.cancel_event.wait(max(30, interval_seconds))
        self.thread = threading.Thread(target=run, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self.cancel_event.set()
