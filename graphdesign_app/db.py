"""Two small helpers for AuraDB."""
from neo4j import GraphDatabase


def get_driver(uri, user, password):
    return GraphDatabase.driver(uri, auth=(user, password))


def run(driver, database, query, params=None):
    with driver.session(database=database) as session:
        return list(session.run(query, params or {}))


def counts(driver, database):
    # Same as phase3.ipynb "Inspect Graph Size" cell.
    nodes = run(driver, database, "MATCH (n) RETURN count(n) AS count")[0]["count"]
    edges = run(driver, database, "MATCH ()-[r]->() RETURN count(r) AS count")[0]["count"]
    return nodes, edges
