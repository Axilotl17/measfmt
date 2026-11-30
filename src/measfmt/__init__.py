"""Format real and complex measurements with their uncertainties."""

from decimal import ROUND_HALF_EVEN, Decimal, localcontext
from numbers import Complex, Real

__all__ = ["fm", "format_measurement"]

__version__ = "0.1.0"

# List of SI prefixes and their corresponding powers of ten.
_PREFIXES = {
    -30: "q",
    -27: "r",
    -24: "y",
    -21: "z",
    -18: "a",
    -15: "f",
    -12: "p",
    -9: "n",
    -6: "µ",
    -3: "m",
    0: "",
    3: "k",
    6: "M",
    9: "G",
    12: "T",
    15: "P",
    18: "E",
    21: "Z",
    24: "Y",
    27: "R",
    30: "Q",
}

# Units like kilograms and compound units are deliberately excluded: they already
# contain a prefix or require interpreting the structure of the unit.
_PREFIXABLE_UNITS = frozenset(
    {
        "m",
        "g",
        "s",
        "A",
        "K",
        "mol",
        "cd",
        "rad",
        "sr",
        "Hz",
        "N",
        "Pa",
        "J",
        "W",
        "C",
        "V",
        "F",
        "Ω",
        "S",
        "Wb",
        "T",
        "H",
        "lm",
        "lx",
        "Bq",
        "Gy",
        "Sv",
        "kat",
    }
)


def _decimal(value):
    """Convert a real numeric component to a sufficiently precise ``Decimal``.

    Raises ``TypeError`` when ``value`` is not one of the supported real
    numeric types.
    """
    if not isinstance(value, (Real, Decimal)):
        raise TypeError("value and uncertainty components must be real numbers")
    return Decimal(str(value))


def _is_complex(value):
    """Return whether ``value`` is a non-real complex number."""
    return isinstance(value, Complex) and not isinstance(value, Real)


def _components(value, uncertainty):
    """Separate a real or complex measurement into Decimal components.

    Complex values and uncertainties contribute real and imaginary components. A
    real-valued measurement must have a real-valued uncertainty. When
    ``uncertainty`` is ``None`` the returned uncertainties are all ``None``.
    """
    if uncertainty is None:
        parts = (value.real, value.imag) if _is_complex(value) else (value,)
        return _is_complex(value), tuple(_decimal(p) for p in parts), (None,) * len(parts)
    is_complex = _is_complex(value)
    if is_complex:
        if not isinstance(uncertainty, (Complex, Decimal)):
            raise TypeError("uncertainty must be a real or complex number")
        return (
            True,
            (_decimal(value.real), _decimal(value.imag)),
            (_decimal(uncertainty.real), _decimal(uncertainty.imag)),
        )
    if _is_complex(uncertainty):
        raise TypeError("a real value requires a real uncertainty")
    return False, (_decimal(value),), (_decimal(uncertainty),)


def _round_component(value, uncertainty):
    """Round a component and its uncertainty to the uncertainty's decimal place.

    Finite, nonzero uncertainties are rounded to one significant figure. The
    returned value is also quantized at that figure's decimal place; the third
    item is the decimal exponent used for shared scaling and fixed-point output.
    """
    if uncertainty is None or not uncertainty.is_finite() or uncertainty.is_zero():
        return value, uncertainty, None

    uncertainty = uncertainty.copy_abs()
    exponent = uncertainty.adjusted()
    quantum = Decimal(1).scaleb(exponent)
    rounded_uncertainty = uncertainty.quantize(quantum, rounding=ROUND_HALF_EVEN)
    if rounded_uncertainty.adjusted() > exponent:
        exponent = rounded_uncertainty.adjusted()
        quantum = Decimal(1).scaleb(exponent)
        rounded_uncertainty = uncertainty.quantize(quantum, rounding=ROUND_HALF_EVEN)
    if value.is_finite():
        value = value.quantize(quantum, rounding=ROUND_HALF_EVEN)
    return value, rounded_uncertainty, exponent


def _magnitude(values):
    """Return the largest absolute finite value, or zero if none is finite.

    ``None`` entries (missing uncertainties) are ignored.
    """
    finite = [
        value.copy_abs()
        for value in values
        if value is not None and value.is_finite()
    ]
    return max(finite, default=Decimal(0))


def _format_number(value, decimals=None):
    """Format a Decimal with fixed decimal places or a plain Decimal string.

    When ``decimals`` is ``None``, finite values are emitted without trailing
    rounding zeros and non-finite values are preserved by ``Decimal``'s string
    representation.
    """
    if value.is_zero():
        if decimals is None:
            return "0"
        value = value.copy_abs()
    if not value.is_finite() or decimals is None:
        return str(value) if not value.is_finite() else format(value, "f")
    return f"{value:.{decimals}f}"


def _format_component(value, uncertainty, precision, scale):
    """Scale a value and optional uncertainty, then format them as one component."""
    value = value.scaleb(-scale)
    decimals = None if precision is None else max(scale - precision, 0)
    if uncertainty is None:
        return _format_number(value, decimals)
    uncertainty = uncertainty.scaleb(-scale)
    return f"{_format_number(value, decimals)} ± {_format_number(uncertainty, decimals)}"


def format_measurement(name, value, uncertainty=None, units="", *, scientific=False):
    """Format a measurement, scaling its value and uncertainty together.

    Recognized unprefixed SI units use engineering-scale prefixes. Other units
    and dimensionless measurements use scientific notation when scaling is
    needed, as do magnitudes outside the SI prefix range. Set
    ``scientific=True`` to always use a power of ten. Finite, nonzero
    uncertainties are rounded to one significant figure, and each component
    is rounded to the same decimal place as its uncertainty. Complex values
    share a scale based on their larger component; a real uncertainty applies only
    to the real component. Negative uncertainties are treated as their
    magnitude. The complete measurement is parenthesized so any scale and
    unit apply to both the value and its uncertainty.

    When ``uncertainty`` is omitted or ``None``, the value is shown exactly as
    given (no rounding) with no ``±`` part and no parentheses, e.g.
    ``Pi = 3.14159``. Scaling and units still apply, and a complex value is
    parenthesized only when a scale or unit follows it.

    Args:
        name: The measurement name used in the ``name = value`` output.
        value: A real or complex numeric measurement.
        uncertainty: Optional matching real or complex uncertainty. For a real
            value, the uncertainty must be real; real uncertainties describe
            only the real component of a complex value. A zero uncertainty is
            valid and means the value is exact.
        units: Optional unit string appended to the formatted measurement.
        scientific: When true, always express the scale as a power of ten.

    Returns:
        A human-readable measurement string.

    Raises:
        TypeError: If units, scientific, or the numeric components have invalid types.
    """
    if not isinstance(units, str):
        raise TypeError("units must be a string")
    if not isinstance(scientific, bool):
        raise TypeError("scientific must be a bool")
    is_complex, values, uncertainties = _components(value, uncertainty)

    # Preserve enough Decimal digits for both extreme exponents and small
    # uncertainties, because quantization otherwise depends on context precision.
    finite = [
        number
        for number in values + uncertainties
        if number is not None and number.is_finite() and not number.is_zero()
    ]
    if finite:
        highest = max(number.adjusted() for number in finite)
        lowest = min(number.as_tuple().exponent for number in finite)
        precision = max(28, highest - lowest + 10)
    else:
        precision = 28

    with localcontext() as context:
        context.prec = precision
        if uncertainty is None and not isinstance(value, Decimal):
            # Without an uncertainty there is no precision to honor, so drop
            # artifacts such as the trailing zero of ``1200.0``. Decimal inputs
            # keep their digits because trailing zeros can be intentional.
            values = tuple(number.normalize() for number in values)
        # Quantize each component against its own uncertainty, then use the
        # largest rounded component to select a scale shared by all components.
        rounded = tuple(_round_component(v, e) for v, e in zip(values, uncertainties))
        rounded_values = tuple(component[0] for component in rounded)
        magnitude = _magnitude(values)
        if magnitude.is_zero() and all(
            value.is_finite() and value.is_zero() for value in values
        ):
            magnitude = _magnitude(uncertainties)

        use_prefix = not scientific and units in _PREFIXABLE_UNITS
        # Prefix units use multiples of three; all other units and dimensionless
        # values select powers of ten without prefix-oriented rounding.
        step = 3 if use_prefix else 1
        exponent = (
            (magnitude.adjusted() // step) * step if not magnitude.is_zero() else 0
        )

        # Rounding can carry the controlling value into a different scale.
        rounded_magnitude = _magnitude(rounded_values)
        if not rounded_magnitude.is_zero():
            exponent = (rounded_magnitude.adjusted() // step) * step

        # Outside the supported SI-prefix range, fall back to scientific notation
        # using the exact resulting component magnitude instead.
        if use_prefix and exponent not in _PREFIXES:
            use_prefix = False
            exponent = (
                rounded_magnitude.adjusted()
                if not rounded_magnitude.is_zero()
                else (magnitude.adjusted() if not magnitude.is_zero() else 0)
            )

        if not scientific and not use_prefix and 0 <= exponent < 3:
            exponent = 0

        parts = [
            _format_component(component, uncertainty, place, exponent)
            for component, uncertainty, place in rounded
        ]
        if is_complex:
            # Render the imaginary component separately so its sign is not lost
            # and its magnitude, uncertainty, and scale remain self-consistent.
            imag_negative = (
                rounded_values[1].is_signed() and not rounded_values[1].is_zero()
            )
            imag_value, imag_uncertainty, imag_place = rounded[1]
            imag_text = _format_component(
                imag_value.copy_abs(), imag_uncertainty, imag_place, exponent
            )
            sign = "-" if imag_negative else "+"
            if uncertainty is None:
                text = f"{parts[0]} {sign} {imag_text}j"
            else:
                text = f"({parts[0]}) {sign} ({imag_text})j"
        else:
            text = parts[0]

        if use_prefix:
            suffix = f" {_PREFIXES[exponent]}{units}"
        elif scientific or exponent:
            suffix = f" × 10^{exponent}" + (f" {units}" if units else "")
        else:
            suffix = f" {units}" if units else ""

        if uncertainty is not None or (is_complex and suffix):
            text = f"({text})"
        return f"{name} = {text}{suffix}"


fm = format_measurement
