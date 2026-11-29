import argparse
from pathlib import Path

import numpy as np


def rot_x(angle):
    cosine, sine = np.cos(angle), np.sin(angle)
    return np.array(
        [[1.0, 0.0, 0.0], [0.0, cosine, -sine], [0.0, sine, cosine]]
    )


def rot_y(angle):
    cosine, sine = np.cos(angle), np.sin(angle)
    return np.array(
        [[cosine, 0.0, sine], [0.0, 1.0, 0.0], [-sine, 0.0, cosine]]
    )


def rot_z(angle):
    cosine, sine = np.cos(angle), np.sin(angle)
    return np.array(
        [[cosine, -sine, 0.0], [sine, cosine, 0.0], [0.0, 0.0, 1.0]]
    )


def transform(rotation, translation):
    """Build a homogeneous transform that maps child-frame points to parent coordinates."""
    result = np.eye(4)
    result[:3, :3] = rotation
    result[:3, 3] = translation
    return result


def invert_transform(matrix):
    """Invert a rigid transform using R inverse = R transpose."""
    result = np.eye(4)
    result[:3, :3] = matrix[:3, :3].T
    result[:3, 3] = -matrix[:3, :3].T @ matrix[:3, 3]
    return result


def transform_point(matrix, point):
    """Express a 3D point in the parent frame."""
    return matrix[:3, :3] @ point + matrix[:3, 3]


def rotation_to_quaternion(rotation):
    """Return a unit quaternion in (w, x, y, z) order from a rotation matrix."""
    trace = np.trace(rotation)
    if trace > 0:
        scale = 2 * np.sqrt(trace + 1)
        quaternion = np.array(
            [scale / 4, (rotation[2, 1] - rotation[1, 2]) / scale,
             (rotation[0, 2] - rotation[2, 0]) / scale,
             (rotation[1, 0] - rotation[0, 1]) / scale]
        )
    else:
        index = int(np.argmax(np.diag(rotation)))
        next_index = (index + 1) % 3
        last_index = (index + 2) % 3
        scale = 2 * np.sqrt(
            1 + rotation[index, index] - rotation[next_index, next_index]
            - rotation[last_index, last_index]
        )
        vector = np.zeros(3)
        vector[index] = scale / 4
        vector[next_index] = (
            rotation[next_index, index] + rotation[index, next_index]
        ) / scale
        vector[last_index] = (
            rotation[last_index, index] + rotation[index, last_index]
        ) / scale
        quaternion = np.empty(4)
        quaternion[0] = (
            rotation[last_index, next_index] - rotation[next_index, last_index]
        ) / scale
        quaternion[1:] = vector
    return quaternion / np.linalg.norm(quaternion)


def plot_frames(transforms, cup_world, output):
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(8, 6))
    axis = fig.add_subplot(111, projection="3d")
    frame_colors = ("r", "g", "b")
    frame_names = ("world", "base", "wrist", "camera")
    frame_transforms = [np.eye(4), *transforms]
    for frame_name, matrix in zip(frame_names, frame_transforms):
        origin = matrix[:3, 3]
        axis.scatter(*origin, color="black", s=18)
        axis.text(*origin, frame_name)
        for index, color in enumerate(frame_colors):
            direction = matrix[:3, index]
            axis.quiver(*origin, *direction * 0.18, color=color, arrow_length_ratio=0.2)
    axis.scatter(*cup_world, color="gold", s=65, label="cup")
    axis.set(xlabel="x (m)", ylabel="y (m)", zlabel="z (m)", title="Chained coordinate frames")
    axis.legend()
    axis.set_box_aspect((1, 1, 1))
    fig.tight_layout()
    fig.savefig(output, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Explore rotations and rigid transforms.")
    parser.add_argument("--headless", action="store_true", help="Save the plot without opening a window.")
    args = parser.parse_args()

    if args.headless:
        import matplotlib

        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    radians = np.deg2rad
    world_base = transform(rot_z(radians(45)), np.array([0.5, 0.0, 0.0]))
    base_wrist = transform(rot_y(radians(30)), np.array([0.0, 0.0, 0.3]))
    wrist_camera = transform(np.eye(3), np.array([0.1, 0.0, 0.0]))
    world_camera = world_base @ base_wrist @ wrist_camera
    cup_camera = np.array([0.3, 0.0, 0.0])
    cup_world = transform_point(world_camera, cup_camera)

    rotations = [
        world_base[:3, :3],
        base_wrist[:3, :3],
        wrist_camera[:3, :3],
        world_camera[:3, :3],
    ]
    max_orthogonality_error = max(
        np.max(np.abs(rotation @ rotation.T - np.eye(3)))
        for rotation in rotations
    )
    for rotation in rotations:
        assert np.allclose(rotation @ rotation.T, np.eye(3), atol=1e-12)
        assert np.isclose(np.linalg.det(rotation), 1.0, atol=1e-12)
    for matrix in (world_base, base_wrist, wrist_camera, world_camera):
        assert np.allclose(invert_transform(matrix) @ matrix, np.eye(4), atol=1e-12)

    camera_recovered = transform_point(invert_transform(world_camera), cup_world)
    round_trip_error = np.max(np.abs(camera_recovered - cup_camera))
    assert round_trip_error < 1e-9

    point = np.array([1.0, 0.0, 0.0])
    x_then_z = rot_x(radians(90)) @ rot_z(radians(90)) @ point
    z_then_x = rot_z(radians(90)) @ rot_x(radians(90)) @ point
    print(f"Rx(90) @ Rz(90) applied to (1, 0, 0): {x_then_z}")
    print(f"Rz(90) @ Rx(90) applied to (1, 0, 0): {z_then_x}")

    # At pitch = 90 degrees, two Euler triples describe the same orientation.
    def euler_zyx(yaw, pitch, roll):
        return rot_z(yaw) @ rot_y(pitch) @ rot_x(roll)

    euler_a = euler_zyx(0.0, radians(90), 0.0)
    euler_b = euler_zyx(radians(45), radians(90), radians(45))
    assert np.allclose(euler_a, euler_b, atol=1e-12)
    quaternion = rotation_to_quaternion(euler_a)
    print(
        "Gimbal-lock stretch: yaw/roll (0, 0) and (45, 45) deg "
        f"give the same rotation; quaternion (w, x, y, z)={quaternion}"
    )

    print(f"Cup world coordinates (m): {cup_world}")
    print(f"Maximum rotation orthogonality error: {max_orthogonality_error:.3e}")
    print(f"Camera round-trip error: {round_trip_error:.3e}")

    output = Path(__file__).with_name("frames.png")
    plot_frames([world_base, world_base @ base_wrist, world_camera], cup_world, output)
    if not args.headless:
        plt.show()
    print(f"Plot saved to {output}")


if __name__ == "__main__":
    main()
