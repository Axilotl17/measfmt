import sys
from decimal import Decimal

import pytest

import measfmt
from measfmt import fm, format_measurement

PREFIXES = {
    -30: "q", -27: "r", -24: "y", -21: "z", -18: "a", -15: "f", -12: "p",
    -9: "n", -6: "µ", -3: "m", 0: "", 3: "k", 6: "M", 9: "G", 12: "T",
    15: "P", 18: "E", 21: "Z", 24: "Y", 27: "R", 30: "Q",
}  # fmt: skip


# --------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------


class TestPublicApi:
    def test_fm_is_format_measurement(self):
        assert fm is format_measurement

    def test_both_names_behave_identically(self):
        args = ("x", 1234.5, 0.5, "m")
        assert fm(*args) == format_measurement(*args)

    def test_dunder_all(self):
        assert set(measfmt.__all__) == {"fm", "format_measurement"}

    def test_version_is_a_string(self):
        assert isinstance(measfmt.__version__, str)

    def test_uncertainty_keyword_name(self):
        assert fm("x", 1.5, uncertainty=0.1, units="m") == "x = (1.5 ± 0.1) m"


# --------------------------------------------------------------------------
# Optional uncertainty
# --------------------------------------------------------------------------


class TestOptionalUncertainty:
    def test_default_is_none(self):
        pi = 3.14159265358979
        assert fm("Pi", pi, None) == fm("Pi", pi) == "Pi = 3.14159265358979"

    @pytest.mark.parametrize(
        ("value", "units", "expected"),
        [
            (1.5, "", "x = 1.5"),
            (1.5, "m", "x = 1.5 m"),
            (1234.5, "m", "x = 1.2345 km"),
            (0.0012, "m", "x = 1.2 mm"),
            (1234, "kg", "x = 1.234 × 10^3 kg"),
            (12, "widgets", "x = 12 widgets"),
            (-1234.5, "m", "x = -1.2345 km"),
            (0, "m", "x = 0 m"),
            (-0.0, "m", "x = 0 m"),
            (1e-33, "m", "x = 1 × 10^-33 m"),
        ],
    )
    def test_real_values(self, value, units, expected):
        assert fm("x", value, None, units) == expected
        assert fm("x", value, units=units) == expected

    def test_no_parentheses_and_no_plus_minus(self):
        result = fm("x", 1.5, None, "m")
        assert "(" not in result
        assert "±" not in result

    def test_no_trailing_whitespace(self):
        assert fm("x", 12) == "x = 12"
        assert not fm("x", 12, None, "").endswith(" ")

    def test_value_is_not_rounded(self):
        assert fm("x", 1.23456789012345, None, "m") == "x = 1.23456789012345 m"

    def test_scientific(self):
        assert fm("x", 1234, None, "m", scientific=True) == "x = 1.234 × 10^3 m"
        assert fm("x", 5, None, scientific=True) == "x = 5 × 10^0"
        assert fm("x", 0, None, scientific=True) == "x = 0 × 10^0"

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            (float("inf"), "x = Infinity m"),
            (float("-inf"), "x = -Infinity m"),
            (float("nan"), "x = NaN m"),
        ],
    )
    def test_nonfinite(self, value, expected):
        assert fm("x", value, None, "m") == expected

    def test_float_and_int_trailing_zeros_are_not_shown(self):
        assert fm("x", 1500, None, "m") == "x = 1.5 km"
        assert fm("x", 1200.0, None, "m") == "x = 1.2 km"

    def test_decimal_input_keeps_all_digits(self):
        assert fm("x", Decimal("0.001200"), None, "m") == "x = 1.200 mm"
        assert fm("x", Decimal("1500"), None, "m") == "x = 1.500 km"

    # Complex numbers

    def test_complex_without_units_is_not_parenthesized(self):
        assert fm("z", 1 + 2j) == fm("z", 1 + 2j, None) == "z = 1 + 2j"

    def test_complex_with_units_is_parenthesized(self):
        assert fm("z", 1 + 2j, None, "m") == "z = (1 + 2j) m"

    def test_complex_shares_a_scale(self):
        assert fm("z", complex(1200, -3500), None, "m") == "z = (1.2 - 3.5j) km"

    def test_complex_negative_real_and_imaginary(self):
        assert fm("z", complex(-1.5, -2.5)) == "z = -1.5 - 2.5j"

    def test_complex_zero_imaginary_sign(self):
        assert fm("z", complex(1, -0.0)) == "z = 1 + 0j"
        assert fm("z", complex(0, 0)) == "z = 0 + 0j"

    def test_complex_scientific(self):
        assert (
            fm("z", complex(1200, 3000), None, "m", scientific=True)
            == "z = (1.2 + 3j) × 10^3 m"
        )

    def test_complex_scientific_without_units(self):
        assert (
            fm("z", complex(1200, 3000), None, scientific=True)
            == "z = (1.2 + 3j) × 10^3"
        )

    def test_complex_nonfinite(self):
        assert fm("z", complex(float("nan"), 1)) == "z = NaN + 1j"

    def test_complex_unit_without_prefix(self):
        assert fm("z", complex(1234, 5), None, "kg") == "z = (1.234 + 0.005j) × 10^3 kg"


# --------------------------------------------------------------------------
# Zero uncertainty
# --------------------------------------------------------------------------


class TestZeroUncertainty:
    """A zero uncertainty is valid and means the value is exact."""

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            (1.5, "x = (1.5 ± 0) m"),
            (-1.5, "x = (-1.5 ± 0) m"),
            (1234.5, "x = (1.2345 ± 0) km"),
            (0.0012, "x = (1.2 ± 0) mm"),
            (0, "x = (0 ± 0) m"),
            (-0.0, "x = (0 ± 0) m"),
        ],
    )
    def test_real(self, value, expected):
        assert fm("x", value, 0, "m") == expected

    def test_float_and_decimal_zero(self):
        assert fm("x", 1.5, 0.0, "m") == "x = (1.5 ± 0) m"
        assert fm("x", 1.5, -0.0, "m") == "x = (1.5 ± 0) m"
        assert fm("x", 1.5, Decimal("0"), "m") == "x = (1.5 ± 0) m"
        assert fm("x", 1.5, Decimal("0.000"), "m") == "x = (1.5 ± 0) m"

    def test_value_is_not_rounded(self):
        assert fm("x", 3.14159265358979, 0) == "x = (3.14159265358979 ± 0)"

    def test_scientific(self):
        assert fm("x", 0, 0, scientific=True) == "x = (0 ± 0) × 10^0"
        assert fm("x", 1234, 0, "m", scientific=True) == "x = (1.234 ± 0) × 10^3 m"

    def test_complex_zero_uncertainty(self):
        assert fm("z", 1 + 2j, 0, "m") == "z = ((1.0 ± 0) + (2.0 ± 0)j) m"
        assert fm("z", 1 + 2j, 0j, "m") == "z = ((1.0 ± 0) + (2.0 ± 0)j) m"

    def test_complex_partial_zero_uncertainty(self):
        assert (
            fm("z", 1 + 2j, complex(0.1, 0), "m") == "z = ((1.0 ± 0.1) + (2.0 ± 0)j) m"
        )
        assert (
            fm("z", 1 + 2j, complex(0, 0.1), "m") == "z = ((1.0 ± 0) + (2.0 ± 0.1)j) m"
        )

    def test_not_confused_with_missing_uncertainty(self):
        assert fm("x", 1.5, 0, "m") != fm("x", 1.5, None, "m")


# --------------------------------------------------------------------------
# Negative uncertainty
# --------------------------------------------------------------------------


class TestNegativeUncertainty:
    """Negative uncertainties are treated as their magnitude."""

    @pytest.mark.parametrize("uncertainty", [0.096, -0.096])
    def test_sign_is_ignored(self, uncertainty):
        assert fm("x", 1.234, uncertainty, "m") == "x = (1.2 ± 0.1) m"

    def test_negative_value_and_uncertainty(self):
        assert fm("x", -1234, -100, "m") == "x = (-1.2 ± 0.1) km"

    def test_negative_tiny_uncertainty(self):
        assert fm("x", 1.0, -1e-9, "m") == "x = (1.000000000 ± 0.000000001) m"

    def test_complex_negative_components(self):
        assert (
            fm("z", 1 + 2j, complex(-0.1, -0.2), "m")
            == "z = ((1.0 ± 0.1) + (2.0 ± 0.2)j) m"
        )

    def test_same_output_as_positive(self):
        for value in (0, 0.5, -12.34, 1e6, 1e-6, 1e30):
            assert fm("x", value, -0.07, "m") == fm("x", value, 0.07, "m")


# --------------------------------------------------------------------------
# Rounding
# --------------------------------------------------------------------------


class TestRounding:
    @pytest.mark.parametrize(
        ("value", "uncertainty", "expected"),
        [
            (1.234, 0.096, "x = (1.2 ± 0.1)"),
            (1.234, 0.0123, "x = (1.23 ± 0.01)"),
            (1.2345, 0.00349, "x = (1.234 ± 0.003)"),
            (12345, 123, "x = (1.23 ± 0.01) × 10^4"),
            (9.99, 0.1, "x = (10.0 ± 0.1)"),
            (0.96, 0.96, "x = (1 ± 1)"),
            (1.5, 0.94, "x = (1.5 ± 0.9)"),
            (1.5, 0.99, "x = (2 ± 1)"),
        ],
    )
    def test_one_significant_figure(self, value, uncertainty, expected):
        assert fm("x", value, uncertainty) == expected

    def test_half_even_ties_on_uncertainty(self):
        assert fm("x", 1.0, 0.25) == "x = (1.0 ± 0.2)"
        assert fm("x", 1.0, 0.35) == "x = (1.0 ± 0.4)"

    def test_half_even_ties_on_value(self):
        assert fm("x", 0.25, 0.1) == "x = (2 ± 1) × 10^-1"
        assert fm("x", 0.35, 0.1) == "x = (4 ± 1) × 10^-1"
        assert fm("x", 2.5, 1) == "x = (2 ± 1)"
        assert fm("x", 3.5, 1) == "x = (4 ± 1)"

    def test_uncertainty_rounding_carries_to_next_decade(self):
        assert fm("x", 100.0, 0.96) == "x = (100 ± 1)"
        assert fm("x", 100, 0.0999) == "x = (100.0 ± 0.1)"

    def test_value_rounding_carries_across_si_boundary(self):
        assert fm("x", 999.96, 0.1, "m") == "x = (1.0000 ± 0.0001) km"
        assert fm("x", 0.99996, 0.001, "m") == "x = (1.000 ± 0.001) m"

    def test_uncertainty_larger_than_value(self):
        assert fm("x", 0.1, 100, "m") == "x = (0 ± 100000) mm"
        assert fm("x", 1, 500, "m") == "x = (0 ± 500) m"

    def test_zero_value_nonzero_uncertainty(self):
        assert fm("x", 0, 0.002, "m") == "x = (0 ± 2) mm"

    def test_very_small_uncertainty_relative_to_value(self):
        assert (
            fm("x", 1.0, 1e-12, "m")
            == "x = (1.000000000000 ± 0.000000000001) m"
        )

    def test_value_much_larger_than_uncertainty_keeps_digits(self):
        assert fm("x", 123456789.0, 1.0) == "x = (1.23456789 ± 0.00000001) × 10^8"


# --------------------------------------------------------------------------
# SI prefixes and boundaries
# --------------------------------------------------------------------------


class TestSiPrefixes:
    @pytest.mark.parametrize(("power", "prefix"), sorted(PREFIXES.items()))
    def test_every_prefix_at_its_lower_boundary(self, power, prefix):
        # Exactly 10**power is the first value to use this prefix.
        value = float(f"1e{power}")
        uncertainty = float(f"1e{power - 1}")
        assert fm("x", value, uncertainty, "m") == f"x = (1.0 ± 0.1) {prefix}m"

    @pytest.mark.parametrize(("power", "prefix"), sorted(PREFIXES.items()))
    def test_every_prefix_scales_mid_range(self, power, prefix):
        value = float(f"5e{power}")
        uncertainty = float(f"1e{power - 1}")
        assert fm("x", value, uncertainty, "m") == f"x = (5.0 ± 0.1) {prefix}m"

    @pytest.mark.parametrize(("power", "prefix"), sorted(PREFIXES.items())[1:])
    def test_just_below_a_boundary_uses_previous_prefix(self, power, prefix):
        below = PREFIXES[power - 3]
        value = float(f"9.99e{power - 1}")
        uncertainty = float(f"1e{power - 3}")
        # 9.99 * 10**(power-1) = 999 * 10**(power-3) -> expressed in the lower prefix
        assert fm("x", value, uncertainty, "m") == f"x = (999 ± 1) {below}m"

    def test_documented_boundaries(self):
        assert fm("x", 999, 1, "m") == "x = (999 ± 1) m"
        assert fm("x", 1000, 100, "m") == "x = (1.0 ± 0.1) km"
        assert fm("x", 999.9, 1, "m") == "x = (1.000 ± 0.001) km"
        assert fm("x", 0.01, 0.001, "m") == "x = (10 ± 1) mm"

    def test_beyond_quecto_falls_back_to_scientific(self):
        assert fm("x", 1e-33, 1e-34, "m") == "x = (1.0 ± 0.1) × 10^-33 m"
        assert fm("x", 3e-31, 1e-32, "m") == "x = (3.0 ± 0.1) × 10^-31 m"

    def test_beyond_quetta_falls_back_to_scientific(self):
        assert fm("x", 1e33, 1e32, "m") == "x = (1.0 ± 0.1) × 10^33 m"

    def test_top_prefix_scales_past_1000(self):
        assert fm("x", 1e31, 1e30, "m") == "x = (10 ± 1) Qm"
        assert fm("x", 9.9e32, 1e31, "m") == "x = (990 ± 10) Qm"

    def test_negative_values_use_magnitude_for_prefix(self):
        assert fm("x", -1234, 100, "m") == "x = (-1.2 ± 0.1) km"
        assert fm("x", -0.0012, 0.0001, "m") == "x = (-1.2 ± 0.1) mm"

    def test_micro_symbol(self):
        assert fm("x", 1.5e-6, 1e-7, "s") == "x = (1.5 ± 0.1) µs"
        assert "\u00b5" in fm("x", 1.5e-6, 1e-7, "s")  # MICRO SIGN, not Greek mu

    @pytest.mark.parametrize(
        "unit",
        ["m", "g", "s", "A", "K", "mol", "cd", "rad", "sr", "Hz", "N", "Pa", "J",
         "W", "C", "V", "F", "Ω", "S", "Wb", "T", "H", "lm", "lx", "Bq", "Gy",
         "Sv", "kat"],
    )  # fmt: skip
    def test_prefixable_units(self, unit):
        assert fm("x", 1500, 100, unit) == f"x = (1.5 ± 0.1) k{unit}"

    @pytest.mark.parametrize("unit", ["kg", "km", "m/s", "m^2", "widgets", "°C", ""])
    def test_non_prefixable_units_use_scientific(self, unit):
        suffix = f" {unit}" if unit else ""
        assert fm("x", 1234, 100, unit) == f"x = (1.2 ± 0.1) × 10^3{suffix}"
        assert fm("x", 12, 1, unit) == f"x = (12 ± 1){suffix}"

    def test_scientific_flag_overrides_prefix(self):
        assert fm("x", 1234, 20, "m", scientific=True) == "x = (1.23 ± 0.02) × 10^3 m"
        assert fm("x", 5, 0.2, "m", scientific=True) == "x = (5.0 ± 0.2) × 10^0 m"

    def test_scientific_carry_on_rounding(self):
        assert fm("x", 9.99, 0.1, "m", scientific=True) == "x = (1.00 ± 0.01) × 10^1 m"


# --------------------------------------------------------------------------
# Very large and very small numbers
# --------------------------------------------------------------------------


class TestExtremeMagnitudes:
    @pytest.mark.parametrize(
        ("value", "uncertainty", "expected"),
        [
            (1e100, 1e99, "x = (1.0 ± 0.1) × 10^100 m"),
            (1e-100, 1e-101, "x = (1.0 ± 0.1) × 10^-100 m"),
            (1.5e300, 1e299, "x = (1.5 ± 0.1) × 10^300 m"),
            (1.5e-300, 1e-301, "x = (1.5 ± 0.1) × 10^-300 m"),
            (1e-320, 1e-321, "x = (1.0 ± 0.1) × 10^-320 m"),
            (1e-323, 5e-324, "x = (1.0 ± 0.5) × 10^-323 m"),
            (-1.5e300, 1e299, "x = (-1.5 ± 0.1) × 10^300 m"),
        ],
    )
    def test_float_extremes(self, value, uncertainty, expected):
        assert fm("x", value, uncertainty, "m") == expected

    def test_float_max_and_min(self):
        assert (
            fm("x", sys.float_info.max, 1e300, "m")
            == "x = (1.79769313 ± 0.00000001) × 10^308 m"
        )
        assert fm("x", sys.float_info.max, None, "m") == (
            "x = 1.7976931348623157 × 10^308 m"
        )
        assert fm("x", sys.float_info.min, None, "m") == (
            "x = 2.2250738585072014 × 10^-308 m"
        )

    def test_huge_integers(self):
        assert fm("x", 10**100, 10**99, "m") == "x = (1.0 ± 0.1) × 10^100 m"
        assert fm("x", 10**1000, 10**999) == "x = (1.0 ± 0.1) × 10^1000"
        assert fm("x", 10**40 + 1) == "x = 1." + "0" * 39 + "1 × 10^40"

    def test_huge_and_tiny_without_uncertainty(self):
        assert fm("x", 1e300, None, "m") == "x = 1 × 10^300 m"
        assert fm("x", 1.5e-300, None, "m") == "x = 1.5 × 10^-300 m"

    def test_widely_separated_complex_components(self):
        # Each component is rounded to its own uncertainty but shares one scale.
        assert fm("z", complex(1e20, 1e-20), complex(1e19, 1e-21), "m") == (
            "z = ((100 ± 10) + (0." + "0" * 37 + "10 ± 0." + "0" * 38 + "1)j) Em"
        )

    def test_wide_decimal_range_does_not_lose_precision(self):
        assert fm("x", Decimal("1E+50"), Decimal("1E-50"), "m") == (
            "x = (1." + "0" * 100 + " ± 0." + "0" * 99 + "1) × 10^50 m"
        )

    def test_tiny_uncertainty_next_to_huge_value(self):
        assert fm("x", 1e15, 1e-15) == (
            "x = (1." + "0" * 30 + " ± 0." + "0" * 29 + "1) × 10^15"
        )


# --------------------------------------------------------------------------
# Complex numbers with uncertainty
# --------------------------------------------------------------------------


class TestComplex:
    def test_share_a_scale(self):
        assert (
            fm("z", complex(1.2, -3500), complex(0.1, 0.2), "m")
            == "z = ((0.0012 ± 0.0001) - (3.5000 ± 0.0002)j) km"
        )

    def test_real_uncertainty_applies_to_real_part_only(self):
        assert fm("z", 1 + 2j, 0.1, "m") == "z = ((1.0 ± 0.1) + (2.0 ± 0)j) m"

    def test_imaginary_only_uncertainty(self):
        assert fm("z", 1 + 2j, 0.1j, "m") == "z = ((1.0 ± 0) + (2.0 ± 0.1)j) m"

    def test_zero_real_part(self):
        assert (
            fm("z", complex(0, -0.01), complex(0.001, 0.001), "m")
            == "z = ((0 ± 1) - (10 ± 1)j) mm"
        )

    def test_scientific(self):
        assert (
            fm("z", 1200 + 3000j, 100 + 200j, "m", scientific=True)
            == "z = ((1.2 ± 0.1) + (3.0 ± 0.2)j) × 10^3 m"
        )

    def test_pure_imaginary(self):
        assert fm("z", 2j, 0.1j) == "z = ((0 ± 0) + (2.0 ± 0.1)j)"

    def test_negative_imaginary_sign(self):
        assert fm("z", 1 - 2j, 0.1 + 0.1j).count(" - ") == 1
        assert fm("z", 1 + 2j, 0.1 + 0.1j).count(" + ") == 1

    def test_negative_zero_imaginary_is_positive(self):
        assert fm("z", complex(1, -0.0), 0.1 + 0.1j) == "z = ((1.0 ± 0.1) + (0.0 ± 0.1)j)"

    def test_all_zero(self):
        assert fm("z", 0j, 0j) == "z = ((0 ± 0) + (0 ± 0)j)"

    def test_decimal_uncertainty_for_complex_value(self):
        assert (
            fm("z", 1 + 2j, Decimal("0.1"), "m")
            == "z = ((1.0 ± 0.1) + (2.0 ± 0)j) m"
        )

    def test_nonfinite_components(self):
        assert (
            fm("z", complex(float("nan"), 0), 0.1j, "m")
            == "z = ((NaN ± 0) + (0.0 ± 0.1)j) m"
        )
        assert "Infinity" in fm("z", complex(float("inf"), 1), 0.1, "m")

    def test_complex_with_non_prefixable_units(self):
        assert (
            fm("z", complex(1234, 5), complex(100, 1), "kg")
            == "z = ((1.2 ± 0.1) + (0.005 ± 0.001)j) × 10^3 kg"
        )


# --------------------------------------------------------------------------
# Non-finite values
# --------------------------------------------------------------------------


class TestNonFinite:
    def test_infinite_and_nan_values(self):
        assert fm("x", float("inf"), 0.1, "m") == "x = (Infinity ± 0.1) m"
        assert fm("x", float("-inf"), 0.1, "m") == "x = (-Infinity ± 0.1) m"
        assert fm("x", float("nan"), 0.1, "m") == "x = (NaN ± 0.1) m"

    def test_infinite_and_nan_uncertainties(self):
        assert fm("x", 1200, float("inf"), "m") == "x = (1.200 ± Infinity) km"
        assert fm("x", 1, float("nan"), "m") == "x = (1 ± NaN) m"

    def test_both_nonfinite(self):
        assert fm("x", float("nan"), float("nan")) == "x = (NaN ± NaN)"
        assert fm("x", float("inf"), float("inf")) == "x = (Infinity ± Infinity)"


# --------------------------------------------------------------------------
# Input types
# --------------------------------------------------------------------------


class TestInputTypes:
    def test_decimal_inputs(self):
        assert (
            fm("x", Decimal("0.0012"), Decimal("0.0001"), "m") == "x = (1.2 ± 0.1) mm"
        )

    def test_int_inputs(self):
        assert fm("x", 1500, 100, "m") == "x = (1.5 ± 0.1) km"

    def test_mixed_types(self):
        assert fm("x", 1500, Decimal("100"), "m") == "x = (1.5 ± 0.1) km"
        assert fm("x", Decimal("1500"), 100.0, "m") == "x = (1.5 ± 0.1) km"

    def test_name_is_used_verbatim(self):
        assert fm("g (local)", 9.81, 0.01, "m") == "g (local) = (9.81 ± 0.01) m"
        assert fm("", 1.5) == " = 1.5"


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------


class TestInvalidInputs:
    @pytest.mark.parametrize(
        ("value", "uncertainty"),
        [("1", 0.1), (1, "0.1"), (1 + 2j, "0.1"), (1, 1 + 2j), (None, 0.1), (None, None)],
    )
    def test_bad_numbers(self, value, uncertainty):
        with pytest.raises(TypeError):
            fm("x", value, uncertainty, "m")

    def test_bad_value_without_uncertainty(self):
        with pytest.raises(TypeError):
            fm("x", "1.5")

    def test_complex_uncertainty_requires_complex_value(self):
        with pytest.raises(TypeError, match="real uncertainty"):
            fm("x", 1.5, 0.1j)

    def test_units_must_be_a_string(self):
        for units in (None, 1, b"m"):
            with pytest.raises(TypeError, match="units"):
                fm("x", 1, 0.1, units)

    def test_scientific_must_be_a_bool(self):
        for flag in ("yes", 1, None):
            with pytest.raises(TypeError, match="scientific"):
                fm("x", 1, 0.1, scientific=flag)

    def test_scientific_is_keyword_only(self):
        with pytest.raises(TypeError):
            fm("x", 1, 0.1, "m", True)
