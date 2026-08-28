from decimal import Decimal

from kcs_core.station import Ambiguous, NamedPeg, Station, Unparseable, parse_station


def test_km30_plus_087():
    res = parse_station("Km30+087")
    assert isinstance(res, Station)
    assert res.original == "Km30+087"
    assert res.metres == Decimal("30087")
    assert res.canonical_id == "30087"


def test_km30087():
    res = parse_station("Km30087")
    assert isinstance(res, Station)
    assert res.metres == Decimal("30087")
    assert res.canonical_id == "30087"


def test_km30_plus_087_and_km30087_share_canonical_id():
    a = parse_station("Km30+087")
    b = parse_station("Km30087")
    assert isinstance(a, Station) and isinstance(b, Station)
    assert a.canonical_id == b.canonical_id == "30087"


def test_30763_93():
    res = parse_station("30763.93")
    assert isinstance(res, Station)
    assert res.metres == Decimal("30763.93")


def test_km30_plus_763_93_dot():
    res = parse_station("Km30+763.93")
    assert isinstance(res, Station)
    assert res.metres == Decimal("30763.93")


def test_km30_plus_763_93_comma():
    res = parse_station("Km30+763,93")
    assert isinstance(res, Station)
    assert res.metres == Decimal("30763.93")


def test_km30103_11():
    res = parse_station("Km30103.11")
    assert isinstance(res, Station)
    assert res.metres == Decimal("30103.11")


def test_ambiguous_30_087_flagged():
    res = parse_station("30.087")
    assert isinstance(res, Ambiguous)
    assert not isinstance(res, Station)
    metres = sorted(s.metres for s in res.interpretations)
    assert metres == [Decimal("30.087"), Decimal("30087")]


def test_named_peg_requires_value():
    for text in ("30-NC27", "30-31"):
        res = parse_station(text)
        assert isinstance(res, NamedPeg)
        assert not isinstance(res, Station)


def test_original_preserved():
    res = parse_station("Km30+087")
    assert res.original == "Km30+087"
    res2 = parse_station("  Km30+087  ")
    assert res2.original == "Km30+087"


def test_bare_integer_is_metres():
    res = parse_station("30")
    assert isinstance(res, Station)
    assert res.metres == Decimal("30")


def test_empty_station_unparseable():
    for text in ("", "   "):
        res = parse_station(text)
        assert isinstance(res, Unparseable)
