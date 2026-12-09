from pathlib import Path

import pytest

from airca.coherence import Assertion, parse_assertions, score, score_cluster

CLUSTER = Path(__file__).resolve().parents[1] / "docs/fractal-ontology/framework/first-doctrinal-cluster"
BASELINES = [
    "baseline.reformed_confessional",
    "baseline.catholic_tridentine",
    "baseline.ecumenical_minimum",
]
FORENSIC = "view.justification.forensic_imputation"
INFUSED = "view.justification.infused_righteousness"
ANTINOMIAN = "view.justification.antinomian_distortion"
FAITH_INSTRUMENTAL = "claim.justification.faith_is_instrumental"


def _assertion(predicate: str, weight: float = 0.8, scope: str = "baseline.comparative.general") -> Assertion:
    return Assertion(id="a.1", subject="view.s", predicate=predicate, object="view.o", scope=scope, weight=weight)


def test_scoring_rules_match_the_coherence_map():
    x = {"view.s": 0.9, "view.o": 0.4}
    assert score("b", x, [_assertion("contradicts")]).cluster_tension == pytest.approx(0.8 * 0.4)
    assert score("b", x, [_assertion("partially_conflicts_with")]).cluster_tension == pytest.approx(0.8 * 0.4 * 0.5)
    assert score("b", x, [_assertion("depends_on")]).cluster_tension == pytest.approx(0.8 * 0.5)
    report = score("b", x, [_assertion("reinforces")])
    assert report.cluster_tension == 0.0
    assert report.reinforcement == pytest.approx(0.8 * 0.9 * 0.4)


def test_satisfied_dependency_costs_nothing():
    assert score("b", {"view.s": 0.3, "view.o": 0.9}, [_assertion("depends_on")]).cluster_tension == 0.0


def test_assertions_outside_the_baseline_scope_are_ignored():
    other = _assertion("contradicts", scope="baseline.other")
    assert score("baseline.mine", {"view.s": 1.0, "view.o": 1.0}, [other]).contributions == []


def test_unknown_predicate_and_out_of_range_weight_are_rejected():
    base = {"id": "a", "subject": "s", "object": "o", "scope": "x", "weight": 0.5}
    with pytest.raises(ValueError):
        parse_assertions([{**base, "predicate": "sort_of_disagrees"}])
    with pytest.raises(ValueError):
        parse_assertions([{**base, "predicate": "contradicts", "weight": 1.5}])


@pytest.mark.parametrize("baseline", BASELINES)
def test_no_baseline_breaches_the_shared_boundary(baseline):
    assert score_cluster(CLUSTER, baseline).boundary_alerts == []


@pytest.mark.parametrize("baseline", ["baseline.reformed_confessional", "baseline.catholic_tridentine"])
def test_confessional_baselines_are_internally_coherent(baseline):
    assert score_cluster(CLUSTER, baseline).cluster_tension < 0.25


def test_ecumenical_baseline_carries_tension_because_it_permits_rival_views():
    # "Permitted" is not "held": a profile that gives weight to two views that
    # contradict each other is strained, and the report says where.
    report = score_cluster(CLUSTER, "baseline.ecumenical_minimum")
    penalties = [c for c in report.contributions if c.predicate != "reinforces"]
    top = max(penalties, key=lambda c: c.value)
    assert top.assertion_id == "assertion.justification.001"
    assert top.scope == "baseline.comparative.general"
    assert top.value > report.cluster_tension / 2


def test_holding_two_contradicting_views_raises_tension():
    calm = score_cluster(CLUSTER, "baseline.reformed_confessional")
    strained = score_cluster(CLUSTER, "baseline.reformed_confessional", {INFUSED: 1.0})
    assert strained.cluster_tension > calm.cluster_tension + 0.5
    assert strained.local_tension[FORENSIC] > calm.local_tension.get(FORENSIC, 0.0)


def test_dropping_a_claim_a_view_depends_on_raises_tension():
    calm = score_cluster(CLUSTER, "baseline.reformed_confessional")
    strained = score_cluster(CLUSTER, "baseline.reformed_confessional", {FAITH_INSTRUMENTAL: 0.1})
    assert strained.cluster_tension == pytest.approx(calm.cluster_tension + 0.89 * 0.9)


@pytest.mark.parametrize("baseline", BASELINES)
def test_antinomian_view_breaches_the_shared_boundary(baseline):
    report = score_cluster(CLUSTER, baseline, {ANTINOMIAN: 0.9})
    assert [c.assertion_id for c in report.boundary_alerts] == ["assertion.justification.010"]


def test_unknown_baseline_and_unknown_override_are_rejected():
    with pytest.raises(KeyError):
        score_cluster(CLUSTER, "baseline.does_not_exist")
    with pytest.raises(KeyError):
        score_cluster(CLUSTER, "baseline.ecumenical_minimum", {"view.justification.typo": 1.0})
