import socket
import errno
import time
from concurrent.futures import as_completed
from datetime import datetime
from threading import Event

from scanners.scan_models import PortResult
from scanners.service_detection import identify_service


def check_tcp_port(target: str, port: int, timeout: float = 1.0) -> PortResult:
    started = time.perf_counter()
    service, confidence = identify_service(port)
    family = socket.AF_INET6 if ":" in target else socket.AF_INET
    sock = None
    try:
        sock = socket.socket(family, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        code = sock.connect_ex((target, port))
        if code == 0:
            response_time = (time.perf_counter() - started) * 1000
            return PortResult(
                target_ip=target,
                port_number=port,
                state="Open",
                service_name=service,
                service_confidence=confidence,
                response_time_ms=round(response_time, 2),
                checked_at=datetime.now(),
            )
        if code in (errno.ECONNREFUSED, 10061):
            state = "Closed"
        elif code in (10035, 10036, 10037) and target in ("127.0.0.1", "::1"):
            state = "Closed"
        elif code in (errno.ETIMEDOUT, 10060):
            state = "Filtered"
        elif code == 0:
            state = "Open"
        else:
            state = "Error"
    except socket.timeout:
        state = "Filtered"
    except OSError:
        state = "Error"
    finally:
        if sock is not None:
            sock.close()
    response_time = (time.perf_counter() - started) * 1000
    return PortResult(
        target_ip=target,
        port_number=port,
        state=state,
        service_name=service,
        service_confidence=confidence,
        response_time_ms=round(response_time, 2),
        checked_at=datetime.now(),
    )


def scan_tcp_ports(
    targets: list,
    ports: list,
    timeout: float = 1.0,
    max_workers: int = 32,
    cancel_event: Event | None = None,
    progress_callback=None,
) -> list:
    import concurrent.futures

    if cancel_event is None:
        cancel_event = Event()
    executor = concurrent.futures.ThreadPoolExecutor(
        max_workers=max(1, min(max_workers, 64)),
        thread_name_prefix="netguard-port",
    )
    futures = {}
    for target in targets:
        for port in ports:
            if cancel_event.is_set():
                break
            futures[executor.submit(check_tcp_port, target, port, timeout)] = (target, port)
        if cancel_event.is_set():
            break

    results = []
    checked = 0
    total = len(futures)
    try:
        for future in as_completed(futures):
            if cancel_event.is_set():
                break
            try:
                result = future.result()
            except Exception:
                target, port = futures[future]
                result = PortResult(target_ip=target, port_number=port, state="Error")
            results.append(result)
            checked += 1
            if progress_callback:
                progress_callback({
                    "stage": "Scanning TCP ports",
                    "ports_checked": checked,
                    "ports_total": total,
                    "open_ports": sum(1 for item in results if item.state == "Open"),
                })
    finally:
        executor.shutdown(wait=True, cancel_futures=True)
    return results
