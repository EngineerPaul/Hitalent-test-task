from httpx import AsyncClient

API = "/departments"


async def test_create_department(client: AsyncClient):
    response = await client.post(f"{API}/", json={"name": "Engineering"})
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Engineering"
    assert data["parent_id"] is None
    assert "id" in data
    assert "created_at" in data


async def test_duplicate_name_same_parent(client: AsyncClient):
    await client.post(f"{API}/", json={"name": "Backend"})
    response = await client.post(f"{API}/", json={"name": "Backend"})
    assert response.status_code == 409


async def test_create_employee_unknown_dept(client: AsyncClient):
    response = await client.post(
        f"{API}/999/employees/",
        json={"full_name": "John", "position": "Dev"},
    )
    assert response.status_code == 404


async def test_get_department_tree_depth(client: AsyncClient):
    root = (await client.post(f"{API}/", json={"name": "Root"})).json()
    child = (
        await client.post(
            f"{API}/",
            json={"name": "Child", "parent_id": root["id"]},
        )
    ).json()

    depth1 = await client.get(f"{API}/{root['id']}?depth=1")
    assert depth1.status_code == 200
    assert depth1.json()["children"] == []

    depth2 = await client.get(f"{API}/{root['id']}?depth=2")
    assert depth2.status_code == 200
    children = depth2.json()["children"]
    assert len(children) == 1
    assert children[0]["department"]["id"] == child["id"]


async def test_patch_duplicate_name_after_move(client: AsyncClient):
    hq = (await client.post(f"{API}/", json={"name": "HQ"})).json()
    await client.post(
        f"{API}/",
        json={"name": "Sales", "parent_id": hq["id"]},
    )
    branch = (await client.post(f"{API}/", json={"name": "Branch"})).json()
    branch_sales = (
        await client.post(
            f"{API}/",
            json={"name": "Sales", "parent_id": branch["id"]},
        )
    ).json()

    response = await client.patch(
        f"{API}/{branch_sales['id']}",
        json={"parent_id": hq["id"]},
    )
    assert response.status_code == 409


async def test_patch_cycle_conflict(client: AsyncClient):
    root = (await client.post(f"{API}/", json={"name": "Root"})).json()
    child = (
        await client.post(
            f"{API}/",
            json={"name": "Child", "parent_id": root["id"]},
        )
    ).json()
    grandchild = (
        await client.post(
            f"{API}/",
            json={"name": "Grandchild", "parent_id": child["id"]},
        )
    ).json()

    response = await client.patch(
        f"{API}/{root['id']}",
        json={"parent_id": grandchild["id"]},
    )
    assert response.status_code == 409


async def test_delete_cascade(client: AsyncClient):
    root = (await client.post(f"{API}/", json={"name": "Root"})).json()
    child = (
        await client.post(
            f"{API}/",
            json={"name": "Child", "parent_id": root["id"]},
        )
    ).json()
    await client.post(
        f"{API}/{child['id']}/employees/",
        json={"full_name": "Alice", "position": "Dev"},
    )

    response = await client.delete(f"{API}/{root['id']}?mode=cascade")
    assert response.status_code == 204

    assert (await client.get(f"{API}/{root['id']}")).status_code == 404
    assert (await client.get(f"{API}/{child['id']}")).status_code == 404


async def test_delete_reassign_moves_all_employees(client: AsyncClient):
    root = (await client.post(f"{API}/", json={"name": "Root"})).json()
    child = (
        await client.post(
            f"{API}/",
            json={"name": "Child", "parent_id": root["id"]},
        )
    ).json()
    target = (await client.post(f"{API}/", json={"name": "Target"})).json()

    await client.post(
        f"{API}/{root['id']}/employees/",
        json={"full_name": "Bob Root", "position": "Lead"},
    )
    await client.post(
        f"{API}/{child['id']}/employees/",
        json={"full_name": "Carol Child", "position": "Dev"},
    )

    response = await client.delete(
        f"{API}/{root['id']}?mode=reassign&reassign_to_department_id={target['id']}"
    )
    assert response.status_code == 204

    assert (await client.get(f"{API}/{root['id']}")).status_code == 404
    assert (await client.get(f"{API}/{child['id']}")).status_code == 404

    target_tree = (await client.get(f"{API}/{target['id']}")).json()
    names = {e["full_name"] for e in target_tree["employees"]}
    assert names == {"Bob Root", "Carol Child"}
