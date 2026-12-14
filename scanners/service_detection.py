SERVICE_MAP = {
    21: "FTP",
    22: "SSH",
    23: "Telnet",
    25: "SMTP",
    53: "DNS",
    80: "HTTP",
    110: "POP3",
    143: "IMAP",
    443: "HTTPS",
    445: "SMB",
    1433: "MS SQL",
    1521: "Oracle Database",
    3306: "MySQL",
    3389: "RDP",
    5432: "PostgreSQL",
    5900: "VNC",
    6379: "Redis",
    8080: "HTTP alternative",
    8443: "HTTPS alternative",
    27017: "MongoDB",
}


def identify_service(port: int) -> tuple:
    return SERVICE_MAP.get(port, "Unknown"), "Guess"


def is_http_service(port: int) -> bool:
    return port in (80, 8080, 8000, 8888)


def is_https_service(port: int) -> bool:
    return port in (443, 8443)
