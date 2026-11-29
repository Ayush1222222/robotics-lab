I couldn't save the spec because the write to `lessons/queue/` was denied. Here it is in full. If you approve the write, I'll save it as `lessons/queue/02-spatial-math-transforms.md`.

---

# Lesson 02: Spatial math: rotations and transforms that locate a robot's hand
**Folder:** lessons/02-spatial-math-transforms/

## Hook
A camera sees a cup 30 cm ahead of it. The camera is bolted to a robot's wrist, the wrist is on an arm, and the arm is mounted on a table. To grasp the cup, the robot must express that one point in the base frame. Every robot does this by chaining rotations and translations, and a single wrong convention sends the gripper to the wrong place.

## Manim video (scene.py)
Scene class name: `FramesAndTransforms`. Total 60-90 s. Use 2D for beats 1-5 and a simple 3D view for beat 6. No LaTeX (use `Text`).
1. Two coordinate frames drawn as axis pairs: world frame (WHITE axes) and a robot-body frame (BLUE axes). A YELLOW dot is the target point. Title text "Same point, different frames".
2. Rotate the BLUE frame by 30°. The dot does not move, but its BLUE-frame coordinates change. Label "frames change, the point does not".
3. Add a translation, shown as a GREEN arrow sequence. Label "T = rotate + translate".
4. Chain two frames (world -> arm base -> hand). Animate the point being carried through both. Label "chain transforms by multiplying".
5. Order matters: a small BLUE box rotated 90° then moved 1 unit, next to the same box moved 1 unit then rotated 90°. They end in different places. Mark the difference with a RED arrow. Label "rotate-then-move is not move-then-rotate".
6. 3D view: ThreeDAxes with a BLUE frame rotated about z, then x. Label "3D rotations also do not commute".
7. End frame: "Takeaway: Pick a frame, then state it."

## Simulation exercise (sim.py)
- NumPy only. Implement from scratch `rot_x/rot_y/rot_z`, a 4x4 homogeneous transform builder, transform inversion, and point transformation.
- Chain: world -> base (translate 0.5 m on x, yaw 45°) -> wrist (pitch 30°, translate 0.3 m on z) -> camera (translate 0.1 m on x). A cup at (0.3, 0, 0) in the camera frame gives its world position.
- Asserts: `R @ R.T` is the identity, `det(R)` is 1, and `T_inv @ T` is the identity. Invert the chain and recover the camera-frame point (round-trip error < 1e-9).
- Non-commutativity: print `Rx(90°) @ Rz(90°)` vs `Rz(90°) @ Rx(90°)` applied to (1, 0, 0).
- Plot `frames.png`: a 3D matplotlib figure with the world, base, wrist and camera frames as RGB axis triads, plus the cup point.
- Print the cup's world coordinates, the max orthogonality error, and the round-trip error.
- Stretch: show gimbal lock with Euler angles (pitch = 90° makes two different yaw/roll pairs give the same rotation), then show a quaternion handles it.

## lesson.md contents
- A frame is an origin plus three perpendicular axes attached to something.
- A rotation matrix is the frame's axes written as columns, and its inverse is its transpose.
- Homogeneous transform T = [[R, p], [0, 1]] combines rotate and translate in one multiply: p_world = T_world_camera @ p_camera.
- Naming convention: `T_a_b` maps coordinates in frame b to frame a, so chains read as `T_a_b @ T_b_c = T_a_c`.
- Why order matters, and why 3D rotations don't commute.
- Euler angles vs quaternions: Euler is readable but has gimbal lock, and quaternions avoid it (the idea only, no algebra).
- Check questions: Why is a rotation matrix's inverse its transpose? Which column of T gives the camera's world position? Why can't you add Euler angles from two rotations?

## Readings (only if math needed)
- Lynch & Park, *Modern Robotics* (free PDF), Ch. 3.2 "Rotations" through 3.3 "Rigid-body motions and twists" (stop before exponential coordinates). It uses the same ideas with clean notation. ~45 min, Medium. Skip twists on a first pass because they return in kinematics.

## Takeaway
**Pick a frame, then state it.** -- in robotics: a coordinate means nothing until you say which frame it's in, and most "robot went to the wrong place" bugs are frame mix-ups. / beyond robotics: numbers and claims depend on the reference point ("fast" compared to what, a "good score" on which exam), so name the baseline before comparing or deciding.

## Done when
- `manim -ql -a lessons/02-spatial-math-transforms/scene.py` renders with no errors
- `python lessons/02-spatial-math-transforms/sim.py --headless` exits 0 and prints the metrics
- takeaway appended to takeaways.md
