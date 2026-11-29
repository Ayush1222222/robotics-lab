import argparse
from pathlib import Path

import mujoco
import numpy as np


MODEL_XML = """
<mujoco model="pid_pendulum">
  <option timestep="0.002" gravity="0 0 -9.81" integrator="RK4"/>
  <worldbody>
    <body name="joint_link" pos="0 0 0">
      <joint name="shoulder" type="hinge" axis="0 1 0" damping="0.08"/>
      <inertial pos="0 0 -0.3" mass="0.5" diaginertia="0.06 0.06 0.001"/>
      <geom name="capsule_link" type="capsule" fromto="0 0 0 0 0 -0.6"
            size="0.04" rgba="0.2 0.4 0.9 1"/>
    </body>
  </worldbody>
  <actuator>
    <motor name="joint_torque" joint="shoulder"/>
  </actuator>
</mujoco>
"""

TARGET = np.deg2rad(90)
DT = 0.002
DURATION = 6.0
GAIN_SETS = {
    "P": (12.0, 0.0, 0.0),
    "PD": (12.0, 0.0, 1.6),
    "PID": (12.0, 4.0, 1.6),
}


def simulate(gains, torque_limit=None, anti_windup=False):
    """Run a torque-controlled hinge and return its time and angle history."""
    model = mujoco.MjModel.from_xml_string(MODEL_XML)
    model.opt.timestep = DT
    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)

    kp, ki, kd = gains
    integral = 0.0
    steps = int(DURATION / DT)
    times = np.arange(steps) * DT
    angles = np.empty(steps)

    for index, time in enumerate(times):
        error = TARGET - data.qpos[0]
        candidate_integral = integral + error * DT
        if anti_windup:
            candidate_integral = float(np.clip(candidate_integral, -0.5, 0.5))
        derivative = -data.qvel[0]
        raw_torque = kp * error + ki * candidate_integral + kd * derivative

        # Conditional integration prevents the integral from growing farther into saturation.
        if (
            anti_windup
            and torque_limit is not None
            and abs(raw_torque) > torque_limit
            and error * raw_torque > 0
        ):
            candidate_integral = integral
            raw_torque = kp * error + ki * candidate_integral + kd * derivative

        integral = candidate_integral
        torque = raw_torque
        if torque_limit is not None:
            torque = float(np.clip(torque, -torque_limit, torque_limit))

        data.ctrl[0] = torque
        mujoco.mj_step(model, data)
        angles[index] = data.qpos[0]

    return times, angles


def response_metrics(times, angles):
    overshoot = max(0.0, (np.max(angles) - TARGET) / TARGET * 100)
    tolerance = 0.02 * TARGET
    in_band = np.abs(angles - TARGET) <= tolerance
    outside_indices = np.flatnonzero(~in_band)
    if not outside_indices.size:
        settling_time = 0.0
    elif outside_indices[-1] == len(times) - 1:
        settling_time = None
    else:
        settling_time = times[outside_indices[-1] + 1]
    steady_state_error = TARGET - angles[-1]
    return overshoot, settling_time, steady_state_error


def main():
    parser = argparse.ArgumentParser(description="Simulate PID control of a pendulum joint.")
    parser.add_argument("--headless", action="store_true", help="Save the plot without opening a window.")
    args = parser.parse_args()

    if args.headless:
        import matplotlib

        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    responses = {name: simulate(gains) for name, gains in GAIN_SETS.items()}
    for name, (times, angles) in responses.items():
        overshoot, settling_time, steady_state_error = response_metrics(times, angles)
        settling = f"{settling_time:.2f} s" if settling_time is not None else "not settled"
        print(
            f"{name}: overshoot={overshoot:.1f}%, settling time={settling}, "
            f"steady-state error={np.rad2deg(steady_state_error):.2f} deg"
        )

    # Compare a saturated PID with and without conditional-integral anti-windup.
    stretch_gains = (12.0, 10.0, 1.6)
    _, wound_angles = simulate(stretch_gains, torque_limit=2.0)
    _, clamped_angles = simulate(stretch_gains, torque_limit=2.0, anti_windup=True)
    print(
        "Saturation stretch (2.0 Nm): "
        f"no anti-windup peak={np.rad2deg(np.max(wound_angles)):.1f} deg; "
        f"clamped peak={np.rad2deg(np.max(clamped_angles)):.1f} deg"
    )

    fig, axis = plt.subplots(figsize=(8, 4.5))
    for name, (times, angles) in responses.items():
        axis.plot(times, np.rad2deg(angles), label=name)
    axis.axhline(90, color="black", linestyle="--", linewidth=1, label="target")
    axis.set(xlabel="Time (s)", ylabel="Joint angle (degrees)", title="PID joint response")
    axis.grid(True, alpha=0.3)
    axis.legend()
    fig.tight_layout()
    output = Path(__file__).with_name("pid_response.png")
    fig.savefig(output, dpi=150)
    if not args.headless:
        plt.show()
    plt.close(fig)
    print(f"Plot saved to {output}")


if __name__ == "__main__":
    main()
