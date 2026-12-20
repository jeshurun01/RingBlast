"""Deswik exports end each ring with helper entries that have no HoleName and a zero/missing
DrillBitDia. They are not drilled holes: parse_xml drops them (as before the 89 mm fallback).
Named holes with a zero/missing diameter keep the 89 mm fallback."""
import pytest

from xml_to_image import DEFAULT_DIAMETER_MM, parse_xml

HEADER = '''<?xml version="1.0" encoding="UTF-8"?>
<DRPPlan xmlns="http://www.iredes.org/xml/DrillRig" xmlns:IR="http://www.iredes.org/xml">
  <IR:PlanName>T</IR:PlanName><IR:PlanId>T</IR:PlanId>
  <DrillPosPlan><Hole_s>'''
FOOTER = '''</Hole_s></DrillPosPlan></DRPPlan>'''


def _hole(hid, name, dia, length=5.0):
    name_xml = "" if name is None else f"<HoleName>{name}</HoleName>"
    dia_xml = "" if dia is None else f"<DrillBitDia>{dia}</DrillBitDia>"
    return f'''<Hole><HoleId>{hid}</HoleId>{name_xml}
      <StartPoint><IR:PointX>0</IR:PointX><IR:PointY>0</IR:PointY><IR:PointZ>0</IR:PointZ></StartPoint>
      <EndPoint><IR:PointX>{length}</IR:PointX><IR:PointY>0</IR:PointY><IR:PointZ>0</IR:PointZ></EndPoint>
      {dia_xml}</Hole>'''


def _write(tmp_path, holes):
    p = tmp_path / "plan.xml"
    p.write_text(HEADER + "".join(holes) + FOOTER, encoding="utf-8")
    return str(p)


@pytest.mark.parametrize("name,dia", [("", "0"), (None, "0"), ("", None), ("  ", ""), (None, "0.0")])
def test_unnamed_zero_diameter_entries_are_dropped(tmp_path, name, dia):
    path = _write(tmp_path, [_hole(1, "H1", 89), _hole(2, "H2", 89), _hole(21, name, dia, 0.5)])
    _n, _i, holes, _s = parse_xml(path)
    assert [h["id"] for h in holes] == ["1", "2"]


def test_named_zero_diameter_hole_keeps_fallback(tmp_path):
    path = _write(tmp_path, [_hole(1, "UnKnown", "0"), _hole(2, "H2", 102)])
    _n, _i, holes, _s = parse_xml(path)
    assert [h["id"] for h in holes] == ["1", "2"]
    assert holes[0]["diameter_mm"] == DEFAULT_DIAMETER_MM
    assert holes[0]["diameter_source"] == "fallback_zero"


def test_unnamed_hole_with_explicit_diameter_is_kept(tmp_path):
    path = _write(tmp_path, [_hole(1, "", 89), _hole(2, "H2", 89)])
    _n, _i, holes, _s = parse_xml(path)
    assert [h["id"] for h in holes] == ["1", "2"]


def test_plan_with_only_helper_entries_is_rejected(tmp_path):
    path = _write(tmp_path, [_hole(21, "", "0", 0.0), _hole(22, None, None, 0.5)])
    with pytest.raises(ValueError, match="aucun trou exploitable"):
        parse_xml(path)
