from __future__ import annotations

from models import Condition, ConditionKind, Edge, Node, QuestionGraph
from runtime import GraphRuntime


def build_demo_graph() -> QuestionGraph:
    nodes = {
        "q1": Node("q1", "Do you have a fever?", mandatory=True),
        "q2": Node("q2", "What is your temperature (C)?"),
        "q3": Node("q3", "Any cough?"),
        "q4": Node("q4", "Follow-up: duration of fever (days)?"),
        "q5": Node("q5", "General wellness check complete.", mandatory=True),
    }
    edges = [
        Edge("e1_yes", "q1", "q2", Condition(ConditionKind.EQUALS, value=True)),
        Edge("e1_no", "q1", "q3", Condition(ConditionKind.DEFAULT)),
        Edge("e2_high", "q2", "q4", Condition(ConditionKind.GREATER_EQUAL, value=38.0)),
        Edge("e2_low", "q2", "q3", Condition(ConditionKind.LESS_THAN, value=38.0)),
        Edge("e4_done", "q4", "q5", Condition(ConditionKind.DEFAULT)),
        Edge("e3_loop", "q3", "q1", Condition(ConditionKind.EQUALS, value="recheck")),
        Edge("e3_done", "q3", "q5", Condition(ConditionKind.DEFAULT)),
    ]
    return QuestionGraph(nodes=nodes, edges=edges, start_node_id="q1")


def build_skip_followup_graph() -> QuestionGraph:
    nodes = {
        "a1": Node("a1", "Do you have any known allergies?", mandatory=True),
        "a2": Node("a2", "Follow-up: list your main allergens."),
        "a3": Node("a3", "Do you take any daily medications?", mandatory=True),
        "a4": Node("a4", "Screening complete.", mandatory=True),
    }
    edges = [
        Edge("a1_yes", "a1", "a2", Condition(ConditionKind.EQUALS, value=True)),
        Edge("a1_no", "a1", "a3", Condition(ConditionKind.DEFAULT)),
        Edge("a2_done", "a2", "a3", Condition(ConditionKind.DEFAULT)),
        Edge("a3_done", "a3", "a4", Condition(ConditionKind.DEFAULT)),
    ]
    return QuestionGraph(nodes=nodes, edges=edges, start_node_id="a1")


def main() -> None:
    g = build_demo_graph()
    rt = GraphRuntime(g)
    n = rt.start()
    print("start:", n.id, n.question)
    n = rt.submit_answer(True, {"locale": "en"})
    print("after fever=yes:", n.id, n.question)
    n = rt.submit_answer(39.2)
    print("after temp=39.2:", n.id, n.question)
    n = rt.submit_answer(3)
    print("after duration=3:", n.id, n.question)
    print("history:", [(h.node_id, h.answer, h.edge_id) for h in rt.history])
    print("soft-deleted edges:", [e.id for e in g.edges if e.is_deleted])
    print("--- rewind to re-answer temperature ---")
    n = rt.rewind_to_history_index(1)
    print("current after rewind:", n.id, n.question)
    print("history len:", len(rt.history))
    print("soft-deleted edges:", [e.id for e in g.edges if e.is_deleted])
    n = rt.submit_answer(37.0)
    print("after temp=37 (default branch to cough):", n.id, n.question)
    n = rt.submit_answer("recheck")
    print("loop back to q1:", n.id, n.question)
    print("path:", rt.path_node_ids())
    print()
    print("=== skip follow-up, later questions still run ===")
    g2 = build_skip_followup_graph()
    rt2 = GraphRuntime(g2)
    n2 = rt2.start()
    print("start:", n2.id, n2.question)
    n2 = rt2.submit_answer(False)
    print("after allergies=no (no a2 follow-up):", n2.id, n2.question)
    n2 = rt2.submit_answer(True)
    print("after medications=yes:", n2.id, n2.question)
    print("visited order:", rt2.path_node_ids())
    print("history:", [(h.node_id, h.answer, h.edge_id) for h in rt2.history])
    never = [nid for nid in g2.nodes if nid not in set(rt2.path_node_ids())]
    print("nodes never visited:", never)
    print("mandatory on path:", [nid for nid in rt2.path_node_ids() if g2.nodes[nid].mandatory])


if __name__ == "__main__":
    main()
