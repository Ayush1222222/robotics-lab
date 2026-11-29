# Spatial math: locating a robot's hand

## Hook

A camera sees a cup 30 cm ahead. The camera is bolted to a wrist, the wrist is on an arm, and the arm is mounted to a table. To grasp the cup, the robot must express that point in the base frame. One wrong frame convention can send the gripper to the wrong place.

## The idea in plain words

A frame is an origin plus three perpendicular axes attached to something. The world, robot base, wrist, and camera can each have their own frame. The cup is still in one physical place, but its coordinates depend on the frame used to describe it.

A rotation matrix stores a frame's three axes as columns. A rigid transform combines that rotation with a translation, so one matrix can convert coordinates between frames. The names matter: `T_a_b` maps coordinates in frame `b` into frame `a`. Therefore, `T_world_base @ T_base_camera` gives `T_world_camera`.

The order matters. Rotating a point and then translating it is not generally the same as translating and then rotating it. In 3D, rotations about different axes also do not commute. Euler angles are easy to read, but at gimbal lock two angle directions collapse together. Quaternions represent orientation without that Euler-angle singularity.

## Minimum math

`T = [[R, p], [0, 1]]`

- `R` is the 3-by-3 rotation matrix. Its columns are the frame axes.
- `p` is a 3D translation: the child-frame origin expressed in the parent frame.
- The last row extends the transform so rotation and translation can be applied in one matrix multiply.

`p_world = T_world_camera @ p_camera`

- Add a `1` as the fourth coordinate of `p_camera` before multiplying.
- The result's first three coordinates are the same point expressed in the world frame.

`T_a_b @ T_b_c = T_a_c`

- The adjacent frame labels match, so the transforms compose from right to left.
- A rotation matrix's inverse is its transpose because its columns are perpendicular unit vectors.

## Exercise

Run `python lessons/02-spatial-math-transforms/sim.py --headless`. It builds the world-to-base-to-wrist-to-camera chain, transforms a camera-frame cup point into world coordinates, checks rotation and inverse properties, prints round-trip and orthogonality errors, and saves `frames.png`.

Try changing the base yaw, wrist pitch, or camera offset. Predict how the cup's world coordinates will change before running again. Compare the two printed rotation orders. For the stretch, inspect the Euler triples at pitch 90 degrees and the equivalent quaternion.

## Check yourself

1. Why is a rotation matrix's inverse its transpose?
2. Which part of `T_world_camera` gives the camera's world position?
3. Why can't you add Euler angles from two rotations?

## Readings

Lynch & Park, *Modern Robotics* (free PDF), Chapter 3.2 “Rotations” through Chapter 3.3 “Rigid-body motions and twists”; stop before exponential coordinates. About 45 minutes, medium difficulty. Skip twists on a first pass; they return in kinematics.

## Takeaway

**Pick a frame, then state it.** In robotics, a coordinate means nothing until you name its frame; many “robot went to the wrong place” bugs are frame mix-ups. Beyond robotics, a number or claim needs a reference point: name the baseline before calling a score “good” or a result “fast.”

### Answers

1. Its columns are perpendicular unit vectors, so their dot products form the identity; transposing reverses the rows and columns.
2. The translation column, `T_world_camera[:3, 3]`.
3. Rotations do not generally commute, so adding their Euler-angle components does not represent their combined rotation.
