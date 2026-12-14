import pytest

from wifi_security.rsn_parser import RSNParseError, parse_rsn_ie


def build_rsn(mfpc=False, mfpr=False, include_caps=True, pmkid_count=None, group_mgmt=None):
    body = bytearray()
    body += b"\x01\x00"
    body += b"\x00\x0f\xac\x04"
    body += b"\x01\x00"
    body += b"\x00\x0f\xac\x04"
    body += b"\x01\x00"
    body += b"\x00\x0f\xac\x02"
    if include_caps:
        capabilities = (0x0080 if mfpc else 0) | (0x0040 if mfpr else 0)
        body += capabilities.to_bytes(2, "little")
    if pmkid_count is not None:
        body += pmkid_count.to_bytes(2, "little")
        body += b"\x00" * (16 * pmkid_count)
    if group_mgmt is not None:
        body += bytes.fromhex(group_mgmt)
    return bytes([0x30, len(body)]) + body


def test_valid_rsn_optional_mfpc_mfpr():
    parsed = parse_rsn_ie(build_rsn(mfpc=True, mfpr=False))
    assert parsed.mfpc is True
    assert parsed.mfpr is False
    assert parsed.group_cipher == "CCMP"
    assert parsed.pairwise_ciphers == ["CCMP"]
    assert parsed.akm_suites == ["PSK"]


def test_invalid_element_id():
    data = bytearray(build_rsn())
    data[0] = 0xDD
    with pytest.raises(RSNParseError):
        parse_rsn_ie(bytes(data))


def test_invalid_declared_length():
    data = build_rsn()
    data = data[:-1]
    with pytest.raises(RSNParseError):
        parse_rsn_ie(data)


def test_truncated_element():
    with pytest.raises(RSNParseError):
        parse_rsn_ie(b"\x30\x20\x01")


def test_missing_rsn_capabilities():
    parsed = parse_rsn_ie(build_rsn(include_caps=False))
    assert parsed.mfpc is None
    assert parsed.mfpr is None


def test_optional_pmkid_and_group_mgmt():
    parsed = parse_rsn_ie(build_rsn(pmkid_count=1, group_mgmt="000fac06"))
    assert parsed.pmkid_count == 1
    assert parsed.group_mgmt_cipher == "BIP"


def test_malformed_pmkid():
    data = build_rsn(pmkid_count=1)
    with pytest.raises(RSNParseError):
        parse_rsn_ie(data[:-1])


def test_invalid_pairwise_count():
    data = bytearray(build_rsn())
    pairwise_offset = 8
    data[pairwise_offset:pairwise_offset + 2] = b"\x00\x00"
    data[1] = len(data) - 2
    with pytest.raises(RSNParseError):
        parse_rsn_ie(bytes(data))
