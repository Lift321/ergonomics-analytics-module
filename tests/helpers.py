from src.models import Point3D, PostureLandmarks


def build_landmarks(
    ear_x: float = 0.5,
    ear_y: float = 0.3,
    shoulder_x: float = 0.5,
    shoulder_y: float = 0.6,
    left_shoulder_y: float = 0.6,
    right_shoulder_y: float = 0.6,
) -> PostureLandmarks:
    return PostureLandmarks(
        ear=Point3D(ear_x, ear_y),
        shoulder=Point3D(shoulder_x, shoulder_y),
        left_shoulder=Point3D(0.4, left_shoulder_y),
        right_shoulder=Point3D(0.6, right_shoulder_y),
    )


def build_landmarks_payload(
    ear_x: float = 0.5,
    ear_y: float = 0.3,
    shoulder_x: float = 0.5,
    shoulder_y: float = 0.6,
    left_shoulder_y: float = 0.6,
    right_shoulder_y: float = 0.6,
) -> dict:
    return {
        "ear": {"x": ear_x, "y": ear_y},
        "shoulder": {"x": shoulder_x, "y": shoulder_y},
        "left_shoulder": {"x": 0.4, "y": left_shoulder_y},
        "right_shoulder": {"x": 0.6, "y": right_shoulder_y},
    }
