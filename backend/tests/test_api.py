def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_auth_register_login_logout_flow(client):
    reg = client.post(
        "/api/auth/register",
        json={"username": "shreyshi", "email": "shreyshi@example.com", "password": "password123"},
    )
    assert reg.status_code == 201
    token = reg.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Duplicate registration fails
    dup = client.post(
        "/api/auth/register",
        json={"username": "shreyshi", "email": "shreyshi@example.com", "password": "password123"},
    )
    assert dup.status_code == 409

    # /me succeeds with valid token
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.get_json()["user"]["username"] == "shreyshi"

    # Logout revokes token
    logout = client.post("/api/auth/logout", headers=headers)
    assert logout.status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401

    # Login issues fresh valid token
    login = client.post(
        "/api/auth/login",
        json={"identifier": "shreyshi", "password": "password123"},
    )
    assert login.status_code == 200
    new_token = login.get_json()["token"]
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_token}"}).status_code == 200


def test_questions_crud_search_and_tag_filter(client, register_user):
    _, alice_headers = register_user("alice", "alice@example.com")
    _, bob_headers = register_user("bob", "bob@example.com")

    create_resp = client.post(
        "/api/questions",
        headers=alice_headers,
        json={
            "title": "How to configure Flask with SQLAlchemy?",
            "body": "Looking for the recommended app factory pattern using Flask and SQLAlchemy.",
            "tags": ["python", "flask", "sqlalchemy"],
        },
    )
    assert create_resp.status_code == 201
    q_id = create_resp.get_json()["question"]["id"]

    # Non-author cannot edit or delete
    assert (
        client.put(
            f"/api/questions/{q_id}",
            headers=bob_headers,
            json={"title": "Edited by someone else"},
        ).status_code
        == 403
    )
    assert client.delete(f"/api/questions/{q_id}", headers=bob_headers).status_code == 403

    # Search and tag filter
    res = client.get("/api/questions?q=SQLAlchemy&tag=flask")
    assert res.status_code == 200
    assert res.get_json()["total"] == 1

    miss = client.get("/api/questions?tag=docker")
    assert miss.status_code == 200
    assert miss.get_json()["total"] == 0

    # Author edits and deletes
    upd = client.put(
        f"/api/questions/{q_id}",
        headers=alice_headers,
        json={
            "title": "How to configure Flask with SQLAlchemy cleanly?",
            "body": "Updated body explaining SQLite for dev and PostgreSQL for production.",
            "tags": ["python", "flask"],
        },
    )
    assert upd.status_code == 200
    assert upd.get_json()["question"]["tags"] == ["flask", "python"]

    assert client.delete(f"/api/questions/{q_id}", headers=alice_headers).status_code == 200
    assert client.get(f"/api/questions/{q_id}").status_code == 404


def test_answers_accept_and_voting(client, register_user):
    _, alice_headers = register_user("alice", "alice@example.com")
    _, bob_headers = register_user("bob", "bob@example.com")

    q = client.post(
        "/api/questions",
        headers=alice_headers,
        json={
            "title": "How to handle JWT auth in React Vite?",
            "body": "Where should I attach the Authorization header when calling Flask endpoints?",
            "tags": ["react", "jwt"],
        },
    ).get_json()["question"]
    q_id = q["id"]

    # Bob answers
    ans_resp = client.post(
        f"/api/questions/{q_id}/answers",
        headers=bob_headers,
        json={"body": "Create a small fetch wrapper that reads the JWT token and sets Authorization Bearer."},
    )
    assert ans_resp.status_code == 201
    a_id = ans_resp.get_json()["answer"]["id"]

    # Bob cannot accept his own answer on Alice's question
    assert client.post(f"/api/answers/{a_id}/accept", headers=bob_headers).status_code == 403

    # Alice accepts Bob's answer
    acc = client.post(f"/api/answers/{a_id}/accept", headers=alice_headers)
    assert acc.status_code == 200
    assert acc.get_json()["accepted_answer_id"] == a_id

    # Voting: upvote -> switch to downvote -> toggle off (one vote per user)
    v1 = client.post(f"/api/questions/{q_id}/vote", headers=bob_headers, json={"value": 1})
    assert v1.status_code == 200
    assert v1.get_json() == {"vote_score": 1, "user_vote": 1}

    v2 = client.post(f"/api/questions/{q_id}/vote", headers=bob_headers, json={"value": -1})
    assert v2.status_code == 200
    assert v2.get_json() == {"vote_score": -1, "user_vote": -1}

    v3 = client.post(f"/api/questions/{q_id}/vote", headers=bob_headers, json={"value": -1})
    assert v3.status_code == 200
    assert v3.get_json() == {"vote_score": 0, "user_vote": 0}

    # Answer voting
    av = client.post(f"/api/answers/{a_id}/vote", headers=alice_headers, json={"value": 1})
    assert av.status_code == 200
    assert av.get_json() == {"vote_score": 1, "user_vote": 1}

    # Deleting accepted answer clears accepted_answer_id
    assert client.delete(f"/api/answers/{a_id}", headers=bob_headers).status_code == 200
    detail = client.get(f"/api/questions/{q_id}").get_json()
    assert detail["question"]["accepted_answer_id"] is None


def test_ml_endpoints_similar_and_suggest_tags(client, register_user):
    _, alice_headers = register_user("alice", "alice@example.com")
    client.post(
        "/api/questions",
        headers=alice_headers,
        json={
            "title": "How to fix CORS issues between React Vite and Flask?",
            "body": "My React frontend running on Vite gets blocked by CORS policy calling Flask.",
            "tags": ["react", "vite", "flask"],
        },
    )

    sim = client.get("/api/similar?title=React+Vite+CORS+error+with+Flask")
    assert sim.status_code == 200
    matches = sim.get_json()["similar_questions"]
    assert len(matches) == 1
    assert matches[0]["similarity"] > 0.1

    tags_resp = client.post(
        "/api/suggest-tags",
        json={
            "title": "Deploying PostgreSQL and Flask API in Docker Compose",
            "body": "Using SQLAlchemy and PyJWT authentication",
        },
    )
    assert tags_resp.status_code == 200
    suggested = tags_resp.get_json()["tags"]
    assert "docker" in suggested
    assert "flask" in suggested
