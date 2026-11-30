"""Follow-ups to the judge's-eye pass (docs/streams/d-judge-pass-log.md, "Fixed afterwards"): sizes in
feet (#13), "a wheel with no groove" (built WITH the groove, and nothing said), FEA Suggest on a
threaded part (#51), and suggestion chips for the five part types that had none."""
import pytest

from forge.ai import RuleInterpreter
from forge.spec import default_spec

R = RuleInterpreter()


def updates(msg, cur=None):
    r = R.interpret(msg, cur, [])
    return {u.name: u.value for u in r.action.param_updates}, r


@pytest.mark.parametrize("msg,name,mm", [
    ("a 1-foot long mounting plate", "length", 304.8),
    ("a plate 1 foot long and 6 inches wide", "length", 304.8),
    ("a 2 ft long mounting plate", "length", 609.6),
])
def test_feet_are_read_as_twelve_inches(msg, name, mm):
    u, r = updates(msg)
    assert u[name] == pytest.approx(mm)


@pytest.mark.parametrize("msg", ["a bracket 3 feet tall", "a bracket three feet tall", "a bracket 2 ft tall"])
def test_a_size_in_feet_past_the_limit_is_refused_with_the_limit(msg):
    u, r = updates(msg)
    assert u["upright_height"] > 500
    assert any("≤ 500 mm" in e for e in r.errors), r.errors
    assert not any("feet" in a for a in r.action.assumptions)  # no longer "not understood"


def test_words_ending_in_ft_are_not_feet():
    u, _ = updates("a shaft coupler from 5 mm to 8 mm")
    assert u == {"bore_a_diameter": 5.0, "bore_b_diameter": 8.0}


@pytest.mark.parametrize("msg", ["a wheel with no groove", "a wheel without a groove", "a wheel with no tire groove",
                                 "a wheel without grooves"])
def test_a_wheel_with_no_groove_has_none(msg):
    u, r = updates(msg)
    assert u["tire_groove"] is False and "no tire groove" in r.action.explanation
    assert "traction_grooves" not in u  # the default wheel has none to remove


def test_no_grooves_on_a_wheel_with_both_removes_both():
    cur = default_spec("wheel")
    cur["params"].update(tire_groove=True, traction_grooves=24)
    u, _ = updates("no grooves", cur)
    assert u == {"tire_groove": False, "traction_grooves": 0}
    u, _ = updates("no groove", cur)  # singular: the tire groove; traction grooves are named as such
    assert u == {"tire_groove": False}


def test_fea_suggest_on_a_threaded_part_says_fea_is_not_offered():
    """Suggest proposed faces on a bolt, then Run refused (judge-pass log #51): it now refuses first,
    with the same sentence."""
    from forge import fea
    from forge.engine import DesignError

    with pytest.raises(DesignError) as e:
        fea.suggest(default_spec("threaded_fastener"))
    assert "real threads" in str(e.value)
    assert fea.suggest(default_spec("bracket"))["fixtures"]  # unthreaded parts unchanged


NEW_CHIP_TYPES = ("motor_mount", "sheet_metal_bracket", "snap_fit", "hinge", "standoff")


@pytest.mark.parametrize("tid", NEW_CHIP_TYPES)
def test_the_new_chips_build_without_a_failed_check(tid):
    """test_parser_corpus checks every chip parses; these also build, with no check failing."""
    from forge.engine import build_design
    from test_parser_corpus import _ui_chips

    chips = _ui_chips()[tid]
    assert 3 <= len(chips) <= 6
    for chip in chips:
        r = R.interpret(chip, default_spec(tid), [])
        assert r.action.action == "modify" and r.changes and not r.errors, (chip, r.action.explanation)
        b = build_design(r.spec)
        fails = [c["title"] for c in b["analysis"]["checks"] if c["status"] == "fail"]
        assert not fails, (chip, fails)


@pytest.mark.parametrize("tid,msg,param", [
    ("wheel", "make the hub wider", "hub_diameter"),          # a wider round hub: a bigger diameter
    ("wheel", "make the hub thicker", "hub_diameter"),
    ("wheel", "make the web thicker", "web_thickness"),
    ("bracket", "make the gusset thicker", "gusset_thickness"),  # was the plate's thickness (log #68)
    ("motor_mount", "make the gussets thicker", "gusset_thickness"),
    ("motor_mount", "make the shaft thicker", "shaft_diameter"),
    ("motor_mount", "make the shaft longer", "shaft_length"),
    ("hinge", "make the pin thicker", "pin_diameter"),
    ("hinge", "make the leaves thicker", "thickness"),         # not the leaf WIDTH
    ("timing_pulley", "make the hub longer", "hub_length"),
    ("standoff", "make the stud longer", "stud_length"),
])
def test_a_named_part_changes_the_size_the_word_is_about(tid, msg, param):
    u, r = updates(msg, default_spec(tid))
    changed = {k for k in u if k != "gusset"}  # "the gusset" on a bracket without one also turns it on
    assert changed == {param}, (msg, u, r.action.explanation)


def test_make_the_hub_longer_changes_the_hub_extension_not_its_diameter():
    """It grew the hub's DIAMETER by 25 % (judge-pass log #68)."""
    cur = default_spec("wheel")
    u, r = updates("make the hub longer", cur)
    assert u == {} and r.action.action == "clarify"           # 25 % of 0 mm is still 0: say so
    assert "Hub extension is 0 mm" in r.action.explanation and "Params" in r.action.explanation
    cur["params"]["hub_extension"] = 4.0
    u, _ = updates("make the hub longer", cur)
    assert u == {"hub_extension": 5.0}
