import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from scanners.port_scanner import check_tcp_port, scan_tcp_ports


def test_local_tcp_server_is_open():
    server = HTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        result = check_tcp_port("127.0.0.1", port, timeout=1)
        assert result.state == "Open"
    finally:
        server.shutdown()
        thread.join(timeout=2)


def test_closed_local_tcp_port():
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    port = listener.getsockname()[1]
    listener.close()
    result = check_tcp_port("127.0.0.1", port, timeout=0.5)
    assert result.state == "Closed"


def test_scan_tcp_ports_can_cancel():
    cancel = __import__("threading").Event()
    cancel.set()
    results = scan_tcp_ports(["127.0.0.1"], [80, 443], cancel_event=cancel)
    assert results == []
