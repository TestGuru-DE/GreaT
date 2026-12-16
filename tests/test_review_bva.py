"""Code-Review 2.4.1: Grenzwertanalyse (Nachkommastellen, halboffene Bereiche, Stringlängen)."""
import pytest

from combinatorics.boundary_value import (
    BVAError,
    BVARange,
    TypedRange,
    generate_bva_strlen,
    generate_bva_values,
    generate_multi_range_bva,
    generate_multi_range_bva_strlen,
)


# --- Viele Nachkommastellen: keine E-Notation, richtiges Epsilon ------------

def test_seven_decimals_use_fine_epsilon_and_plain_notation():
    assert generate_bva_values("0", "0.0000001") == [
        "-0.0000001", "0", "0.0000001", "0.0000002",
    ]


def test_ten_decimals_plain_notation():
    values = generate_bva_values("1", "1.0000000001")
    assert values == ["0.9999999999", "1", "1.0000000001", "1.0000000002"]
    assert not any("E" in v or "e" in v for v in values)


def test_exponent_input_is_treated_as_integer():
    # "1e2" ist 100 ohne Nachkommastellen: Schrittweite 1
    assert generate_bva_values("1e2", "102") == ["99", "100", "102", "103"]


def test_multi_range_seven_decimals_plain_notation():
    result = generate_multi_range_bva([BVARange("0", "0.0000001", True)], 2)
    assert [r.value for r in result] == ["-0.0000001", "0", "0.0000001", "0.0000002"]


# --- Halboffene Bereiche: Außenpunkt vorhanden, Einstufung nach Lage --------

def _value_map(ranges, points):
    return {r.value: r.is_error for r in generate_multi_range_bva(ranges, points)}


@pytest.mark.parametrize("points,expected", [
    (2, {"100": False, "101": True}),
    (3, {"99": False, "100": False, "101": True}),
    (4, {"99": False, "100": False, "101": True, "102": True}),
])
def test_only_max_contains_outer_point(points, expected):
    assert _value_map([BVARange("", "100", True)], points) == expected


@pytest.mark.parametrize("points,expected", [
    (2, {"9": True, "10": False}),
    (3, {"9": True, "10": False, "11": False}),
    (4, {"8": True, "9": True, "10": False, "11": False}),
])
def test_only_min_contains_outer_point(points, expected):
    assert _value_map([BVARange("10", "", True)], points) == expected


def test_half_open_not_allowed_range_next_to_allowed():
    ranges = [BVARange("", "-1", False), BVARange("0", "100", True)]
    assert _value_map(ranges, 2) == {"-1": True, "0": False, "100": False, "101": True}


# --- Stringlängen: nur ASCII-Ziffern ----------------------------------------

@pytest.mark.parametrize("raw", ["²", "1²", "٣"])
def test_strlen_rejects_non_ascii_digits(raw):
    with pytest.raises(BVAError):
        generate_multi_range_bva_strlen([TypedRange("0", raw)], 2)


def test_generate_bva_strlen_rejects_non_numeric_min():
    with pytest.raises(BVAError):
        generate_bva_strlen("²", 5)
