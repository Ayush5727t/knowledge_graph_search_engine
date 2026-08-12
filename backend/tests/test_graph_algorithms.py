"""
Unit tests for the pure-logic parts of Phase 4's graph algorithms —
specifically Kahn's algorithm (Topological Sort), which doesn't need a
live Neo4j connection to test since it's separated out as a standalone
function. BFS/DFS/Shortest Path/etc. are tested at the route level in
test_algorithms_routes.py using stub services (they need a real graph
to test meaningfully, which isn't available in this environment).
"""
import pytest

from app.services.graph_algorithms_service import kahn_topological_sort


def test_simple_dag_order_respects_all_edges():
    node_ids = {"a", "b", "c", "d"}
    edges = [("a", "b"), ("b", "d"), ("a", "c"), ("c", "d")]

    order = kahn_topological_sort(node_ids, edges)

    assert set(order) == node_ids
    position = {node: i for i, node in enumerate(order)}
    for source, target in edges:
        assert position[source] < position[target]


def test_diamond_shape_with_isolated_node():
    node_ids = {"x", "y", "z", "w", "isolated"}
    edges = [("x", "y"), ("x", "z"), ("y", "w"), ("z", "w")]

    order = kahn_topological_sort(node_ids, edges)

    assert len(order) == 5
    assert "isolated" in order
    position = {node: i for i, node in enumerate(order)}
    for source, target in edges:
        assert position[source] < position[target]


def test_cycle_raises_value_error():
    node_ids = {"a", "b", "c"}
    edges = [("a", "b"), ("b", "c"), ("c", "a")]  # a -> b -> c -> a

    with pytest.raises(ValueError, match="cycle"):
        kahn_topological_sort(node_ids, edges)


def test_self_loop_raises_value_error():
    node_ids = {"a"}
    edges = [("a", "a")]

    with pytest.raises(ValueError, match="cycle"):
        kahn_topological_sort(node_ids, edges)


def test_empty_graph_returns_empty_order():
    assert kahn_topological_sort(set(), []) == []


def test_nodes_with_no_edges_all_appear():
    node_ids = {"a", "b", "c"}
    order = kahn_topological_sort(node_ids, [])
    assert set(order) == node_ids


def test_linear_chain_exact_order():
    node_ids = {"1", "2", "3", "4"}
    edges = [("1", "2"), ("2", "3"), ("3", "4")]

    order = kahn_topological_sort(node_ids, edges)

    # A linear chain has exactly one valid order.
    assert order == ["1", "2", "3", "4"]
