"""Grenzwertanalyse: eine Berechnung im Backend, Vorschau ueber die API.

Die Oberflaeche rechnete die Vorschau frueher selbst (bva-calc.ts) und wich dabei
vom Backend ab. Die Faelle unten stammen aus dem Abgleich beider Fassungen; massgeblich
ist das Backend, die Oberflaeche holt Vorschau und Pruefung ueber
POST /api/categories/{cid}/bva/preview.
"""
import pytest

from combinatorics.boundary_value import (
    BVAError,
    BVARange,
    TypedRange,
    generate_multi_range_bva,
    calculate_bva,
)


def _num(ranges, points=2):
    return [(r.value, r.is_error) for r in generate_multi_range_bva(
        [BVARange(lo, hi, allowed) for lo, hi, allowed in ranges], points)]


# ---------------------------------------------------------------------------
# Abgleichfaelle Zahlen (Wert, Fehlerwert)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("ranges,points,expected", [
    ([("1", "100", True)], 2, [("0", True), ("1", False), ("100", False), ("101", True)]),
    ([("1", "100", True)], 3, [("0", True), ("1", False), ("2", False), ("99", False),
                               ("100", False), ("101", True)]),
    ([("1", "100", True)], 4, [("-1", True), ("0", True), ("1", False), ("2", False), ("99", False),
                               ("100", False), ("101", True), ("102", True)]),
    ([("-10", "-1", True)], 3, [("-11", True), ("-10", False), ("-9", False), ("-2", False),
                                ("-1", False), ("0", True)]),
    # Dezimal: Schrittweite und Stellenzahl folgen der Eingabe (0.1 -> 0.0 und 1.0)
    ([("0.1", "0.9", True)], 3, [("0.0", True), ("0.1", False), ("0.2", False), ("0.8", False),
                                 ("0.9", False), ("1.0", True)]),
    ([("1,5", "2,5", True)], 2, [("1.4", True), ("1.5", False), ("2.5", False), ("2.6", True)]),
    ([("1", "2.25", True)], 3, [("0.99", True), ("1", False), ("1.01", False), ("2.24", False),
                                ("2.25", False), ("2.26", True)]),
    # Nachgestellte Nullen zaehlen als Genauigkeit: 1.50 -> Schrittweite 0.01
    ([("1.50", "2.50", True)], 2, [("1.49", True), ("1.50", False), ("2.50", False), ("2.51", True)]),
    ([("10.0", "20", True)], 2, [("9.9", True), ("10.0", False), ("20", False), ("20.1", True)]),
    ([("5", "5", True)], 3, [("4", True), ("5", False), ("6", True)]),
    ([("1", "2", True)], 4, [("-1", True), ("0", True), ("1", False), ("2", False), ("3", True),
                             ("4", True)]),
    # Offene Grenzen
    ([("", "100", True)], 3, [("99", False), ("100", False), ("101", True)]),
    ([("0.5", "", True)], 4, [("0.3", True), ("0.4", True), ("0.5", False), ("0.6", False)]),
    # Mehrere Bereiche, gueltig und ungueltig, unsortiert, mit Luecke
    ([("0", "17", False), ("18", "65", True), ("66", "", False)], 2,
     [("-1", True), ("0", True), ("17", True), ("18", False), ("65", False), ("66", True)]),
    ([("18", "65", True), ("0", "17", False)], 3,
     [("-1", True), ("0", True), ("1", True), ("16", True), ("17", True), ("18", False), ("19", False),
      ("64", False), ("65", False), ("66", True)]),
    ([("0", "9.99", True), ("20", "30", False)], 2,
     [("-0.01", True), ("0", False), ("9.99", False), ("10.00", True), ("19", True), ("20", True),
      ("30", True), ("31", True)]),
    ([("1e3", "2e3", True)], 2, [("999", True), ("1000", False), ("2000", False), ("2001", True)]),
    ([("0", "0.0000001", True)], 2, [("-0.0000001", True), ("0", False), ("0.0000001", False),
                                     ("0.0000002", True)]),
    ([(" 1 ", " 5 ", True)], 2, [("0", True), ("1", False), ("5", False), ("6", True)]),
])
def test_number_cases(ranges, points, expected):
    assert _num(ranges, points) == expected


@pytest.mark.parametrize("ranges,code", [
    ([("100", "1", True)], "bva_min_greater_max"),          # frueher in der Vorschau still getauscht
    ([("1", "10", True), ("10", "20", True)], "bva_ranges_overlap"),
    ([("", "", True)], "bva_range_bounds_required"),         # frueher im Backend still leer
    ([("abc", "5", True)], "bva_invalid_number"),
    ([("NaN", "5", True)], "bva_invalid_number"),
    ([("1", "Infinity", True)], "bva_invalid_number"),
    ([("0x10", "20", True)], "bva_invalid_number"),
    ([("1", "1e16", True)], "bva_number_too_large"),
    ([("0.00000000001", "1", True)], "bva_too_many_decimals"),
])
def test_number_errors_have_codes(ranges, code):
    with pytest.raises(BVAError) as exc:
        _num(ranges)
    assert exc.value.code == code


def test_error_names_the_range():
    with pytest.raises(BVAError) as exc:
        _num([("1", "5", True), ("abc", "9", True)])
    assert exc.value.params["range"] == 2


def test_overlap_names_both_ranges():
    with pytest.raises(BVAError) as exc:
        _num([("10", "20", True), ("1", "10", True)])
    assert exc.value.code == "bva_ranges_overlap"
    assert {exc.value.params["a"], exc.value.params["b"]} == {1, 2}


# ---------------------------------------------------------------------------
# Vorschau: Lage (Grenze/innerhalb/ausserhalb), Beschriftung und Bereich
# ---------------------------------------------------------------------------

def _preview(type_, ranges, points=2, options=None):
    return calculate_bva(type_, [TypedRange(lo, hi, allowed) for lo, hi, allowed in ranges], points, options)


def test_preview_number_kind_label_and_source_range():
    vals = _preview("number", [("10", "20", True)], 3)
    assert [(v.value, v.kind, v.label, v.is_error) for v in vals] == [
        ("9", "outside", "min-1", True), ("10", "boundary", "min", False), ("11", "inside", "min+1", False),
        ("19", "inside", "max-1", False), ("20", "boundary", "max", False), ("21", "outside", "max+1", True),
    ]
    assert all(v.source_range == "10-20 (erlaubt)" and v.vtype == "number" for v in vals)


@pytest.mark.parametrize("ranges,points,expected", [
    ([("", "100", True)], 2, [("100", "boundary", False), ("101", "outside", True)]),
    ([("", "100", True)], 4, [("99", "inside", False), ("100", "boundary", False), ("101", "outside", True),
                              ("102", "outside", True)]),
    ([("10", "", True)], 3, [("9", "outside", True), ("10", "boundary", False), ("11", "inside", False)]),
])
def test_preview_half_open_ranges(ranges, points, expected):
    assert [(v.value, v.kind, v.is_error) for v in _preview("number", ranges, points)] == expected


def test_preview_open_bound_in_source_range():
    assert _preview("number", [("", "100", False)])[0].source_range == "-∞-100 (nicht erlaubt)"


def test_preview_extended_types_use_backend_calculation():
    vals = _preview("date", [("2024-01-01", "2024-01-31", True)], 2, {"format": "de"})
    assert [v.value for v in vals] == ["31.12.2023", "01.01.2024", "31.01.2024", "01.02.2024"]
    assert [v.label for v in vals] == ["min-1", "min", "max", "max+1"]


@pytest.mark.parametrize("type_,lo,hi,options,code", [
    ("date", "2023-02-29", "2023-03-01", None, "bva_invalid_date"),
    ("date", "01.01.2024", "2024-12-31", None, "bva_invalid_date"),
    ("date", "2024-12-31", "2024-01-01", None, "bva_min_greater_max"),
    ("time", "24:00", "23:00", None, "bva_invalid_time"),
    ("time", "-00:01", "09:00", None, "bva_invalid_time"),     # wurde als 00:01 gelesen
    ("datetime", "kein Datum", "2024-12-31T10:00", None, "bva_invalid_datetime"),
    ("datetime", "2024-01-01T08:00", "2024-01-02T08:00", {"timezone": "+02:60"}, "bva_invalid_timezone"),
    ("datetime", "2024-01-01T08:00", "2024-01-02T08:00", {"timezone": "+15:00"}, "bva_invalid_timezone"),
    ("datetime", "2024-01-01T08:00", "2024-01-02T08:00", {"timezone": "MEZ"}, "bva_invalid_timezone"),
    ("strlen", "-1", "5", None, "bva_invalid_strlen"),
    ("strlen", "1.5", "5", None, "bva_invalid_strlen"),
    ("strlen", "10", "2", None, "bva_min_greater_max"),
    ("date", "", "2024-01-01", None, "bva_invalid_date"),
])
def test_extended_errors_have_codes(type_, lo, hi, options, code):
    with pytest.raises(BVAError) as exc:
        _preview(type_, [(lo, hi, True)], 2, options)
    assert exc.value.code == code
    # Die Zeitzone ist eine Option und gehoert zu keinem Bereich
    assert exc.value.params.get("range") == (None if code == "bva_invalid_timezone" else 1)


@pytest.mark.parametrize("tz", ["", "+02:00", "-05:30", "Z", "z", "+14:00"])
def test_valid_timezones(tz):
    assert _preview("datetime", [("2024-01-01T08:00", "2024-01-02T08:00", True)], 2, {"timezone": tz})


def test_extended_overlap_has_code():
    with pytest.raises(BVAError) as exc:
        _preview("date", [("2024-01-01", "2024-01-31", True), ("2024-01-15", "2024-02-15", False)])
    assert exc.value.code == "bva_ranges_overlap"
    assert {exc.value.params["a"], exc.value.params["b"]} == {1, 2}


# ---------------------------------------------------------------------------
# Endpunkt
# ---------------------------------------------------------------------------

@pytest.fixture
def category_id(auth_client):
    p = auth_client.post("/api/projects", json={"name": "BVA Vorschau"}).json()
    return auth_client.post(f"/api/projects/{p['id']}/categories", json={"name": "Alter"}).json()["id"]


def _post(client, cid, body):
    return client.post(f"/api/categories/{cid}/bva/preview", json=body)


def test_preview_endpoint_returns_points_without_storing(auth_client, category_id):
    resp = _post(auth_client, category_id, {
        "type": "number", "points": 2,
        "ranges": [{"min_val": "18", "max_val": "65", "allowed": True}]})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["category_id"] == category_id
    assert body["values"][0] == {"value": "17", "is_error": True, "vtype": "number", "label": "min-1",
                                 "kind": "outside", "source_range": "18-65 (erlaubt)"}
    assert [v["value"] for v in body["values"]] == ["17", "18", "65", "66"]
    assert auth_client.get(f"/api/categories/{category_id}/values").json() == []


def test_preview_matches_applied_values(auth_client, category_id):
    body = {"type": "number", "points": 3, "ranges": [{"min_val": "0.1", "max_val": "0.9", "allowed": True}]}
    preview = [v["value"] for v in _post(auth_client, category_id, body).json()["values"]]
    applied = auth_client.post(f"/api/categories/{category_id}/bva/extended", json=body).json()["values"]
    assert preview == [v["value"] for v in applied] == ["0.0", "0.1", "0.2", "0.8", "0.9", "1.0"]


def test_preview_endpoint_error_with_code_and_params(auth_client, category_id):
    resp = _post(auth_client, category_id, {
        "type": "number", "ranges": [{"min_val": "1", "max_val": "5"}, {"min_val": "9", "max_val": "3"}]})
    assert resp.status_code == 400
    detail = resp.json()["detail"]
    assert detail["code"] == "bva_min_greater_max"
    assert detail["params"]["range"] == 2
    assert detail["detail"]


def test_preview_endpoint_extended_type(auth_client, category_id):
    resp = _post(auth_client, category_id, {
        "type": "time", "points": 2, "ranges": [{"min_val": "22:00", "max_val": "06:00"}],
        "options": {"format": "HH:MM"}})
    assert resp.status_code == 200, resp.text
    assert [v["value"] for v in resp.json()["values"]] == ["06:00", "06:01", "21:59", "22:00"]


def test_preview_endpoint_rejects_unknown_option(auth_client, category_id):
    resp = _post(auth_client, category_id, {
        "type": "date", "ranges": [{"min_val": "2024-01-01", "max_val": "2024-12-31"}],
        "options": {"charset": "alpha"}})
    assert resp.status_code == 400
    assert resp.json()["detail"]["code"] == "bva_unknown_option"


def test_preview_endpoint_unknown_category(auth_client):
    resp = _post(auth_client, 999999, {"type": "number", "ranges": [{"min_val": "1", "max_val": "2"}]})
    assert resp.status_code == 404


def test_preview_endpoint_requires_login(client, category_id):
    resp = _post(client, category_id, {"type": "number", "ranges": [{"min_val": "1", "max_val": "2"}]})
    assert resp.status_code == 401
