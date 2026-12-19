import pytest

from src.hysteresis import AlertHysteresisTracker

pytestmark = pytest.mark.unit


@pytest.fixture
def tracker() -> AlertHysteresisTracker:
    return AlertHysteresisTracker()


def test_bad_posture_below_threshold_accumulates_without_alert(tracker):
    # Arrange
    tracker.update("user_1", True, 5, threshold_seconds=15)

    # Act
    alert, duration = tracker.update("user_1", True, 5, threshold_seconds=15)

    # Assert
    assert alert is False
    assert duration == 10.0


def test_alert_is_triggered_when_threshold_is_reached(tracker):
    # Arrange
    tracker.update("user_1", True, 10, threshold_seconds=15)

    # Act
    alert, duration = tracker.update("user_1", True, 5, threshold_seconds=15)

    # Assert
    assert alert is True
    assert duration == 15.0


def test_good_posture_resets_accumulated_duration(tracker):
    # Arrange
    tracker.update("user_1", True, 10, threshold_seconds=15)

    # Act
    alert, duration = tracker.update("user_1", False, 5, threshold_seconds=15)

    # Assert
    assert alert is False
    assert duration == 0.0


def test_durations_are_tracked_independently_per_user(tracker):
    # Arrange
    tracker.update("user_1", True, 10, threshold_seconds=15)

    # Act
    _, duration_user_2 = tracker.update("user_2", True, 5, threshold_seconds=15)

    # Assert
    assert duration_user_2 == 5.0


def test_reset_clears_duration_for_user(tracker):
    # Arrange
    tracker.update("user_1", True, 10, threshold_seconds=15)

    # Act
    tracker.reset("user_1")
    _, duration = tracker.update("user_1", True, 5, threshold_seconds=15)

    # Assert
    assert duration == 5.0


@pytest.mark.parametrize("elapsed, threshold", [(-1, 15), (5, -1)])
def test_update_raises_error_for_negative_values(tracker, elapsed, threshold):
    # Arrange (parameters)

    # Act / Assert
    with pytest.raises(ValueError, match="cannot be negative"):
        tracker.update("user_1", True, elapsed, threshold)
