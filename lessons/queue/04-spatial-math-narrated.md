# Lesson 02 (narrated rewrite): Spatial math: rotations and transforms that locate a robot's hand
**Folder:** lessons/02-spatial-math-transforms/   (EDIT IN PLACE: keep `sim.py` and `lesson.md`; replace the old Manim CE `scene.py`; add `narration.py`)

This lesson exists as a silent video whose text overlapped on screen ("Same point, different frames" had its subtitle drawn over its title, and the "Order matters" formula label was garbled). Rebuild it as a **narrated ManimGX video** following `.github/copilot-instructions.md`. Do not append to `takeaways.md` again. Animate values computed by sim.py's functions (rotation matrices, transforms); never hard-code coordinates shown on screen.

## Hook
A camera sees a cup 30 cm ahead of it. The camera is on a robot's wrist, the wrist is on an arm, the arm is on a table. To grasp the cup, the robot must express that one point in the base frame.

## Narrated video (scene.py + narration.py), 8 to 12 minutes (about 1,700 spoken words)
**This is a long-form explainer in the spirit of 3Blue1Brown, not a short clip.** The ten beats below are the skeleton; expand them to 25-40 beats of 20-45 s each. The build fails under 7 minutes. Grow it with depth, never filler. Required additions, placed where they fit best:
- **Cold open**: a 30 s real failure (a robot that confidently grabs air because two frames were mixed up), then the puzzle.
- **Build the rotation matrix by discovery**: rotate the unit vectors by 30 degrees, read off where x-hat and y-hat land, and show those two columns *are* the matrix. Then why its inverse is its transpose (rows and columns swap roles; show R times R-transpose giving the identity on screen).
- **A fully worked numeric chain**: world to base to wrist to camera, one multiplication at a time, with every intermediate matrix and point computed from sim.py and shown on screen.
- **Homogeneous coordinates**: why a 4x4 matrix lets rotate and translate become one multiply; build it by showing why a plain 3x3 can't shift the origin.
- **Naming convention**: `T_a_b` maps coordinates in b to a; show that chains read like dominoes (`T_a_b @ T_b_c = T_a_c`).
- **Game: spot the frame mix-up**: three short wrong robot scenes; viewer finds the bug, then the fix.
- **Edge cases**: order of rotations (already beats 6-8), gimbal lock (beat 9). Add a 2D "inverse a transform" example.
- **Mid-video recap** after the chain, **final recap**, a "common mistakes" section, and a closing question for the viewer.

Skeleton beats (on screen / what the narrator says; rewrite the wording naturally, keep the meaning and order; insert the additions above). Use `Text` or `MathTex` (Typst). One idea on screen at a time; the title and any subtitle must never overlap; lay out labels so they never sit on top of axes or arrows.
1. **hook** (`prompt` 1) / a table, a robot arm sketch, a wrist camera, a YELLOW cup dot. Say: "A camera on a robot's wrist sees a cup, thirty centimeters in front of it. The robot has to grab it, but the arm only knows where things are relative to the table. Pause the video: how would you turn the camera's answer into the table's answer?"
2. **frames** / world frame (WHITE axes) and body frame (BLUE axes), same YELLOW point; show its two coordinate pairs computed from sim.py. Say: "The point is the same point. What changes is the frame we measure it from. A frame is just an origin and three perpendicular directions attached to something."
3. **rotate** / rotate the BLUE frame 30 degrees; the dot stays still, its BLUE coordinates change. Say: "Rotate the frame, and the point doesn't move at all. Only its numbers change."
4. **translate** / GREEN arrows for the shift; label "T = rotate + translate". Say: "Add a shift, and now you've got a full transform: rotate first, then translate."
5. **chain** / world to arm base to hand, the point carried through both. Say: "Real robots chain these. Camera to wrist, wrist to base, base to table. Chaining is just multiplying the transforms, one after the other."
6. **naive_attempt** / someone adds the angles and offsets as plain numbers and the point lands in the wrong place (RED). Say: "You might be tempted to just add everything up. But that gives the wrong answer, and the reason is that the order matters."
7. **order** / BLUE box: rotate then move vs move then rotate end in different places. Say: "Rotate ninety degrees then move one unit, and you end up here. Move first, then rotate, and you end up over here. Same two steps, different order, different place."
8. **3d** / 3D axes, rotation about z then x vs x then z, using the values printed by sim.py. Say: "It's the same in three dimensions. Rotating about z then x is not the same as x then z."
9. **edge_case** / gimbal lock with Euler angles; a quaternion avoids it. Say: "There's one more trap with Euler angles called gimbal lock. At ninety degrees pitch, two different rotations give exactly the same result, and you lose a direction. Quaternions avoid this."
10. **wrap** / the cup's world coordinates from sim.py, end frame "Pick a frame, then state it." Say: "So the cup is at these coordinates in the table's frame. And the lesson is simple: a coordinate means nothing until you say which frame it's in."

## Simulation exercise (sim.py)
Unchanged. It must still pass `python lessons/02-spatial-math-transforms/sim.py --headless`.

## lesson.md contents
Unchanged, except add a short "Watch the video" line at the top.

## Takeaway
**Pick a frame, then state it.** in robotics: a coordinate means nothing until you say which frame it's in. / beyond robotics: numbers and claims depend on the reference point, so name the baseline before comparing.

## Done when
- `python lessons/02-spatial-math-transforms/sim.py --headless` exits 0
- `python lib/build_lesson.py lessons/02-spatial-math-transforms --no-voice --draft` passes (layout check + render)
- `narration.py` has 8-12 minutes of speech (1,500-2,200 words) and every number in it is computed from code
