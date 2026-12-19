import pytest

from tests.helpers import build_landmarks_payload

pytestmark = pytest.mark.integration


def calibration_payload(user_id: str = "user_1", hysteresis_seconds: int = 10) -> dict:
    return {
        "user_id": user_id,
        "landmarks": build_landmarks_payload(),
        "neck_tolerance": 10,
        "shoulder_tolerance": 0.05,
        "hysteresis_seconds": hysteresis_seconds,
    }


def evaluation_payload(ear_x: float = 0.5, mode: str = "standard") -> dict:
    return {
        "user_id": "user_1",
        "landmarks": build_landmarks_payload(ear_x=ear_x),
        "elapsed_seconds": 5,
        "mode": mode,
    }


def test_index_page_renders_user_interface(client):
    # Arrange
    url = "/"

    # Act
    response = client.get(url)

    # Assert
    assert response.status_code == 200
    assert "Moduł analityki i kalibracji ergonomii pracy" in response.get_data(
        as_text=True
    )


def test_calibration_is_created_and_can_be_fetched(client):
    # Arrange
    payload = calibration_payload()

    # Act
    create_response = client.post("/api/calibration", json=payload)
    get_response = client.get("/api/calibration/user_1")

    # Assert
    assert create_response.status_code == 201
    assert get_response.status_code == 200
    assert get_response.get_json()["baseline_neck_angle"] == 0.0
    assert get_response.get_json()["hysteresis_seconds"] == 10


def test_calibration_without_required_field_returns_bad_request(client):
    # Arrange
    payload = calibration_payload()
    del payload["neck_tolerance"]

    # Act
    response = client.post("/api/calibration", json=payload)

    # Assert
    assert response.status_code == 400
    assert "neck_tolerance" in response.get_json()["error"]


def test_calibration_with_invalid_coordinates_returns_bad_request(client):
    # Arrange
    payload = calibration_payload()
    payload["landmarks"]["ear"] = {"x": "abc", "y": 0.3}

    # Act
    response = client.post("/api/calibration", json=payload)

    # Assert
    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid coordinates for ear"


def test_get_calibration_for_unknown_user_returns_not_found(client):
    # Arrange
    url = "/api/calibration/unknown_user"

    # Act
    response = client.get(url)

    # Assert
    assert response.status_code == 404


def test_evaluate_without_calibration_returns_not_found(client):
    # Arrange
    payload = evaluation_payload()

    # Act
    response = client.post("/api/posture/evaluate", json=payload)

    # Assert
    assert response.status_code == 404


def test_evaluate_posture_escalates_from_warning_to_alert(client):
    # Arrange
    client.post("/api/calibration", json=calibration_payload(hysteresis_seconds=10))
    bad_posture = evaluation_payload(ear_x=0.8)

    # Act
    first = client.post("/api/posture/evaluate", json=bad_posture).get_json()
    second = client.post("/api/posture/evaluate", json=bad_posture).get_json()

    # Assert
    assert first["status"] == "WARNING"
    assert second["status"] == "ALERT"
    assert second["neck_angle"] == 45.0


def test_evaluate_with_unsupported_mode_returns_bad_request(client):
    # Arrange
    client.post("/api/calibration", json=calibration_payload())
    payload = evaluation_payload(mode="unknown")

    # Act
    response = client.post("/api/posture/evaluate", json=payload)

    # Assert
    assert response.status_code == 400
    assert "Unsupported evaluation mode" in response.get_json()["error"]


def test_statistics_reflect_evaluated_measurements(client):
    # Arrange
    client.post("/api/calibration", json=calibration_payload(hysteresis_seconds=100))
    client.post("/api/posture/evaluate", json=evaluation_payload(ear_x=0.5))
    client.post("/api/posture/evaluate", json=evaluation_payload(ear_x=0.8))

    # Act
    response = client.get("/api/sessions/user_1/stats")
    stats = response.get_json()

    # Assert
    assert response.status_code == 200
    assert stats["total_samples"] == 2
    assert stats["good_posture_percentage"] == 50.0
    assert len(stats["records"]) == 2


def test_delete_history_removes_all_user_records(client):
    # Arrange
    client.post("/api/calibration", json=calibration_payload())
    client.post("/api/posture/evaluate", json=evaluation_payload())
    client.post("/api/posture/evaluate", json=evaluation_payload())

    # Act
    delete_response = client.delete("/api/sessions/user_1")
    stats = client.get("/api/sessions/user_1/stats").get_json()

    # Assert
    assert delete_response.status_code == 200
    assert delete_response.get_json()["deleted_records"] == 2
    assert stats["total_samples"] == 0
