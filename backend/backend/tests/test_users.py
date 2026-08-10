import pytest

pytestmark = pytest.mark.asyncio


async def test_search_history_log_and_list(authed_client):
    client, user_id, headers = authed_client

    r = await client.post(
        f"/api/v1/users/{user_id}/history", json={"search_query": "graph databases"}, headers=headers
    )
    assert r.status_code == 201
    assert r.json()["search_query"] == "graph databases"

    r = await client.get(f"/api/v1/users/{user_id}/history", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) == 1


async def test_knowledge_score_upsert_and_status_derivation(authed_client):
    client, user_id, headers = authed_client

    # Below 80 -> in_progress (per default thresholding in user_service)
    r = await client.post(
        f"/api/v1/users/{user_id}/knowledge",
        json={"topic_id": "python-loops", "score": 40},
        headers=headers,
    )
    assert r.status_code == 201
    assert r.json()["status"] == "in_progress"

    # Re-upsert same topic with score >= 80 -> completed, and it should
    # update the existing row rather than create a second one.
    r = await client.post(
        f"/api/v1/users/{user_id}/knowledge",
        json={"topic_id": "python-loops", "score": 90},
        headers=headers,
    )
    assert r.status_code == 201
    assert r.json()["status"] == "completed"

    r = await client.get(f"/api/v1/users/{user_id}/progress", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["score"] == 90


async def test_bookmarks_crud(authed_client):
    client, user_id, headers = authed_client

    r = await client.post(
        f"/api/v1/users/{user_id}/bookmarks", json={"topic_id": "neo4j-basics"}, headers=headers
    )
    assert r.status_code == 201

    r = await client.get(f"/api/v1/users/{user_id}/bookmarks", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["topic_id"] == "neo4j-basics"

    r = await client.delete(f"/api/v1/users/{user_id}/bookmarks/neo4j-basics", headers=headers)
    assert r.status_code == 204

    r = await client.delete(f"/api/v1/users/{user_id}/bookmarks/neo4j-basics", headers=headers)
    assert r.status_code == 404  # already removed
