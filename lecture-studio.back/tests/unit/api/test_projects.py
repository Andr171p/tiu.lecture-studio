import pytest


@pytest.mark.asyncio
async def test_projects_crud_with_auth_disabled(client) -> None:
    create = await client.post("/api/v1/projects", json={"title": "Course A", "description": "Demo"})
    assert create.status_code == 201
    project = create.json()
    project_id = project["id"]

    listing = await client.get("/api/v1/projects")
    assert listing.status_code == 200
    assert any(item["id"] == project_id for item in listing.json())

    fetched = await client.get(f"/api/v1/projects/{project_id}")
    assert fetched.status_code == 200
    assert fetched.json()["title"] == "Course A"

    patched = await client.patch(
        f"/api/v1/projects/{project_id}",
        json={"title": "Course A (updated)"},
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "Course A (updated)"

    deleted = await client.delete(f"/api/v1/projects/{project_id}")
    assert deleted.status_code == 204

    missing = await client.get(f"/api/v1/projects/{project_id}")
    assert missing.status_code == 404
