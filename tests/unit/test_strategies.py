import pytest

from src.models import CalibrationProfile
from src.strategies import (
    RelaxedPostureStrategy,
    StandardPostureStrategy,
    StrategyFactory,
    StrictPostureStrategy,
)

pytestmark = pytest.mark.unit


@pytest.fixture
def profile() -> CalibrationProfile:
    return CalibrationProfile(
        user_id="user_1",
        baseline_neck_angle=0.0,
        baseline_shoulder_diff=0.0,
        neck_tolerance=10.0,
        shoulder_tolerance=0.05,
        hysteresis_seconds=15,
    )


def test_standard_strategy_accepts_deviation_within_tolerance(profile):
    # Arrange
    strategy = StandardPostureStrategy()

    # Act
    result = strategy.is_posture_incorrect(9.0, 0.04, profile)

    # Assert
    assert result is False


def test_standard_strategy_rejects_neck_deviation_above_tolerance(profile):
    # Arrange
    strategy = StandardPostureStrategy()

    # Act
    result = strategy.is_posture_incorrect(10.5, 0.0, profile)

    # Assert
    assert result is True


def test_standard_strategy_rejects_shoulder_deviation_above_tolerance(profile):
    # Arrange
    strategy = StandardPostureStrategy()

    # Act
    result = strategy.is_posture_incorrect(0.0, 0.06, profile)

    # Assert
    assert result is True


def test_strict_strategy_rejects_deviation_accepted_by_standard(profile):
    # Arrange
    neck_deviation = 8.0
    standard = StandardPostureStrategy()
    strict = StrictPostureStrategy()

    # Act
    standard_result = standard.is_posture_incorrect(neck_deviation, 0.0, profile)
    strict_result = strict.is_posture_incorrect(neck_deviation, 0.0, profile)

    # Assert
    assert standard_result is False
    assert strict_result is True


def test_relaxed_strategy_accepts_deviation_rejected_by_standard(profile):
    # Arrange
    neck_deviation = 12.0
    standard = StandardPostureStrategy()
    relaxed = RelaxedPostureStrategy()

    # Act
    standard_result = standard.is_posture_incorrect(neck_deviation, 0.0, profile)
    relaxed_result = relaxed.is_posture_incorrect(neck_deviation, 0.0, profile)

    # Assert
    assert standard_result is True
    assert relaxed_result is False


@pytest.mark.parametrize(
    "mode, expected_class",
    [
        ("standard", StandardPostureStrategy),
        ("STRICT", StrictPostureStrategy),
        ("Relaxed", RelaxedPostureStrategy),
    ],
)
def test_factory_creates_strategy_for_mode_case_insensitive(mode, expected_class):
    # Arrange (parameters)

    # Act
    strategy = StrategyFactory.create(mode)

    # Assert
    assert isinstance(strategy, expected_class)


def test_factory_raises_error_for_unsupported_mode():
    # Arrange
    mode = "unknown"

    # Act / Assert
    with pytest.raises(ValueError, match="Unsupported evaluation mode"):
        StrategyFactory.create(mode)
