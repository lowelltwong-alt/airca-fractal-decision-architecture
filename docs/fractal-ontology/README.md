# Fractal Ontology

Taxonomy says what a thing is. Ontology says how it relates to other things.
A fractal ontology uses the same small set of relationship types at every level
of a system (enterprise, team, workflow, document, issue, task), so that context
survives when you move between levels.

The idea is only useful if it can be written down and checked. This node
therefore has four parts, from most to least concrete:

| Part | Where | What it is |
| --- | --- | --- |
| Worked example | [`framework/first-doctrinal-cluster/`](framework/first-doctrinal-cluster/README.md) | One real question modelled as views, claims, typed assertions and tradition-scoped assessments |
| Executable scoring | [`airca/coherence.py`](../../airca/coherence.py) | Applies the cluster's scoring rules and reports where a profile is in tension with itself |
| Core schema | [`framework/`](../../framework/README.md) | Domain-neutral classes, edges and SHACL shapes the example is built from |
| Concept notes | [`notes-v1.md`](notes-v1.md), [`lineage.md`](lineage.md) | The reasoning and the sources |

## The model in one paragraph

A cluster is a small typed graph. Nodes are **views** (positions on a question)
and **claims** (things a view relies on). Edges are **assertions** with a
predicate (`contradicts`, `partially_conflicts_with`, `depends_on`,
`reinforces`), a weight, a confidence and a **scope** that says which baseline
the assertion holds under. A **baseline** assigns each view a verdict. Nothing
in the core says which view is true. The graph only records how positions
relate, under whose rules.

## Run it

```bash
pip install -e .
airca coherence --baseline baseline.reformed_confessional
airca coherence --baseline baseline.reformed_confessional \
  --set view.justification.infused_righteousness=1.0
```

The first command scores a baseline as written. The second models an agent that
keeps the Reformed baseline but also fully holds a view that baseline rejects.
Cluster tension rises from about 0.22 to about 1.05, and the report names the
assertion responsible.

## What the scoring shows, and what it does not

- Each confessional baseline scores as internally coherent (tension under 0.25).
- The ecumenical baseline scores as strained (about 0.96), because it *permits*
  two views that contradict each other and the scorer turns "permitted" into a
  0.7 activation. That is a real limit of mapping verdicts onto one activation
  number: permitting a view is not the same as holding it. It is recorded here
  as an open design question, not tuned away.
- Holding the antinomian view at 0.9 raises a boundary alert under every
  baseline, which is what the shared boundary bundle is for.
- Weights and confidences are hand-assigned by one author. The scores rank
  profiles against each other inside one cluster. They are not calibrated and
  mean nothing across clusters.
- Activations are scored once. The propagation loop described in
  `coherence-map.yaml` is not implemented.

## Why the same shape repeats

The cluster uses theology because the domain is dense and its disagreements are
well documented. The same node and edge types carry a launch decision in
[`pilots/secular-ai-safety-launch/`](../../pilots/secular-ai-safety-launch/README.md):
three launch options as views, evaluation and safety findings as sourced
assertions. That reuse across domain and level is the "fractal" claim, stated as
something a reader can inspect.
