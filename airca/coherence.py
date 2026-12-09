"""Coherence scoring for a cluster of views, claims and typed assertions.

This module makes the scoring rules written down in a cluster's
``coherence-map.yaml`` executable. A cluster is a small typed graph:

- nodes are views and claims, each with an activation in ``[0, 1]``
- edges are assertions with a predicate, a scope and a weight

Given an activation profile, the scorer applies the four rules from the
coherence map and reports where the tension is:

- ``contradicts``              -> ``weight * min(x_i, x_j)``
- ``partially_conflicts_with`` -> ``weight * min(x_i, x_j) * 0.5``
- ``depends_on``               -> ``weight * max(0, x_subject - x_object)``
- ``reinforces``               -> ``weight * x_i * x_j`` (a bonus, not a penalty)

What it does not do: it does not decide which view is true, it does not
iterate activations to a fixed point, and the numbers are only as good as
the hand-assigned weights in the cluster files.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

# Scopes that apply to every profile, whatever baseline it was built from.
SHARED_SCOPES = frozenset({"baseline.comparative.general", "baseline.ecumenical_minimum"})

# The scope whose contradictions count as boundary breaches rather than
# ordinary disagreement between traditions.
BOUNDARY_SCOPE = "baseline.ecumenical_minimum"

# How a baseline's verdict on a view becomes a starting activation.
# This mapping is a modelling choice, not part of the cluster data.
VERDICT_ACTIVATION: dict[str, float] = {
    "affirmed": 1.0,
    "permitted": 0.7,
    "disputed": 0.5,
    "rejected": 0.1,
    "false_doctrine": 0.0,
}

PENALTY_PREDICATES = frozenset({"contradicts", "partially_conflicts_with", "depends_on"})
KNOWN_PREDICATES = PENALTY_PREDICATES | {"reinforces"}


@dataclass(frozen=True)
class Assertion:
    id: str
    subject: str
    predicate: str
    object: str
    scope: str
    weight: float
    confidence: float = 1.0


@dataclass(frozen=True)
class Contribution:
    """One assertion's effect on the score, kept for the audit trail."""

    assertion_id: str
    predicate: str
    subject: str
    object: str
    scope: str
    value: float


@dataclass
class CoherenceReport:
    baseline: str
    activations: dict[str, float]
    cluster_tension: float = 0.0
    reinforcement: float = 0.0
    local_tension: dict[str, float] = field(default_factory=dict)
    boundary_alerts: list[Contribution] = field(default_factory=list)
    contributions: list[Contribution] = field(default_factory=list)

    @property
    def net_coherence(self) -> float:
        return self.reinforcement - self.cluster_tension

    def to_dict(self) -> dict[str, Any]:
        return {
            "baseline": self.baseline,
            "cluster_tension": round(self.cluster_tension, 4),
            "reinforcement": round(self.reinforcement, 4),
            "net_coherence": round(self.net_coherence, 4),
            "local_tension": {k: round(v, 4) for k, v in sorted(self.local_tension.items())},
            "boundary_alerts": [c.assertion_id for c in self.boundary_alerts],
            "activations": {k: round(v, 4) for k, v in sorted(self.activations.items())},
            "contributions": [
                {
                    "assertion": c.assertion_id,
                    "predicate": c.predicate,
                    "subject": c.subject,
                    "object": c.object,
                    "scope": c.scope,
                    "value": round(c.value, 4),
                }
                for c in self.contributions
            ],
        }


def _check_unit(name: str, value: float) -> float:
    value = float(value)
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be within [0, 1], got {value}")
    return value


def parse_assertions(raw: list[Mapping[str, Any]]) -> list[Assertion]:
    assertions: list[Assertion] = []
    for item in raw:
        predicate = item["predicate"]
        if predicate not in KNOWN_PREDICATES:
            raise ValueError(f"{item['id']}: unknown predicate '{predicate}'")
        assertions.append(
            Assertion(
                id=item["id"],
                subject=item["subject"],
                predicate=predicate,
                object=item["object"],
                scope=item["scope"],
                weight=_check_unit(f"{item['id']} weight", item["weight"]),
                confidence=_check_unit(f"{item['id']} confidence", item.get("confidence", 1.0)),
            )
        )
    return assertions


def applies(assertion: Assertion, baseline: str) -> bool:
    return assertion.scope == baseline or assertion.scope in SHARED_SCOPES


def baseline_activations(
    baseline: str,
    assessments: list[Mapping[str, Any]],
    assertions: list[Assertion],
    boundary_claims: list[str],
    overrides: Mapping[str, float] | None = None,
) -> dict[str, float]:
    """Build a starting activation profile for one baseline.

    Views start from the baseline's verdicts. Claims are not assessed in the
    cluster files, so they are derived: a boundary claim is fully active, and
    any other claim is as active as the most active view that depends on or
    reinforces it within this baseline's scope. Overrides are applied last, so
    a caller can model an agent that departs from its baseline.
    """

    entry = next((b for b in assessments if b["id"] == baseline), None)
    if entry is None:
        known = ", ".join(b["id"] for b in assessments)
        raise KeyError(f"unknown baseline '{baseline}'. Known baselines: {known}")

    activations: dict[str, float] = {}
    for item in entry["assessments"]:
        verdict = item["verdict"]
        if verdict not in VERDICT_ACTIVATION:
            raise ValueError(f"{baseline}: unknown verdict '{verdict}' for {item['view']}")
        activations[item["view"]] = VERDICT_ACTIVATION[verdict]

    overrides = {k: _check_unit(k, v) for k, v in (overrides or {}).items()}
    # View overrides must land before claims are derived from the views.
    for node, value in overrides.items():
        if node.startswith("view."):
            activations[node] = value

    for claim in boundary_claims:
        activations[claim] = 1.0
    for assertion in assertions:
        if not applies(assertion, baseline):
            continue
        if assertion.predicate not in {"depends_on", "reinforces"}:
            continue
        if assertion.object in boundary_claims or not assertion.object.startswith("claim."):
            continue
        source = activations.get(assertion.subject, 0.0)
        activations[assertion.object] = max(activations.get(assertion.object, 0.0), source)

    activations.update(overrides)
    return activations


def score(
    baseline: str,
    activations: Mapping[str, float],
    assertions: list[Assertion],
    alert_threshold: float = 0.25,
) -> CoherenceReport:
    """Apply the coherence-map scoring rules to one activation profile."""

    report = CoherenceReport(baseline=baseline, activations=dict(activations))
    for assertion in assertions:
        if not applies(assertion, baseline):
            continue
        x_subject = _check_unit(assertion.subject, activations.get(assertion.subject, 0.0))
        x_object = _check_unit(assertion.object, activations.get(assertion.object, 0.0))

        if assertion.predicate == "contradicts":
            value = assertion.weight * min(x_subject, x_object)
        elif assertion.predicate == "partially_conflicts_with":
            value = assertion.weight * min(x_subject, x_object) * 0.5
        elif assertion.predicate == "depends_on":
            value = assertion.weight * max(0.0, x_subject - x_object)
        else:  # reinforces
            value = assertion.weight * x_subject * x_object

        contribution = Contribution(
            assertion_id=assertion.id,
            predicate=assertion.predicate,
            subject=assertion.subject,
            object=assertion.object,
            scope=assertion.scope,
            value=value,
        )
        report.contributions.append(contribution)

        if assertion.predicate in PENALTY_PREDICATES:
            report.cluster_tension += value
            for node in (assertion.subject, assertion.object):
                report.local_tension[node] = report.local_tension.get(node, 0.0) + value
            if (
                assertion.predicate == "contradicts"
                and assertion.scope == BOUNDARY_SCOPE
                and value >= alert_threshold
            ):
                report.boundary_alerts.append(contribution)
        else:
            report.reinforcement += value

    return report


def _load_yaml(path: Path) -> Any:
    try:
        import yaml
    except ImportError as exc:  # pragma: no cover - exercised only without PyYAML
        raise SystemExit("Coherence scoring reads YAML. Install it with: pip install pyyaml") from exc
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def boundary_claims_from_map(coherence_map: Mapping[str, Any]) -> list[str]:
    for bundle in coherence_map.get("bundle_constraints", []):
        if bundle.get("scope") == BOUNDARY_SCOPE:
            return [m for m in bundle.get("members", []) if m.startswith("claim.")]
    return []


def score_cluster(
    cluster_dir: str | Path,
    baseline: str,
    overrides: Mapping[str, float] | None = None,
) -> CoherenceReport:
    """Load a cluster directory and score one baseline, with optional overrides."""

    root = Path(cluster_dir)
    assertions = parse_assertions(_load_yaml(root / "assertions.yaml")["assertions"])
    assessments = _load_yaml(root / "assessments.yaml")["baselines"]
    coherence_map = _load_yaml(root / "coherence-map.yaml")

    known_nodes = {a.subject for a in assertions} | {a.object for a in assertions}
    for node in overrides or {}:
        if node not in known_nodes:
            raise KeyError(f"override names a node no assertion mentions: {node}")

    activations = baseline_activations(
        baseline,
        assessments,
        assertions,
        boundary_claims_from_map(coherence_map),
        overrides,
    )
    return score(baseline, activations, assertions)
