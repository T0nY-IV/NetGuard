import pytest

from wifi_security.pmf_analyzer import analyze_pmf


@pytest.mark.parametrize(
    ("mfpc", "mfpr", "expected"),
    [
        (False, False, "PMF Disabled"),
        (True, False, "PMF Optional"),
        (True, True, "PMF Required"),
        (False, True, "Inconsistent Configuration"),
        (None, None, "Insufficient Information"),
    ],
)
def test_pmf_combinations(mfpc, mfpr, expected):
    result = analyze_pmf(mfpc, mfpr, "Synthetic RSN element")
    assert result.status == expected
