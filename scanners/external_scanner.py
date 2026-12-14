import socket
import ssl
import urllib.error
import urllib.request
from datetime import datetime
from typing import Optional


def resolve_target(target: str) -> list:
    addresses = set()
    try:
        for item in socket.getaddrinfo(target, None, socket.AF_UNSPEC, socket.SOCK_STREAM):
            address = item[4][0].split("%")[0]
            addresses.add(address)
    except socket.gaierror as exc:
        raise ValueError(f"DNS resolution failed: {exc}") from exc
    return sorted(addresses)


def analyze_http(target: str, port: int = 80, timeout: float = 3.0) -> dict:
    scheme = "https" if port in (443, 8443) else "http"
    url = f"{scheme}://{target}:{port}/"
    request = urllib.request.Request(url, headers={"User-Agent": "NetGuard/0.1"}, method="GET")
    context = ssl.create_default_context() if scheme == "https" else None
    try:
        with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
            headers = dict(response.headers.items())
            return {
                "url": url,
                "status": response.status,
                "server": headers.get("Server"),
                "redirected": response.geturl() != url,
                "final_url": response.geturl(),
                "headers": headers,
            }
    except ssl.SSLCertVerificationError as exc:
        return {"url": url, "error": f"TLS certificate verification failed: {exc.reason}"}
    except (urllib.error.URLError, TimeoutError, socket.timeout, OSError) as exc:
        return {"url": url, "error": str(exc)}


def inspect_tls_certificate(target: str, port: int = 443, timeout: float = 3.0) -> dict:
    context = ssl.create_default_context()
    try:
        with socket.create_connection((target, port), timeout=timeout) as raw_socket:
            with context.wrap_socket(raw_socket, server_hostname=target) as tls_socket:
                certificate = tls_socket.getpeercert()
                cipher = tls_socket.cipher()
                return {
                    "verified": True,
                    "certificate": certificate,
                    "subject": certificate.get("subject"),
                    "issuer": certificate.get("issuer"),
                    "not_after": certificate.get("notAfter"),
                    "subject_alt_names": certificate.get("subjectAltName", []),
                    "cipher": cipher,
                }
    except ssl.SSLCertVerificationError as exc:
        return {"verified": False, "error": f"Certificate verification failed: {exc.reason}"}
    except (ssl.SSLError, TimeoutError, socket.timeout, OSError) as exc:
        return {"verified": False, "error": str(exc)}
