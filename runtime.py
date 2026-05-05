from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Iterable, Optional

from models import (
    ConditionKind,
    Edge,
    Node,
    QuestionGraph,
    StateRecord,
)


def _utcnow() -> datetime:
    return datetime.utcnow()


def select_edge(edges: list[Edge], answer: Any) -> Optional[Edge]:
    if not edges:
        return None
    non_default = [e for e in edges if e.condition.kind != ConditionKind.DEFAULT]
    default_edges = [e for e in edges if e.condition.kind == ConditionKind.DEFAULT]
    for edge in non_default:
        if edge.condition.matches(answer):
            return edge
    if default_edges:
        return default_edges[0]
    return None


def nodes_on_kept_path(graph: QuestionGraph, kept: list[StateRecord]) -> set[str]:
    seen: set[str] = {graph.start_node_id}
    cur = graph.start_node_id
    for rec in kept:
        seen.add(rec.node_id)
        edge = next((e for e in graph.edges if e.id == rec.edge_id), None)
        if edge is None:
            break
        seen.add(edge.target)
        cur = edge.target
    return seen


@dataclass
class GraphRuntime:
    graph: QuestionGraph
    history: list[StateRecord] = field(default_factory=list)
    current_node_id: Optional[str] = None

    def start(self) -> Node:
        self.history.clear()
        self.current_node_id = self.graph.start_node_id
        return self.graph.get_node(self.current_node_id)

    def peek_current(self) -> Node:
        if self.current_node_id is None:
            raise RuntimeError("session not started")
        return self.graph.get_node(self.current_node_id)

    def submit_answer(
        self,
        answer: Any,
        input_payload: Optional[dict[str, Any]] = None,
    ) -> Node:
        if self.current_node_id is None:
            raise RuntimeError("session not started")
        node = self.graph.get_node(self.current_node_id)
        if node.is_deleted:
            node.revive()
        for e in self.graph.edges:
            if e.source == self.current_node_id:
                e.revive()
        edges = self.graph.outgoing_edges(self.current_node_id)
        chosen = select_edge(edges, answer)
        if chosen is None:
            raise RuntimeError("no matching edge for answer")
        chosen.revive()
        tgt = self.graph.get_node(chosen.target)
        if tgt.is_deleted:
            tgt.revive()
        rec = StateRecord(
            node_id=self.current_node_id,
            input_payload=dict(input_payload or {}),
            answer=answer,
            edge_id=chosen.id,
        )
        self.history.append(rec)
        self.current_node_id = chosen.target
        self._raise_if_terminal_mandatory_unfulfilled()
        return self.graph.get_node(self.current_node_id)

    def _raise_if_terminal_mandatory_unfulfilled(self) -> None:
        if self.current_node_id is None:
            return
        if self.graph.outgoing_edges(self.current_node_id):
            return
        visited = set(self.path_node_ids())
        missing = self.graph.mandatory_missing(visited)
        if missing:
            ids = [n.id for n in missing]
            raise RuntimeError(f"mandatory questions not asked: {ids}")

    def rewind_to_history_index(self, keep_count: int, when: Optional[datetime] = None) -> Node:
        if keep_count < 0:
            raise ValueError("keep_count must be non-negative")
        if keep_count > len(self.history):
            raise ValueError("keep_count exceeds history length")
        stamp = when or _utcnow()
        removed = self.history[keep_count:]
        kept = self.history[:keep_count]
        if not kept:
            next_current = self.graph.start_node_id
        else:
            last_edge = next(
                (x for x in self.graph.edges if x.id == kept[-1].edge_id),
                None,
            )
            next_current = (
                last_edge.target if last_edge is not None else self.graph.start_node_id
            )
        kept_nodes = nodes_on_kept_path(self.graph, kept)
        for rec in removed:
            e = next((x for x in self.graph.edges if x.id == rec.edge_id), None)
            if e is not None:
                e.soft_delete(stamp)
            n = self.graph.nodes.get(rec.node_id)
            if n is not None and n.id not in kept_nodes:
                n.soft_delete(stamp)
            if e is not None:
                t = self.graph.nodes.get(e.target)
                if t is not None and t.id not in kept_nodes and t.id != next_current:
                    t.soft_delete(stamp)
        self.history = kept
        self.current_node_id = next_current
        for nid in kept_nodes:
            self.graph.nodes[nid].revive()
        for rec in kept:
            e = next((x for x in self.graph.edges if x.id == rec.edge_id), None)
            if e is not None:
                e.revive()
        return self.peek_current()

    def path_node_ids(self) -> list[str]:
        out: list[str] = [self.graph.start_node_id]
        for rec in self.history:
            e = next((x for x in self.graph.edges if x.id == rec.edge_id), None)
            if e is None:
                break
            out.append(e.target)
        return out
