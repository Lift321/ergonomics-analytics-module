import pytest

from src.models import CalibrationProfile, SessionRecord
from src.repository import SQLiteErgonomicsRepository

pytestmark = pytest.mark.integration


def build_profile(user_id: str = "user_1", neck_tolerance: float = 10.0):
    return CalibrationProfile(
        user_id=user_id,
        baseline_neck_angle=5.0,
        baseline_shoulder_diff=0.01,
        neck_tolerance=neck_tolerance,
        shoulder_tolerance=0.05,
        hysteresis_seconds=15,
    )


def build_record(user_id: str = "user_1", neck_angle: float = 10.0):
    return SessionRecord(
        id=None,
        user_id=user_id,
        neck_angle=neck_angle,
        shoulder_asymmetry=0.02,
        is_bad_posture=True,
        alert_triggered=False,
        mode="standard",
        created_at="2026-12-19T12:00:00+00:00",
    )


def test_saved_calibration_can_be_read_back(repository):
    # Arrange
    profile = build_profile()

    # Act
    repository.save_calibration(profile)
    loaded = repository.get_calibration("user_1")

    # Assert
    assert loaded == profile


def test_saving_calibration_again_overwrites_existing_profile(repository):
    # Arrange
    repository.save_calibration(build_profile(neck_tolerance=10.0))

    # Act
    repository.save_calibration(build_profile(neck_tolerance=20.0))
    loaded = repository.get_calibration("user_1")

    # Assert
    assert loaded.neck_tolerance == 20.0


def test_get_calibration_returns_none_for_unknown_user(repository):
    # Arrange
    user_id = "missing_user"

    # Act
    loaded = repository.get_calibration(user_id)

    # Assert
    assert loaded is None


def test_session_records_get_ids_and_are_returned_newest_first(repository):
    # Arrange
    first = repository.save_session_record(build_record(neck_angle=10.0))
    second = repository.save_session_record(build_record(neck_angle=20.0))

    # Act
    records = repository.get_session_records("user_1")

    # Assert
    assert first.id is not None and second.id > first.id
    assert [r.neck_angle for r in records] == [20.0, 10.0]
    assert records[0].is_bad_posture is True


def test_session_records_respect_limit_and_none_returns_all(repository):
    # Arrange
    for angle in range(5):
        repository.save_session_record(build_record(neck_angle=float(angle)))

    # Act
    limited = repository.get_session_records("user_1", limit=2)
    unlimited = repository.get_session_records("user_1", limit=None)

    # Assert
    assert len(limited) == 2
    assert len(unlimited) == 5


def test_delete_user_records_removes_only_that_user(repository):
    # Arrange
    repository.save_session_record(build_record(user_id="user_1"))
    repository.save_session_record(build_record(user_id="user_1"))
    repository.save_session_record(build_record(user_id="user_2"))

    # Act
    deleted = repository.delete_user_records("user_1")

    # Assert
    assert deleted == 2
    assert repository.get_session_records("user_1") == []
    assert len(repository.get_session_records("user_2")) == 1


def test_data_persists_between_repository_instances(db_path):
    # Arrange
    SQLiteErgonomicsRepository(db_path=db_path).save_calibration(build_profile())

    # Act
    loaded = SQLiteErgonomicsRepository(db_path=db_path).get_calibration("user_1")

    # Assert
    assert loaded is not None
    assert loaded.user_id == "user_1"
