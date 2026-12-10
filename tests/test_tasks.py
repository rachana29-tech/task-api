"""Task CRUD and role-based access control."""


def make_task(client, headers, title="Write tests", **extra):
    r = client.post("/tasks", json={"title": title, **extra}, headers=headers)
    assert r.status_code == 201
    return r.json()


# ---------- CRUD ----------

def test_create_and_get_task(client, alice):
    task = make_task(client, alice, description="Cover the edge cases")
    assert task["status"] == "todo"
    r = client.get(f"/tasks/{task['id']}", headers=alice)
    assert r.status_code == 200
    assert r.json()["description"] == "Cover the edge cases"


def test_list_only_returns_my_tasks(client, alice, bob):
    make_task(client, alice, "Alice task")
    make_task(client, bob, "Bob task")
    titles = [t["title"] for t in client.get("/tasks", headers=alice).json()]
    assert titles == ["Alice task"]


def test_filter_by_status(client, alice):
    make_task(client, alice, "A")
    make_task(client, alice, "B", status="done")
    done = client.get("/tasks", params={"status": "done"}, headers=alice).json()
    assert [t["title"] for t in done] == ["B"]


def test_pagination(client, alice):
    for i in range(5):
        make_task(client, alice, f"T{i}")
    page = client.get("/tasks", params={"limit": 2, "offset": 2}, headers=alice).json()
    assert [t["title"] for t in page] == ["T2", "T3"]


def test_partial_update_changes_only_sent_fields(client, alice):
    task = make_task(client, alice, "Original", description="keep me")
    r = client.patch(f"/tasks/{task['id']}", json={"status": "in_progress"}, headers=alice)
    assert r.status_code == 200
    assert r.json()["title"] == "Original"
    assert r.json()["description"] == "keep me"
    assert r.json()["status"] == "in_progress"


def test_delete_task(client, alice):
    task = make_task(client, alice)
    assert client.delete(f"/tasks/{task['id']}", headers=alice).status_code == 204
    assert client.get(f"/tasks/{task['id']}", headers=alice).status_code == 404


# ---------- validation (negative tests) ----------

def test_invalid_payloads_are_422(client, alice):
    assert client.post("/tasks", json={"title": ""}, headers=alice).status_code == 422
    assert client.post("/tasks", json={"title": "x", "status": "finished"}, headers=alice).status_code == 422
    task = make_task(client, alice)
    assert client.patch(f"/tasks/{task['id']}", json={"title": None}, headers=alice).status_code == 422


def test_missing_task_is_404(client, alice):
    assert client.get("/tasks/999", headers=alice).status_code == 404


# ---------- RBAC ----------

def test_user_cannot_read_edit_or_delete_others_task(client, alice, bob):
    task = make_task(client, alice)
    tid = task["id"]
    # 404 rather than 403, so Bob can't even tell the task exists.
    assert client.get(f"/tasks/{tid}", headers=bob).status_code == 404
    assert client.patch(f"/tasks/{tid}", json={"title": "hacked"}, headers=bob).status_code == 404
    assert client.delete(f"/tasks/{tid}", headers=bob).status_code == 404
    assert client.get(f"/tasks/{tid}", headers=alice).json()["title"] == "Write tests"


def test_normal_user_cannot_list_all_or_use_admin_routes(client, alice):
    assert client.get("/tasks", params={"all_users": True}, headers=alice).status_code == 403
    assert client.get("/users", headers=alice).status_code == 403


def test_admin_can_view_all_and_delete_any_task(client, alice, bob, admin):
    make_task(client, alice, "Alice task")
    bob_task = make_task(client, bob, "Bob task")
    everything = client.get("/tasks", params={"all_users": True}, headers=admin).json()
    assert {t["title"] for t in everything} == {"Alice task", "Bob task"}
    assert client.delete(f"/tasks/{bob_task['id']}", headers=admin).status_code == 204


def test_admin_cannot_edit_someone_elses_task(client, alice, admin):
    task = make_task(client, alice)
    assert client.patch(f"/tasks/{task['id']}", json={"title": "x"}, headers=admin).status_code == 404


def test_admin_can_promote_user_but_not_change_self(client, alice, admin):
    users = client.get("/users", headers=admin).json()
    alice_id = next(u["id"] for u in users if u["email"] == "alice@example.com")
    admin_id = next(u["id"] for u in users if u["email"] == "admin@example.com")
    r = client.patch(f"/users/{alice_id}/role", json={"role": "admin"}, headers=admin)
    assert r.status_code == 200 and r.json()["role"] == "admin"
    assert client.get("/users", headers=alice).status_code == 200  # Alice is now an admin
    assert client.patch(f"/users/{admin_id}/role", json={"role": "user"}, headers=admin).status_code == 400
