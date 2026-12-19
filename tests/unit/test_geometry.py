import pytest

from src.geometry import PostureGeometryCalculator
from src.models import Point3D

pytestmark = pytest.mark.unit


@pytest.fixture
def calculator() -> PostureGeometryCalculator:
    return PostureGeometryCalculator()


def test_neck_angle_is_zero_when_ear_is_directly_above_shoulder(calculator):
    # Arrange
    ear = Point3D(0.5, 0.3)
    shoulder = Point3D(0.5, 0.6)

    # Act
    angle = calculator.calculate_neck_angle(ear, shoulder)

    # Assert
    assert angle == 0.0


def test_neck_angle_is_45_degrees_for_equal_horizontal_and_vertical_offset(calculator):
    # Arrange
    ear = Point3D(0.8, 0.3)
    shoulder = Point3D(0.5, 0.6)

    # Act
    angle = calculator.calculate_neck_angle(ear, shoulder)

    # Assert
    assert angle == 45.0


def test_neck_angle_raises_error_for_identical_points(calculator):
    # Arrange
    point = Point3D(0.5, 0.5)

    # Act / Assert
    with pytest.raises(ValueError, match="cannot be identical"):
        calculator.calculate_neck_angle(point, point)


def test_shoulder_asymmetry_is_absolute_vertical_difference(calculator):
    # Arrange
    left_shoulder = Point3D(0.4, 0.65)
    right_shoulder = Point3D(0.6, 0.60)

    # Act
    asymmetry = calculator.calculate_shoulder_asymmetry(left_shoulder, right_shoulder)

    # Assert
    assert asymmetry == 0.05


@pytest.mark.parametrize(
    "current_value, baseline_value, expected",
    [(25.0, 10.0, 15.0), (10.0, 25.0, 15.0), (12.5, 12.5, 0.0)],
)
def test_deviation_is_absolute_difference_from_baseline(
    calculator, current_value, baseline_value, expected
):
    # Arrange (parameters)

    # Act
    deviation = calculator.calculate_deviation(current_value, baseline_value)

    # Assert
    assert deviation == expected
