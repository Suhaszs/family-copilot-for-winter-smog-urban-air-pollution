from backend.rules.aqi import classify_pm25
from backend.rules.exposure import cigarette_equivalent, exposure_after_action
from backend.rules.purifier import required_cadr
from backend.rules.window import cleanest_window
from backend.rules.transport import compare_transport
from backend.rules.vulnerability import score_member


def test_aqi_boundary_60_vs_61():
    assert classify_pm25(60)["category"] == "Satisfactory"
    assert classify_pm25(61)["category"] == "Moderate"


def test_cigarette_equivalent_known_input():
    assert cigarette_equivalent([(22, 24)]) == 1.0


def test_exposure_after_action_reduces():
    base = cigarette_equivalent([(100, 24)])
    after = exposure_after_action([(100, 24)], 0.6)
    assert after < base


def test_required_cadr():
    assert required_cadr(40, 5) == 120.0


def test_cleanest_window_picks_lowest():
    hourly = [{"hour": 0, "pm25": 200}, {"hour": 1, "pm25": 180},
              {"hour": 2, "pm25": 40}, {"hour": 3, "pm25": 35}]
    r = cleanest_window(hourly, window_size=2)
    assert r["cleanest"]["start_hour"] == 2


def test_transport_ranking():
    r = compare_transport(10, 100)
    metro = next(x for x in r if x["mode"] == "metro")
    car = next(x for x in r if x["mode"] == "car")
    assert metro["co2_kg"] < car["co2_kg"]


def test_vulnerability():
    assert score_member(3, ["asthma"]) == 70
    assert score_member(30, []) == 0
