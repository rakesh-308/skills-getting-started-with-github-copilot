import copy
import pytest
from fastapi.testclient import TestClient
from src.app import app, activities

_original_activities = copy.deepcopy(activities)


@pytest.fixture(autouse=True)
def reset_activities():
    """Reset the in-memory activities database before each test."""
    for key in activities:
        activities[key] = copy.deepcopy(_original_activities[key])
    for key in list(activities.keys()):
        if key not in _original_activities:
            del activities[key]
    yield


@pytest.fixture
def client():
    return TestClient(app)


# ---------- GET / ----------

def test_root_redirects(client):
    # Arrange - client fixture provides the test client

    # Act
    response = client.get("/", follow_redirects=False)

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


# ---------- GET /activities ----------

def test_get_activities_returns_all_fields(client):
    # Arrange - activities are pre-seeded by the app

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert "Chess Club" in data
    assert "participants" in data["Chess Club"]
    assert "description" in data["Chess Club"]
    assert "schedule" in data["Chess Club"]
    assert "max_participants" in data["Chess Club"]


# ---------- POST /activities/{name}/signup ----------

def test_signup_success(client):
    # Arrange
    activity = "Chess Club"
    email = "newstudent@mergington.edu"

    # Act
    response = client.post(f"/activities/{activity}/signup?email={email}")

    # Assert
    assert response.status_code == 200
    assert email in response.json()["message"]
    updated = client.get("/activities").json()
    assert email in updated[activity]["participants"]


def test_signup_activity_not_found(client):
    # Arrange
    activity = "Nonexistent Club"
    email = "test@mergington.edu"

    # Act
    response = client.post(f"/activities/{activity}/signup?email={email}")

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_duplicate_is_rejected(client):
    # Arrange - michael is already in Chess Club
    activity = "Chess Club"
    email = "michael@mergington.edu"

    # Act
    response = client.post(f"/activities/{activity}/signup?email={email}")

    # Assert
    assert response.status_code == 400
    assert "already signed up" in response.json()["detail"].lower()


# ---------- DELETE /activities/{name}/unregister ----------

def test_unregister_success(client):
    # Arrange - michael is in Chess Club by default
    activity = "Chess Club"
    email = "michael@mergington.edu"

    # Act
    response = client.delete(f"/activities/{activity}/unregister?email={email}")

    # Assert
    assert response.status_code == 200
    assert email in response.json()["message"]
    updated = client.get("/activities").json()
    assert email not in updated[activity]["participants"]


def test_unregister_activity_not_found(client):
    # Arrange
    activity = "Nonexistent Club"
    email = "test@mergington.edu"

    # Act
    response = client.delete(f"/activities/{activity}/unregister?email={email}")

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_not_registered_is_rejected(client):
    # Arrange
    activity = "Chess Club"
    email = "unknown@mergington.edu"

    # Act
    response = client.delete(f"/activities/{activity}/unregister?email={email}")

    # Assert
    assert response.status_code == 400
    assert "not registered" in response.json()["detail"].lower()
