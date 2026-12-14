import pytest

from core.target_validator import validate_cidr, validate_ports, validate_target


@pytest.mark.parametrize("target", ["192.168.1.10", "2001:4860:4860::8888"])
def test_validate_ip_targets(target):
    kind, value = validate_target(target)
    assert kind == "ip"
    assert value == target


def test_validate_domain():
    kind, value = validate_target("example.com")
    assert kind == "domain"
    assert value == "example.com"


def test_reject_invalid_target():
    with pytest.raises(ValueError):
        validate_target("bad target")


def test_validate_ports_and_reject_range():
    assert validate_ports("22,80,443") == [22, 80, 443]
    with pytest.raises(ValueError):
        validate_ports("0")
    with pytest.raises(ValueError):
        validate_ports("65536")


def test_cidr_size_limit():
    with pytest.raises(ValueError):
        validate_cidr("10.0.0.0/16")
    network = validate_cidr("10.0.0.0/24")
    assert str(network) == "10.0.0.0/24"
