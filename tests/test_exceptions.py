"""tests/test_exceptions.py — Verifica la jerarquia de excepciones."""
from __future__ import annotations

import pytest

from seismicrecordsjm.exceptions import (
    RecordError, ParseError, ScalingError, SelectionError,
    CodeError, DependencyError,
)

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("exc_cls", [
    ParseError, ScalingError, SelectionError, CodeError, DependencyError,
])
def test_subclass_of_record_error(exc_cls):
    assert issubclass(exc_cls, RecordError)


@pytest.mark.parametrize("exc_cls", [
    RecordError, ParseError, ScalingError, SelectionError,
    CodeError, DependencyError,
])
def test_backward_compat_value_error(exc_cls):
    """Codigo legacy que captura ValueError debe seguir funcionando."""
    assert issubclass(exc_cls, ValueError)


def test_re_export_from_top_level():
    import seismicrecordsjm as srj
    assert srj.RecordError is RecordError
    assert srj.ParseError is ParseError


def test_parse_error_raised_on_bad_at2(tmp_path):
    """parse_at2 con archivo sin cabecera valida debe alzar ParseError."""
    from seismicrecordsjm.parsers import parse_at2
    bad = tmp_path / "bad.AT2"
    bad.write_text("solo texto sin cabecera npts/dt\n", encoding="utf-8")
    with pytest.raises(ParseError):
        parse_at2(bad)
    # Y sigue siendo capturable como ValueError (compat)
    with pytest.raises(ValueError):
        parse_at2(bad)


def test_parse_error_on_empty_data(tmp_path):
    from seismicrecordsjm.parsers import parse_at2
    bad = tmp_path / "empty.AT2"
    bad.write_text("header\nheader2\nNPTS= 0, DT= 0.01 SEC\n", encoding="utf-8")
    with pytest.raises(ParseError):
        parse_at2(bad)
