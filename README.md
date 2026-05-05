# workflow-runtime

Small Python library for running **directed question graphs**: nodes are questions, edges are transitions chosen by comparing the user’s answer to each edge’s `Condition`. The runtime keeps **history**, supports **rewind** (soft-deleting discarded branches), and can **enforce mandatory nodes** before ending on a terminal node.

## Layout

| File | Role |
|------|------|
| `models.py` | `QuestionGraph`, `Node`, `Edge`, `Condition` / `ConditionKind`, `StateRecord` |
| `runtime.py` | `GraphRuntime` — `start`, `submit_answer`, `rewind_to_history_index`, `path_node_ids` |
| `main.py` | Demo graphs and a CLI walkthrough |

## Model overview

- **Nodes** — `id`, `question`, optional `mandatory`. Nodes and edges can be **soft-deleted** (`deleted_at`) and **revived** when the path changes after a rewind.
- **Edges** — `source` → `target` with a `Condition`: `EQUALS`, `IN_SET`, `DEFAULT`, `CUSTOM` (predicate), `GREATER_EQUAL`, `LESS_THAN`. Outgoing edges for a node are evaluated in order; non-`DEFAULT` matches win; otherwise the first `DEFAULT` edge is used.
- **Graph** — `nodes` dict, `edges` list, `start_node_id`. `mandatory_missing(visited)` lists mandatory nodes not yet on the visited set.
- **Runtime** — After each `submit_answer`, if the current node has no outgoing edges, the runtime raises if any mandatory node was never visited.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run the demo

```bash
python main.py
```

The demo exercises branching, numeric thresholds, a loop edge, rewind, and a second graph where skipping a follow-up still reaches later mandatory questions.

## Tests

`pytest.ini` sets `pythonpath = .` so imports resolve. There are no test modules in the repository yet; after adding `test_*.py` files, run:

```bash
pytest
```
