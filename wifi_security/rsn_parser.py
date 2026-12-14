import struct

from wifi_security.rsn_models import RSNParseResult


CIPHER_SUITE_TYPES = {
    0: "Use group cipher",
    1: "WEP-40",
    2: "TKIP",
    4: "CCMP",
    5: "WEP-104",
    6: "BIP",
    8: "GCMP-128",
    9: "GCMP-256",
    10: "CCMP-256",
    11: "BIP-GMAC-128",
    12: "BIP-GMAC-256",
    13: "BIP-CMAC-256",
}

AKM_TYPES = {
    0: "Reserved",
    1: "802.1X",
    2: "PSK",
    3: "FT-802.1X",
    4: "FT-PSK",
    5: "802.1X-SHA256",
    6: "PSK-SHA256",
    7: "TDLS",
    8: "SAE",
    9: "FT-SAE",
    11: "Suite-B-802.1X",
    12: "Suite-B-192",
    13: "FT-802.1X-SHA384",
    14: "FILS-SHA256",
    15: "FILS-SHA384",
    16: "FT-FILS-SHA256",
    17: "FT-FILS-SHA384",
    18: "OWE",
}


class RSNParseError(ValueError):
    pass


def _suite_name(data: bytes, mapping: dict) -> str:
    if len(data) != 4:
        raise RSNParseError("Cipher suite has invalid length.")
    suite_type = data[-1]
    if data[:3] not in (b"\x00\x0f\xac", b"\x50\x6f\x9a"):
        return f"Vendor suite 0x{data.hex()}"
    return mapping.get(suite_type, f"Unknown suite type {suite_type}")


def parse_rsn_ie(data: bytes) -> RSNParseResult:
    if not isinstance(data, (bytes, bytearray)):
        raise RSNParseError("RSN information element must be bytes.")
    data = bytes(data)
    if len(data) < 2:
        raise RSNParseError("RSN information element is truncated.")
    element_id = data[0]
    length = data[1]
    if element_id != 0x30:
        raise RSNParseError("Element ID is not RSN (0x30).")
    if len(data) != length + 2:
        raise RSNParseError("RSN element length does not match the supplied bytes.")

    body = data[2:]
    offset = 0
    if len(body) < 2:
        raise RSNParseError("Truncated RSN version.")
    version = struct.unpack_from("<H", body, offset)[0]
    offset += 2
    if len(body) - offset < 4:
        raise RSNParseError("Truncated group cipher suite.")
    group_cipher = _suite_name(body[offset:offset + 4], CIPHER_SUITE_TYPES)
    offset += 4

    if len(body) - offset < 2:
        raise RSNParseError("Missing pairwise cipher suite count.")
    pairwise_count = struct.unpack_from("<H", body, offset)[0]
    offset += 2
    if pairwise_count < 1:
        raise RSNParseError("Pairwise cipher suite count is invalid.")
    if len(body) - offset < pairwise_count * 4:
        raise RSNParseError("Truncated pairwise cipher suites.")
    pairwise = []
    for _ in range(pairwise_count):
        pairwise.append(_suite_name(body[offset:offset + 4], CIPHER_SUITE_TYPES))
        offset += 4

    if len(body) - offset < 2:
        raise RSNParseError("Missing authentication suite count.")
    akm_count = struct.unpack_from("<H", body, offset)[0]
    offset += 2
    if akm_count < 1:
        raise RSNParseError("Authentication and key management suite count is invalid.")
    if len(body) - offset < akm_count * 4:
        raise RSNParseError("Truncated authentication and key management suites.")
    akm = []
    for _ in range(akm_count):
        akm.append(_suite_name(body[offset:offset + 4], AKM_TYPES))
        offset += 4

    mfpc = None
    mfpr = None
    pmkid_count = None
    group_mgmt_cipher = None

    if len(body) - offset >= 2:
        capabilities = struct.unpack_from("<H", body, offset)[0]
        mfpc = bool(capabilities & 0x0080)
        mfpr = bool(capabilities & 0x0040)
        offset += 2

    if len(body) - offset >= 2:
        pmkid_count = struct.unpack_from("<H", body, offset)[0]
        offset += 2
        if pmkid_count > 0:
            if len(body) - offset < pmkid_count * 16:
                raise RSNParseError("Malformed or truncated PMKID data.")
            offset += pmkid_count * 16

    if len(body) - offset >= 4:
        group_mgmt_cipher = _suite_name(body[offset:offset + 4], CIPHER_SUITE_TYPES)
        offset += 4

    if offset != len(body):
        raise RSNParseError("RSN element contains malformed trailing data.")

    return RSNParseResult(
        element_id=element_id,
        length=length,
        version=version,
        group_cipher=group_cipher,
        pairwise_ciphers=pairwise,
        akm_suites=akm,
        mfpc=mfpc,
        mfpr=mfpr,
        pmkid_count=pmkid_count,
        group_mgmt_cipher=group_mgmt_cipher,
    )
