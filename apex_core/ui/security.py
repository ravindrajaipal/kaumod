"""Request validation helpers for the local-only KAUMOD UI."""
import ipaddress
from urllib.parse import urlsplit


def is_loopback_client(address):
    """Accept literal loopback IPs only; reject hostnames and malformed values."""
    try:
        return ipaddress.ip_address(address).is_loopback
    except (TypeError, ValueError):
        return False


def is_valid_local_request_host(host_header, origin, expected_port):
    """Block Host-header/DNS-rebinding tricks and cross-origin browser requests."""
    if not isinstance(host_header, str) or not host_header:
        return False
    try:
        host = urlsplit("//" + host_header)
        if host.username is not None or host.password is not None:
            return False
        if host.path or host.query or host.fragment:
            return False
        if host.hostname not in ("127.0.0.1", "localhost"):
            return False
        if host.port != expected_port:
            return False
        if origin:
            parsed_origin = urlsplit(origin)
            if parsed_origin.scheme not in ("http", "https"):
                return False
            if parsed_origin.username is not None or parsed_origin.password is not None:
                return False
            if parsed_origin.hostname not in ("127.0.0.1", "localhost"):
                return False
            if parsed_origin.port != expected_port:
                return False
            if parsed_origin.netloc.lower() != host_header.lower():
                return False
        return True
    except (TypeError, ValueError):
        return False
