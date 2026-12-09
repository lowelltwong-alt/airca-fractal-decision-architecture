# Task Handoff: T830 (executable coherence scoring)

- task_id: T830
- agent: claude (claude-fable-5-2)
- status: complete_pending_review

## What changed

- `airca/coherence.py`: applies the four scoring rules from the justification cluster's
  `coherence-map.yaml` to an activation profile and reports cluster tension, local tension,
  reinforcement and boundary alerts. No cluster data file was edited.
- `airca coherence` CLI command with `--baseline` and `--set NODE=VALUE` overrides.
- `tests/test_coherence.py`: 16 cases covering the rules, scoping, input checks and the real cluster.
- `docs/fractal-ontology/README.md`: rewritten around the worked example, the run commands and
  the limits of the scoring. The long-form notes stay in `notes-v1.md`.
- `pyproject.toml`: `readme` pointed at a file that does not exist; now `README.md`. Adds PyYAML.
- Removed the draft forum post at the repository root. README wording made plainer.

## Open questions for the owner

- The verdict-to-activation mapping (`affirmed` 1.0, `permitted` 0.7, `disputed` 0.5,
  `rejected` 0.1, `false_doctrine` 0.0) is a modelling choice made in this task.
- The ecumenical baseline scores as strained because it permits rival views. Decide whether
  "permitted" should carry activation at all.
- Propagation to a fixed point is described in the coherence map and is not implemented.

## Validation

- `pytest`: 18 passed.
- `python scripts/validate_repo.py`: passed.
- `airca demo --output-dir output`: generated both files.
