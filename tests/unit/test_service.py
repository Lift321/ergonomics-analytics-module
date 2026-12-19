from typing import Dict, List, Optional

import pytest

from src.geometry import PostureGeometryCalculator
from src.hysteresis import AlertHysteresisTracker
from src.models import CalibrationProfile, SessionRecord
from src.repository import ErgonomicsRepository
from src.service import ErgonomicsService
from tests.helpers import build_landmarks

pytestmark = pytest.mark.unit


class InMemoryErgonomicsRepository(ErgonomicsRepository):
    def __init__(self) -> None:
        self.calibrations: Dict[str, CalibrationProfile] = {}
        self.records: List[SessionRecord] = []

    def save_calibration(self, profile: CalibrationProfile) -> CalibrationProfile:
        self.calibrations[profile.user_id] = profile
        return profile

    def get_calibration(self, user_id: str) -> Optional[CalibrationProfile]:
        return self.calibrations.get(user_id)

    def save_session_record(self, record: SessionRecord) -> SessionRecord:
        self.records.append(record)
        return record

    def get_session_records(
        self, user_id: str, limit: Optional[int] = 50
    ) -> List[SessionRecord]:
        user_records = [r for r in reversed(self.records) if r.user_id == user_id]
        return user_records if limit is None else user_records[:limit]

    def delete_user_records(self, user_id: str) -> int:
        before = len(self.records)
        self.records = [r for r in self.records if r.user_id != user_id]
        return before - len(self.records)


@pytest.fixture
def repository() -> InMemoryErgonomicsRepository:
    return InMemoryErgonomicsRepository()


@pytest.fixture
def service(repository) -> ErgonomicsService:
    return ErgonomicsService(
        repository=repository,
        calculator=PostureGeometryCalculator(),
        tracker=AlertHysteresisTracker(),
    )


def calibrate_default(service: ErgonomicsService, hysteresis_seconds: int = 10):
    return service.calibrate_user(
        user_id="user_1",
        landmarks=build_landmarks(),
        neck_tolerance=10.0,
        shoulder_tolerance=0.05,
        hysteresis_seconds=hysteresis_seconds,
    )


def test_calibrate_user_computes_baseline_and_saves_profile(service, repository):
    # Arrange
    landmarks = build_landmarks(left_shoulder_y=0.62, right_shoulder_y=0.60)

    # Act
    profile = service.calibrate_user(" user_1 ", landmarks, 10.0, 0.05, 15)

    # Assert
    assert profile.user_id == "user_1"
    assert profile.baseline_neck_angle == 0.0
    assert profile.baseline_shoulder_diff == 0.02
    assert repository.calibrations["user_1"] == profile


@pytest.mark.parametrize(
    "neck_tolerance, shoulder_tolerance, hysteresis_seconds",
    [(0, 0.05, 15), (10, -0.1, 15), (10, 0.05, -1)],
)
def test_calibrate_user_rejects_invalid_settings(
    service, neck_tolerance, shoulder_tolerance, hysteresis_seconds
):
    # Arrange
    landmarks = build_landmarks()

    # Act / Assert
    with pytest.raises(ValueError):
        service.calibrate_user(
            "user_1", landmarks, neck_tolerance, shoulder_tolerance, hysteresis_seconds
        )


@pytest.mark.parametrize("user_id", ["", "   ", None])
def test_service_rejects_empty_user_id(service, user_id):
    # Arrange (parameters)

    # Act / Assert
    with pytest.raises(ValueError, match="User ID"):
        service.get_calibration(user_id)


def test_evaluate_posture_without_calibration_raises_lookup_error(service):
    # Arrange
    landmarks = build_landmarks()

    # Act / Assert
    with pytest.raises(LookupError):
        service.evaluate_posture("user_1", landmarks, elapsed_seconds=5)


def test_evaluate_posture_returns_good_status_for_baseline_posture(service, repository):
    # Arrange
    calibrate_default(service)

    # Act
    result = service.evaluate_posture("user_1", build_landmarks(), elapsed_seconds=5)

    # Assert
    assert result.status == "GOOD"
    assert result.is_bad_posture is False
    assert len(repository.records) == 1


def test_evaluate_posture_escalates_from_warning_to_alert(service):
    # Arrange
    calibrate_default(service, hysteresis_seconds=10)
    bad_landmarks = build_landmarks(ear_x=0.8)

    # Act
    first = service.evaluate_posture("user_1", bad_landmarks, elapsed_seconds=5)
    second = service.evaluate_posture("user_1", bad_landmarks, elapsed_seconds=5)

    # Assert
    assert first.status == "WARNING"
    assert second.status == "ALERT"
    assert second.bad_posture_duration == 10.0


def test_statistics_for_user_without_records_are_zero(service):
    # Arrange
    user_id = "user_1"

    # Act
    stats = service.get_user_statistics(user_id)

    # Assert
    assert stats["total_samples"] == 0
    assert stats["good_posture_percentage"] == 0.0
    assert stats["records"] == []


def test_statistics_are_calculated_from_recorded_measurements(service):
    # Arrange
    calibrate_default(service, hysteresis_seconds=100)
    service.evaluate_posture("user_1", build_landmarks(), elapsed_seconds=5)
    service.evaluate_posture("user_1", build_landmarks(ear_x=0.8), elapsed_seconds=5)

    # Act
    stats = service.get_user_statistics("user_1")

    # Assert
    assert stats["total_samples"] == 2
    assert stats["good_posture_samples"] == 1
    assert stats["bad_posture_samples"] == 1
    assert stats["good_posture_percentage"] == 50.0
    assert stats["average_neck_angle"] == 22.5


def test_clear_user_history_removes_records_and_returns_count(service, repository):
    # Arrange
    calibrate_default(service)
    service.evaluate_posture("user_1", build_landmarks(), elapsed_seconds=5)
    service.evaluate_posture("user_1", build_landmarks(), elapsed_seconds=5)

    # Act
    deleted = service.clear_user_history("user_1")

    # Assert
    assert deleted == 2
    assert repository.records == []
