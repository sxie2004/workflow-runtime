from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Optional


class ConditionKind(Enum):
    EQUALS = "equals"
    IN_SET = "in_set"
    DEFAULT = "default"
    CUSTOM = "custom"
    GREATER_EQUAL = "greater_equal"
    LESS_THAN = "less_than"


@dataclass
class Condition:
    kind: ConditionKind
    value: Any = None
    values: frozenset[Any] = field(default_factory=frozenset)
    predicate: Optional[Callable[[Any], bool]] = None

    def matches(self, answer: Any) -> bool:
        if self.kind == ConditionKind.DEFAULT:
            return True
        if self.kind == ConditionKind.EQUALS:
            return answer == self.value
        if self.kind == ConditionKind.IN_SET:
            return answer in self.values
        if self.kind == ConditionKind.CUSTOM:
            if self.predicate is None:
                return False
            return bool(self.predicate(answer))
        if self.kind == ConditionKind.GREATER_EQUAL:
            try:
                return float(answer) >= float(self.value)  # type: ignore[arg-type]
            except (TypeError, ValueError):
                return False
        if self.kind == ConditionKind.LESS_THAN:
            try:
                return float(answer) < float(self.value)  # type: ignore[arg-type]
            except (TypeError, ValueError):
                return False
        return False


@dataclass
class Node:
    id: str
    question: str
    mandatory: bool = False
    deleted_at: Optional[datetime] = None

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def soft_delete(self, when: Optional[datetime] = None) -> None:
        if self.deleted_at is None:
            self.deleted_at = when or datetime.utcnow()

    def revive(self) -> None:
        self.deleted_at = None


@dataclass
class Edge:
    id: str
    source: str
    target: str
    condition: Condition
    deleted_at: Optional[datetime] = None

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def soft_delete(self, when: Optional[datetime] = None) -> None:
        if self.deleted_at is None:
            self.deleted_at = when or datetime.utcnow()

    def revive(self) -> None:
        self.deleted_at = None


@dataclass
class QuestionGraph:
    nodes: dict[str, Node]
    edges: list[Edge]
    start_node_id: str

    def get_node(self, node_id: str) -> Node:
        return self.nodes[node_id]

    def outgoing_edges(self, node_id: str) -> list[Edge]:
        return [e for e in self.edges if e.source == node_id and not e.is_deleted]

    def mandatory_missing(self, visited_node_ids: set[str]) -> list[Node]:
        return [
            n
            for n in self.nodes.values()
            if n.mandatory and not n.is_deleted and n.id not in visited_node_ids
        ]


@dataclass
class StateRecord:
    node_id: str
    input_payload: dict[str, Any]
    answer: Any
    edge_id: str
    at: datetime = field(default_factory=datetime.utcnow)
