# /// script
# requires-python = ">=3.9"
# dependencies = [
#     "numpy",
# ]
# ///
"""
phyphox_imu_viz.py - watch your phone's orientation and motion live in 3D.

It runs a small web server on this computer. The server polls the phyphox
app's "remote access" interface over Wi-Fi, fuses the accelerometer,
gyroscope and magnetometer with the filter you pick, and streams the result
to a 3D view in your browser (http://localhost:8000).

Quick start
-----------
  1. Install uv (https://docs.astral.sh/uv/):
         curl -LsSf https://astral.sh/uv/install.sh | sh
     uv reads the dependency list at the top of this file and installs
     numpy (the only dependency) for you on the first run.
  2. In phyphox on the iPhone: tap "+" and choose "New simple experiment".
     Turn on Accelerometer, Gyroscope and Magnetometer, set the rate to
     100 Hz and save. Open the experiment, then choose "Allow remote access"
     from its menu. phyphox shows an address such as http://192.168.1.23
  3. uv run phyphox_imu_viz.py --phone 192.168.1.23
     (or run it without --phone and type the address into the page)
  4. Press play in phyphox (or Start on the page) and run Auto-calibrate once.

  Try it without a phone:    uv run phyphox_imu_viz.py --demo

  The page's Setup help also offers a ready-made phyphox experiment file
  (100 Hz, plus the iPhone's own attitude estimate shown as a reference
  phone). AirDrop it to the iPhone and open it in phyphox.

  Without uv: install numpy yourself (python3 -m pip install numpy, inside
  a virtual environment if pip refuses with "externally-managed-environment")
  and run python3 phyphox_imu_viz.py.

What's on the page
------------------
  * Sensors: 6-axis (accelerometer + gyroscope) or 9-axis (+ magnetometer)
  * Filters: complementary, Madgwick, extended Kalman (EKF), unscented
    Kalman (UKF); every tuning parameter is editable live
  * Position: double-integrated linear acceleration with velocity damping,
    zero-velocity updates and a slow return to centre. An IMU alone cannot
    hold an absolute position, so expect motion to be followed for a second
    or two and then pulled back, rather than a true room position.
  * Live plots of the raw sensor streams, auto-calibration (gyro bias,
    gravity, magnetometer hard/soft iron) and a simulated phone for testing.

Troubleshooting
---------------
  * "No answer": phone and computer must be on the same Wi-Fi, phyphox must
    stay open on screen (iOS pauses it in the background), remote access on.
  * "No route to host" on macOS: if you launched this from VS Code, iTerm or
    another app instead of Terminal, allow that app under System Settings >
    Privacy & Security > Local Network.
  * Guest or office Wi-Fi often blocks device-to-device traffic; a home
    network or the iPhone's Personal Hotspot usually works.
  * Settings and calibration are saved next to this script in
    phyphox_imu_viz_settings.json.
"""

import argparse
import concurrent.futures
import http.client
import json
import math
import os
import queue
import socket
import sys
import threading
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    import numpy as np
except ImportError:  # pragma: no cover - friendly message for a missing dependency
    sys.stderr.write(
        "This script needs numpy. Run it with uv, which installs numpy for you:\n"
        "    uv run phyphox_imu_viz.py\n"
        "or install numpy yourself:\n    python3 -m pip install numpy\n"
    )
    sys.exit(1)

VERSION = "1.0"
G0 = 9.80665
SQ12 = math.sqrt(0.5)
# "Forward" direction of a hand-held phone in its own frame: halfway between the
# top edge (+y, forward when the phone lies flat) and the back (-z, forward when
# you hold it upright facing you). Used to zero the displayed heading.
FWD_BODY = np.array([0.0, SQ12, -SQ12])


# =============================================================================
# Quaternion and rotation helpers
# Convention: Hamilton quaternions [w, x, y, z]; q rotates body -> world, so
# v_world = R(q) v_body. World frame is ENU: x east, y north, z up.
# Phone (body) frame, as phyphox reports it: x right, y towards the top edge,
# z out of the screen.
# =============================================================================

def q_mul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return np.array([
        aw * bw - ax * bx - ay * by - az * bz,
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
    ])


def q_conj(q):
    return np.array([q[0], -q[1], -q[2], -q[3]])


def q_normalize(q):
    q = np.asarray(q, dtype=float)
    n = math.sqrt(float(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3]))
    if n < 1e-12 or not math.isfinite(n):
        return np.array([1.0, 0.0, 0.0, 0.0])
    q = q / n
    return q if q[0] >= 0.0 else -q


def q_from_rotvec(v):
    th = math.sqrt(float(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]))
    if th < 1e-9:
        return q_normalize(np.array([1.0, 0.5 * v[0], 0.5 * v[1], 0.5 * v[2]]))
    s = math.sin(0.5 * th) / th
    return np.array([math.cos(0.5 * th), v[0] * s, v[1] * s, v[2] * s])


def q_to_rotvec(q):
    if q[0] < 0:
        q = -q
    v = np.asarray(q[1:], dtype=float)
    s = math.sqrt(float(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]))
    if s < 1e-9:
        return 2.0 * v
    return v * (2.0 * math.atan2(s, q[0]) / s)


def q_to_R(q):
    w, x, y, z = q
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    return np.array([
        [1.0 - 2.0 * (yy + zz), 2.0 * (xy - wz), 2.0 * (xz + wy)],
        [2.0 * (xy + wz), 1.0 - 2.0 * (xx + zz), 2.0 * (yz - wx)],
        [2.0 * (xz - wy), 2.0 * (yz + wx), 1.0 - 2.0 * (xx + yy)],
    ])


def R_to_q(R):
    tr = R[0, 0] + R[1, 1] + R[2, 2]
    if tr > 0.0:
        s = math.sqrt(tr + 1.0) * 2.0
        q = [0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s]
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2.0
        q = [(R[2, 1] - R[1, 2]) / s, 0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s]
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2.0
        q = [(R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s]
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2.0
        q = [(R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s]
    return q_normalize(np.array(q))


def q_rotate(q, v):
    """R(q) v without building the matrix."""
    u = np.asarray(q[1:], dtype=float)
    t = 2.0 * np.cross(u, v)
    return v + q[0] * t + np.cross(u, t)


def q_yaw(angle):
    """Rotation about world z (counter-clockwise seen from above)."""
    return np.array([math.cos(0.5 * angle), 0.0, 0.0, math.sin(0.5 * angle)])


def q_axis(axis, angle):
    q = np.zeros(4)
    q[0] = math.cos(0.5 * angle)
    q[1 + axis] = math.sin(0.5 * angle)
    return q


def q_slerp(a, b, t):
    a = q_normalize(a)
    b = q_normalize(b)
    d = float(np.dot(a, b))
    if d < 0.0:
        b, d = -b, -d
    if d > 0.9995:
        return q_normalize(a + t * (b - a))
    th = math.acos(min(1.0, d))
    s = math.sin(th)
    return q_normalize((math.sin((1 - t) * th) * a + math.sin(t * th) * b) / s)


def q_angle(a, b):
    """Angle in radians between two orientations."""
    d = q_mul(q_conj(a), b)
    return 2.0 * math.atan2(float(np.linalg.norm(d[1:])), abs(float(d[0])))


def rot_z(angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def skew(v):
    return np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])


def wrap_pi(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def up_in_body(q):
    """World 'up' expressed in the body frame (third row of R)."""
    w, x, y, z = q
    return np.array([2.0 * (x * z - w * y), 2.0 * (y * z + w * x), 1.0 - 2.0 * (x * x + y * y)])


def forward_heading(q):
    """Compass heading (radians, clockwise from north/+y) of the phone's forward direction."""
    f = q_to_R(q) @ FWD_BODY
    return math.atan2(f[0], f[1])


def euler_zxy(q):
    """(pitch, roll, yaw) in radians for R = Rz(-yaw) Rx(pitch) Ry(roll).

    pitch: top edge up is positive, roll: right side down is positive,
    yaw: clockwise seen from above is positive (like a compass heading).
    Same convention as Android's azimuth/pitch/roll; singular when the phone
    stands exactly upright.
    """
    R = q_to_R(q)
    pitch = math.asin(max(-1.0, min(1.0, R[2, 1])))
    roll = math.atan2(-R[2, 0], R[2, 2])
    yaw_ccw = math.atan2(-R[0, 1], R[1, 1])
    return pitch, roll, -yaw_ccw


def q_from_zxy(yaw_ccw, pitch, roll):
    return q_mul(q_mul(q_yaw(yaw_ccw), q_axis(0, pitch)), q_axis(1, roll))


def triad(acc, mag=None):
    """Orientation from one accelerometer (and optionally magnetometer) sample.

    Without a magnetometer the heading is chosen so the phone's forward
    direction points along world +y.
    """
    up = np.asarray(acc, dtype=float)
    up = up / np.linalg.norm(up)
    east = None
    if mag is not None:
        e = np.cross(np.asarray(mag, dtype=float), up)
        ne = np.linalg.norm(e)
        if ne > 1e-6:
            east = e / ne
    if east is None:
        f = FWD_BODY - np.dot(FWD_BODY, up) * up
        if np.linalg.norm(f) < 1e-6:
            f = np.array([0.0, 1.0, 0.0]) - up[1] * up
        north = f / np.linalg.norm(f)
        east = np.cross(north, up)
    else:
        north = np.cross(up, east)
    return R_to_q(np.vstack([east, north, up]))


# Batched versions (rows are quaternions / vectors) used by the UKF.

def qb_mul(A, B):
    A = np.atleast_2d(A)
    B = np.atleast_2d(B)
    aw, ax, ay, az = A[:, 0], A[:, 1], A[:, 2], A[:, 3]
    bw, bx, by, bz = B[:, 0], B[:, 1], B[:, 2], B[:, 3]
    return np.stack([
        aw * bw - ax * bx - ay * by - az * bz,
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
    ], axis=1)


def qb_from_rotvec(V):
    th = np.linalg.norm(V, axis=1)
    small = th < 1e-9
    s = np.where(small, 0.5, np.sin(0.5 * th) / np.where(small, 1.0, th))
    Q = np.empty((V.shape[0], 4))
    Q[:, 0] = np.cos(0.5 * th)
    Q[:, 1:] = V * s[:, None]
    return Q / np.linalg.norm(Q, axis=1)[:, None]


def qb_to_rotvec(Q):
    Q = np.where(Q[:, :1] < 0.0, -Q, Q)
    v = Q[:, 1:]
    s = np.linalg.norm(v, axis=1)
    small = s < 1e-9
    scale = np.where(small, 2.0, 2.0 * np.arctan2(s, Q[:, 0]) / np.where(small, 1.0, s))
    return v * scale[:, None]


def qb_rotate(Q, v):
    u = Q[:, 1:]
    t = 2.0 * np.cross(u, v)
    return v + Q[:, :1] * t + np.cross(u, t)


def qb_up_in_body(Q):
    w, x, y, z = Q[:, 0], Q[:, 1], Q[:, 2], Q[:, 3]
    return np.stack([2.0 * (x * z - w * y), 2.0 * (y * z + w * x), 1.0 - 2.0 * (x * x + y * y)], axis=1)


# =============================================================================
# Tunable parameters (shown and edited on the page)
# =============================================================================

def _p(name, label, default, lo, hi, step, unit="", help="", kind="float", log=False):
    return {"name": name, "label": label, "default": default, "min": lo, "max": hi,
            "step": step, "unit": unit, "help": help, "kind": kind, "log": log}


_ACC_GATE_HELP = "Accelerometer corrections fade out as |a| moves away from g by this much and stop beyond it."
_MAG_GATE_HELP = ("Skip magnetometer samples whose strength differs from the calibrated field by more "
                  "than this fraction (nearby metal or magnets).")

PARAM_SCHEMA = {
    "complementary": [
        _p("tau_acc", "Tilt correction time", 1.0, 0.05, 10.0, 0.05, "s",
           "How fast the accelerometer pulls roll and pitch back to gravity. Shorter fixes drift "
           "sooner but lets hand acceleration tilt the model.", log=True),
        _p("tau_mag", "Heading correction time", 2.0, 0.1, 30.0, 0.1, "s",
           "How fast the magnetometer pulls the heading to magnetic north (9-axis only).", log=True),
        _p("bias_gain", "Gyro bias learning", 0.02, 0.0, 0.5, 0.005, "",
           "Integral gain that slowly learns the gyro offset from the correction error. 0 turns it off."),
        _p("acc_gate", "Accel trust window", 1.5, 0.1, 10.0, 0.1, "m/s²", _ACC_GATE_HELP),
        _p("mag_gate", "Mag trust window", 0.25, 0.05, 2.0, 0.05, "× field", _MAG_GATE_HELP),
    ],
    "madgwick": [
        _p("beta", "Beta", 0.05, 0.001, 1.0, 0.001, "rad/s",
           "Gradient-descent step. Larger converges faster and fights drift; smaller is smoother "
           "and less disturbed by hand acceleration.", log=True),
        _p("zeta", "Zeta (gyro drift)", 0.0, 0.0, 0.1, 0.001, "rad/s",
           "Gyro bias drift compensation from Madgwick's MARG paper. 0 turns it off."),
        _p("acc_gate", "Accel trust window", 2.0, 0.1, 10.0, 0.1, "m/s²", _ACC_GATE_HELP),
        _p("mag_gate", "Mag trust window", 0.25, 0.05, 2.0, 0.05, "× field", _MAG_GATE_HELP),
    ],
    "ekf": [
        _p("gyro_noise", "Gyro noise", 0.01, 0.0005, 0.5, 0.0005, "rad/√s",
           "Angle random walk assumed for the gyro. Raise it to lean on the accelerometer and "
           "magnetometer; lower it to trust the gyro.", log=True),
        _p("bias_walk", "Gyro bias drift", 0.0003, 0.00001, 0.01, 0.00001, "rad/s/√s",
           "How fast the filter lets its gyro-bias estimate wander.", log=True),
        _p("acc_noise", "Accel noise", 1.0, 0.01, 10.0, 0.01, "m/s²",
           "Accelerometer measurement noise. Larger means slower, smoother tilt correction.", log=True),
        _p("acc_adapt", "Accel motion inflation", 6.0, 0.0, 50.0, 0.5, "×",
           "Adds this many times the |a| - g mismatch to the accelerometer noise, so shaking the "
           "phone doesn't tilt the model."),
        _p("mag_noise", "Heading noise", 5.0, 0.2, 90.0, 0.1, "°",
           "Uncertainty of each magnetometer heading measurement (9-axis only).", log=True),
        _p("acc_gate", "Accel rejection", 3.0, 0.2, 20.0, 0.1, "m/s²",
           "Ignore accelerometer samples whose |a| differs from g by more than this."),
        _p("mag_gate", "Mag trust window", 0.25, 0.05, 2.0, 0.05, "× field", _MAG_GATE_HELP),
    ],
}
PARAM_SCHEMA["ukf"] = [dict(p) for p in PARAM_SCHEMA["ekf"]] + [
    _p("alpha", "Sigma spread (α)", 1.0, 0.05, 2.0, 0.05, "",
       "Spread of the sigma points around the mean."),
    _p("beta_ut", "Prior shape (β)", 2.0, 0.0, 4.0, 0.1, "",
       "Distribution parameter for the covariance weights; 2 is optimal for Gaussian errors."),
    _p("kappa", "Secondary scale (κ)", 0.0, -3.0, 6.0, 0.5, "",
       "Extra sigma-point scaling; keep it at 0 unless you know you need it."),
]
PARAM_SCHEMA["position"] = [
    _p("enabled", "Estimate position", True, 0, 1, 1, "",
       "Double-integrate linear acceleration so the model moves with the phone.", kind="bool"),
    _p("gain", "Motion scale", 1.0, 0.1, 5.0, 0.1, "×",
       "Multiplies the displayed translation (1 = true size)."),
    _p("vel_tau", "Velocity damping", 0.6, 0.05, 10.0, 0.05, "s",
       "Velocity decays to zero with this time constant; the main defence against drift.", log=True),
    _p("pos_tau", "Return to centre", 1.5, 0.0, 30.0, 0.1, "s",
       "Position eases back to the origin with this time constant. 0 turns it off."),
    _p("deadband", "Accel deadband", 0.12, 0.0, 1.0, 0.01, "m/s²",
       "Linear accelerations smaller than this are ignored."),
    _p("zupt", "Zero velocity when still", True, 0, 1, 1, "",
       "Snap velocity to zero whenever the phone is detected as still.", kind="bool"),
    _p("bias_learn", "Learn residual at rest", True, 0, 1, 1, "",
       "While the phone lies motionless, learn the leftover acceleration caused by small tilt errors and subtract it.",
       kind="bool"),
    _p("still_gyro", "Still threshold, gyro", 0.12, 0.01, 1.0, 0.01, "rad/s",
       "Rotation rate below which the phone counts as still."),
    _p("still_acc", "Still threshold, accel", 0.3, 0.02, 3.0, 0.01, "m/s²",
       "Linear acceleration below which the phone counts as still."),
    _p("still_time", "Still time", 0.2, 0.02, 2.0, 0.01, "s",
       "How long both thresholds must hold before the phone counts as still."),
    _p("max_range", "Range limit", 0.8, 0.1, 5.0, 0.1, "m",
       "The model never wanders further than this from the centre."),
]
PARAM_SCHEMA["calibration"] = [
    _p("learn_gyro", "Refine gyro bias when resting", True, 0, 1, 1, "",
       "Whenever the phone lies motionless, slowly re-measure the gyro offset.", kind="bool"),
    _p("learn_g", "Refine gravity when resting", True, 0, 1, 1, "",
       "Whenever the phone lies motionless, re-measure the size of g.", kind="bool"),
    _p("auto_mag", "Auto-calibrate magnetometer", True, 0, 1, 1, "",
       "Fit the magnetometer offset in the background once you've turned the phone through enough "
       "directions. A manual calibration takes precedence.", kind="bool"),
]

FILTER_INFO = [
    {"key": "complementary", "title": "Complementary",
     "desc": "Integrates the gyro and nudges the result toward gravity and north with fixed time constants."},
    {"key": "madgwick", "title": "Madgwick",
     "desc": "Gradient-descent fusion (Madgwick 2010): one gain, cheap, popular on microcontrollers."},
    {"key": "ekf", "title": "EKF",
     "desc": "Error-state extended Kalman filter: orientation plus gyro bias, linearised corrections."},
    {"key": "ukf", "title": "UKF",
     "desc": "Unscented Kalman filter on the same error state; sigma points instead of Jacobians."},
]


class ParamStore:
    def __init__(self):
        self.values = {g: {p["name"]: p["default"] for p in plist} for g, plist in PARAM_SCHEMA.items()}

    def _spec(self, group, name):
        for p in PARAM_SCHEMA.get(group, ()):
            if p["name"] == name:
                return p
        raise KeyError(f"Unknown parameter {group}.{name}")

    def set(self, group, name, value):
        spec = self._spec(group, name)
        if spec["kind"] == "bool":
            v = bool(value)
        else:
            v = float(value)
            if not math.isfinite(v):
                raise ValueError("Value must be a number")
            v = min(spec["max"], max(spec["min"], v))
        self.values[group][name] = v
        return v

    def reset(self, group):
        for p in PARAM_SCHEMA[group]:
            self.values[group][p["name"]] = p["default"]  # in place: filters keep a reference

    def load(self, data):
        for group, vals in (data or {}).items():
            if group in self.values and isinstance(vals, dict):
                for name, v in vals.items():
                    try:
                        self.set(group, name, v)
                    except (KeyError, ValueError, TypeError):
                        pass


# =============================================================================
# Calibration state
# =============================================================================

class Calibration:
    def __init__(self):
        self.clear_imu()
        self.clear_mag()

    def clear_imu(self):
        self.gyro_bias = np.zeros(3)
        self.acc_scale = 1.0
        self.g = G0
        self.imu_done = False
        self.gyro_noise = None
        self.acc_noise = None

    def clear_mag(self):
        self.mag_offset = np.zeros(3)
        self.mag_scale = np.ones(3)
        self.mag_field = 0.0     # µT; 0 = unknown
        self.mag_dip = None      # radians
        self.mag_source = None   # None | "auto" | "manual"
        self.mag_residual = None
        self.mag_coverage = None

    @property
    def mag_ok(self):
        return self.mag_source is not None

    def apply_mag(self, raw):
        return (raw - self.mag_offset) * self.mag_scale

    def set_mag(self, res, source):
        self.mag_offset = np.asarray(res["offset"], dtype=float)
        self.mag_scale = np.asarray(res.get("scale", (1.0, 1.0, 1.0)), dtype=float)
        self.mag_field = float(res["field"])
        self.mag_dip = res.get("dip")
        self.mag_source = source
        self.mag_residual = res.get("residual")
        self.mag_coverage = res.get("coverage")

    def summary(self):
        def r(v, n=5):
            return None if v is None else [round(float(x), n) for x in v]
        return {
            "imu_done": self.imu_done,
            "gyro_bias": r(self.gyro_bias, 6),
            "acc_scale": self.acc_scale,
            "g": round(self.g, 4),
            "gyro_noise": None if self.gyro_noise is None else round(self.gyro_noise, 6),
            "acc_noise": None if self.acc_noise is None else round(self.acc_noise, 5),
            "mag_source": self.mag_source,
            "mag_offset": r(self.mag_offset, 3),
            "mag_scale": r(self.mag_scale, 4),
            "mag_field": round(self.mag_field, 2),
            "mag_dip": None if self.mag_dip is None else round(math.degrees(self.mag_dip), 1),
            "mag_residual": None if self.mag_residual is None else round(100 * self.mag_residual, 2),
            "mag_coverage": None if self.mag_coverage is None else round(100 * self.mag_coverage),
        }

    def to_json(self):
        d = self.summary()
        d["mag_dip_rad"] = self.mag_dip
        d["mag_residual_raw"] = self.mag_residual
        d["mag_coverage_raw"] = self.mag_coverage
        return d

    def load(self, d):
        if not isinstance(d, dict):
            return
        try:
            self.gyro_bias = np.array(d.get("gyro_bias") or [0, 0, 0], dtype=float)[:3]
            self.acc_scale = float(d.get("acc_scale") or 1.0)
            self.g = float(d.get("g") or G0)
            self.imu_done = bool(d.get("imu_done"))
            self.gyro_noise = d.get("gyro_noise")
            self.acc_noise = d.get("acc_noise")
            if d.get("mag_source") in ("auto", "manual"):
                self.set_mag({"offset": d.get("mag_offset") or [0, 0, 0],
                              "scale": d.get("mag_scale") or [1, 1, 1],
                              "field": d.get("mag_field") or 0.0,
                              "dip": d.get("mag_dip_rad"),
                              "residual": d.get("mag_residual_raw"),
                              "coverage": d.get("mag_coverage_raw")}, d["mag_source"])
        except (TypeError, ValueError):
            self.__init__()


# 26 directions (cube faces, edges and corners) used to measure how well a set
# of magnetometer samples covers the sphere.
_DIRS = []
for _x in (-1, 0, 1):
    for _y in (-1, 0, 1):
        for _z in (-1, 0, 1):
            if (_x, _y, _z) != (0, 0, 0):
                _v = np.array([_x, _y, _z], dtype=float)
                _DIRS.append(_v / np.linalg.norm(_v))
SPHERE_DIRS = np.array(_DIRS)


def _bin_samples(pts, center):
    d = pts - center
    n = np.linalg.norm(d, axis=1)
    n[n < 1e-9] = 1e-9
    return np.argmax((d / n[:, None]) @ SPHERE_DIRS.T, axis=1)


def sphere_fit(pts):
    """Least-squares sphere: returns (center, radius, relative residual)."""
    A = np.hstack([2.0 * pts, np.ones((len(pts), 1))])
    b = np.sum(pts * pts, axis=1)
    sol, *_ = np.linalg.lstsq(A, b, rcond=None)
    c = sol[:3]
    r2 = sol[3] + float(c @ c)
    if r2 <= 0:
        return None
    r = math.sqrt(r2)
    resid = float(np.std(np.linalg.norm(pts - c, axis=1) - r) / r)
    return c, r, resid


def ellipsoid_fit(pts):
    """Axis-aligned ellipsoid: returns (center, scale, radius, residual) or None."""
    # Solve around a rough centre so the origin lies inside the ellipsoid; phone
    # hard-iron offsets are often larger than Earth's field itself.
    sf = sphere_fit(pts)
    c0 = sf[0] if sf is not None else pts.mean(axis=0)
    pts0 = pts - c0
    x, y, z = pts0[:, 0], pts0[:, 1], pts0[:, 2]
    A = np.stack([x * x, y * y, z * z, x, y, z], axis=1)
    sol, *_ = np.linalg.lstsq(A, np.ones(len(pts)), rcond=None)
    a, b, c, d, e, f = sol
    if a <= 0 or b <= 0 or c <= 0:
        return None
    center = c0 + np.array([-d / (2 * a), -e / (2 * b), -f / (2 * c)])
    G = 1.0 + d * d / (4 * a) + e * e / (4 * b) + f * f / (4 * c)
    if G <= 0:
        return None
    radii = np.sqrt(G / np.array([a, b, c]))
    r = float(np.mean(radii))
    scale = r / radii
    cal = (pts - center) * scale
    nr = np.linalg.norm(cal, axis=1)
    resid = float(np.std(nr - r) / r)
    return center, scale, r, resid


def balanced_subset(pts, center, per_bin):
    idx = _bin_samples(pts, center)
    keep = []
    filled = 0
    for k in range(len(SPHERE_DIRS)):
        sel = np.nonzero(idx == k)[0]
        if len(sel) >= 2:
            filled += 1
        keep.extend(sel[-per_bin:].tolist())
    return pts[np.array(sorted(keep), dtype=int)] if keep else pts[:0], filled / len(SPHERE_DIRS)


def fit_magnetometer(pts, acc=None, prefer_ellipsoid=True):
    """Fit hard/soft iron. Returns a result dict (with 'ok' and 'message')."""
    pts = np.asarray(pts, dtype=float)
    if len(pts) < 30:
        return {"ok": False, "message": "Not enough magnetometer samples."}
    center0 = pts.mean(axis=0)
    sf = sphere_fit(pts)
    if sf is not None:
        center0 = sf[0]
    sub, coverage = balanced_subset(pts, center0, 25)
    if len(sub) < 30:
        sub = pts
    sf = sphere_fit(sub)
    if sf is None:
        return {"ok": False, "message": "The samples don't form a sphere; turn the phone more widely."}
    c, r, resid = sf
    res = {"offset": c, "scale": np.ones(3), "field": r, "residual": resid,
           "coverage": coverage, "method": "sphere"}
    if prefer_ellipsoid and coverage >= 0.65:
        ef = ellipsoid_fit(sub)
        if ef is not None:
            ec, es, er, eres = ef
            if np.all(es > 0.7) and np.all(es < 1.4) and eres < resid * 0.9:
                res.update(offset=ec, scale=es, field=er, residual=eres, method="ellipsoid")
    if acc is not None and len(acc) == len(pts):
        a = np.asarray(acc, dtype=float)
        an = np.linalg.norm(a, axis=1)
        good = (an > 0.8 * G0) & (an < 1.2 * G0)
        if np.count_nonzero(good) > 10:
            m = (pts[good] - res["offset"]) * res["scale"]
            m /= np.linalg.norm(m, axis=1)[:, None]
            u = a[good] / an[good][:, None]
            res["dip"] = float(np.median(np.arcsin(np.clip(-np.sum(m * u, axis=1), -1, 1))))
    ok = res["residual"] < 0.08 and 10.0 < res["field"] < 150.0
    if not ok:
        if res["residual"] >= 0.08:
            msg = (f"The fit is poor ({100 * res['residual']:.1f}% scatter). Move away from metal, "
                   "magnets and laptops, then try again.")
        else:
            msg = f"The field strength came out as {res['field']:.0f} µT, which is implausible."
        return dict(res, ok=False, message=msg)
    note = ""
    if not 20.0 < res["field"] < 75.0:
        note = f" The field ({res['field']:.0f} µT) is unusual for Earth's field; something nearby may be magnetic."
    return dict(res, ok=True, message="Magnetometer calibrated." + note)


class CalibrationWizard:
    """Guided calibration: 'imu' (keep still) and 'mag' (turn the phone around)."""

    STILL_SECONDS = 3.0
    MAG_MIN_SECONDS = 8.0
    MAG_TIMEOUT = 45.0

    def __init__(self):
        self.reset()

    def reset(self):
        self.step = None
        self.phase = "idle"
        self.progress = 0.0
        self.message = ""
        self.result = None
        self._pending = None
        self.coverage = 0.0
        self.moving = False
        self._t0 = None
        self._t_last = None
        self._gyr = deque()
        self._acc = deque()
        self._mag = []
        self._mag_acc = []
        self._last_acc = None
        self._last_mag_t = -1e9
        self._last_cov_t = -1e9
        self._finish_requested = False

    @property
    def running(self):
        return self.phase == "running"

    def start(self, step):
        self.reset()
        self.step = step
        self.phase = "running"
        if step == "imu":
            self.message = "Put the phone down on a table and don't touch it."
        else:
            self.message = "Slowly turn the phone through every direction: flip it, roll it, spin it."

    def finish_now(self):
        if self.running and self.step == "mag":
            self._finish_requested = True

    def feed_gyr(self, t, raw):
        if self.running and self.step == "imu":
            self._gyr.append((t, raw))

    def feed_acc(self, t, raw):
        self._last_acc = raw
        if not self.running:
            return
        self._t_last = t
        if self._t0 is None:
            self._t0 = t
        if self.step == "imu":
            self._acc.append((t, raw))
            self._imu_check(t)
        else:
            self._mag_check(t)

    def feed_mag(self, t, raw):
        if not (self.running and self.step == "mag"):
            return
        if t - self._last_mag_t < 0.035:   # ~25 Hz is plenty
            return
        self._last_mag_t = t
        self._mag.append(np.array(raw, dtype=float))
        self._mag_acc.append(None if self._last_acc is None else np.array(self._last_acc, dtype=float))

    def _imu_check(self, t):
        recent_g = [w for (tt, w) in self._gyr if tt > t - 0.5]
        recent_a = [a for (tt, a) in self._acc if tt > t - 0.5]
        if len(recent_g) >= 10 and len(recent_a) >= 10:
            sg = float(np.max(np.std(np.array(recent_g), axis=0)))
            sa = float(np.max(np.std(np.array(recent_a), axis=0)))
            if sg > 0.035 or sa > 0.12:
                self.moving = True
                self.message = "Movement detected. Set the phone down and keep your hands off it."
                self._t0 = t
                self._gyr = deque((tt, w) for (tt, w) in self._gyr if tt > t - 0.1)
                self._acc = deque((tt, a) for (tt, a) in self._acc if tt > t - 0.1)
                self.progress = 0.0
                return
        self.moving = False
        while self._gyr and self._gyr[0][0] < self._t0:
            self._gyr.popleft()
        while self._acc and self._acc[0][0] < self._t0:
            self._acc.popleft()
        self.progress = min(1.0, (t - self._t0) / self.STILL_SECONDS)
        if self.progress < 1.0 or len(self._gyr) < 20 or len(self._acc) < 20:
            if not self.moving:
                self.message = "Hold still…"
            return
        G = np.array([w for _, w in self._gyr])
        A = np.array([a for _, a in self._acc])
        a_mean = A.mean(axis=0)
        a_norm = float(np.linalg.norm(a_mean))
        acc_scale = G0 if 0.6 < a_norm < 1.6 else 1.0   # data in g instead of m/s²
        g = a_norm * acc_scale
        if not 9.0 < g < 10.6:
            self._fail(f"Gravity measured as {g:.2f} m/s², which looks wrong for an accelerometer.")
            return
        up = a_mean / a_norm
        res = {
            "step": "imu", "ok": True,
            "gyro_bias": G.mean(axis=0), "gyro_noise": float(np.mean(np.std(G, axis=0))),
            "acc_scale": acc_scale, "g": g, "acc_noise": float(np.mean(np.std(A, axis=0))) * acc_scale,
            "flat": bool(abs(up[2]) > 0.95),
        }
        note = "" if res["flat"] else " (The phone wasn't flat. That's fine for the gyro.)"
        self._done(res, "Gyro offset and gravity measured." + note)

    def _mag_check(self, t):
        elapsed = t - (self._t0 or t)
        if len(self._mag) >= 30 and t - self._last_cov_t > 0.25:
            self._last_cov_t = t
            pts = np.array(self._mag)
            sf = sphere_fit(pts) if len(pts) > 40 else None
            center = sf[0] if sf is not None and elapsed > 3 else pts.mean(axis=0)
            idx = _bin_samples(pts, center)
            counts = np.bincount(idx, minlength=len(SPHERE_DIRS))
            self.coverage = float(np.count_nonzero(counts >= 2)) / len(SPHERE_DIRS)
        self.progress = max(min(1.0, self.coverage / 0.8), 0.0)
        covered = int(round(self.coverage * len(SPHERE_DIRS)))
        self.message = f"Keep turning the phone. {covered} of {len(SPHERE_DIRS)} directions covered."
        auto_done = self.coverage >= 0.8 and elapsed >= self.MAG_MIN_SECONDS
        if not (auto_done or self._finish_requested or elapsed > self.MAG_TIMEOUT):
            return
        if self.coverage < 0.4:
            if self._finish_requested or elapsed > self.MAG_TIMEOUT:
                self._fail("Not enough directions covered. Turn the phone through more orientations.")
            return
        acc = self._mag_acc
        acc_arr = None
        if all(a is not None for a in acc):
            acc_arr = np.array(acc)
        res = fit_magnetometer(np.array(self._mag), acc_arr)
        if not res.get("ok"):
            self._fail(res.get("message", "Fit failed."))
            return
        res["step"] = "mag"
        self._done(res, res.get("message", "Magnetometer calibrated."))

    def _done(self, res, message):
        self.phase = "done"
        self.progress = 1.0
        self.message = message
        self.result = res
        self._pending = res

    def _fail(self, message):
        self.phase = "failed"
        self.message = message
        self._pending = None

    def take_result(self):
        r, self._pending = self._pending, None
        return r

    def status(self):
        d = {"step": self.step, "phase": self.phase, "progress": round(self.progress, 3),
             "message": self.message, "moving": self.moving,
             "coverage": round(self.coverage, 3)}
        if self.phase == "done" and self.result is not None:
            r = self.result
            if r["step"] == "imu":
                d["result"] = {"gyro_bias": [round(float(v), 5) for v in r["gyro_bias"]],
                               "gyro_noise": round(r["gyro_noise"], 5), "g": round(r["g"], 4),
                               "acc_noise": round(r["acc_noise"], 4), "acc_scale": r["acc_scale"]}
            else:
                d["result"] = {"offset": [round(float(v), 2) for v in r["offset"]],
                               "scale": [round(float(v), 4) for v in r["scale"]],
                               "field": round(float(r["field"]), 2),
                               "residual": round(100 * r["residual"], 2),
                               "coverage": round(100 * r["coverage"]),
                               "method": r.get("method"),
                               "dip": None if r.get("dip") is None else round(math.degrees(r["dip"]), 1)}
        return d


class AutoMagCalibrator:
    """Background hard-iron fit from magnetometer samples gathered during normal use."""

    def __init__(self):
        self.buf = deque(maxlen=1500)
        self.last_t = -1e9
        self.last_fit_t = -1e9
        self.center = None

    def reset(self):
        self.__init__()

    def feed(self, t, raw):
        if t - self.last_t < 0.08:
            return
        self.last_t = t
        self.buf.append(np.array(raw, dtype=float))

    def maybe_fit(self, t, calib):
        if t - self.last_fit_t < 2.0 or len(self.buf) < 80:
            return None
        self.last_fit_t = t
        pts = np.array(self.buf)
        center = self.center
        if center is None:
            sf = sphere_fit(pts)
            center = sf[0] if sf is not None else pts.mean(axis=0)
        sub, coverage = balanced_subset(pts, center, 10)
        if coverage < 0.58 or len(sub) < 40:
            return None
        fit = fit_magnetometer(sub, prefer_ellipsoid=coverage >= 0.7)
        if "offset" not in fit:
            return None
        c, scale, r, resid = fit["offset"], fit["scale"], fit["field"], fit["residual"]
        self.center = c
        if resid > 0.05 or not 15.0 < r < 150.0:
            return None
        if calib.mag_ok:
            cur = (sub - calib.mag_offset) * calib.mag_scale
            nr = np.linalg.norm(cur, axis=1)
            cur_resid = float(np.std(nr) / max(1e-9, float(np.mean(nr))))
            shift = float(np.linalg.norm(c - calib.mag_offset))
            if not (resid < 0.8 * cur_resid or shift > 0.15 * r):
                return None
        return {"offset": c, "scale": scale, "field": r, "residual": resid, "coverage": coverage}


# =============================================================================
# Orientation filters
# Each filter takes bias-corrected gyro (rad/s), accelerometer (m/s², gravity
# included, pointing up at rest) and calibrated magnetometer samples.
# =============================================================================

class FilterCtx:
    def __init__(self):
        self.g = G0          # gravity magnitude
        self.B0 = 0.0        # calibrated field strength (0 = unknown: no gating)
        self.use_mag = True


def accel_weight(a_norm, g, gate):
    dev = abs(a_norm - g)
    if gate <= 0 or dev >= gate:
        return 0.0
    r = dev / gate
    return 1.0 - r * r


def mag_trusted(m_norm, B0, gate):
    return B0 <= 0 or abs(m_norm - B0) <= gate * B0


class FilterBase:
    key = ""

    def __init__(self, params):
        self.p = params            # live dict: edits on the page apply immediately
        self.q = np.array([1.0, 0.0, 0.0, 0.0])
        self.b = np.zeros(3)       # residual gyro bias estimate (rad/s)
        self.initialized = False

    def init(self, q, b=None):
        self.set_q(q)
        self.b = np.zeros(3) if b is None else np.array(b, dtype=float)
        self.initialized = True

    def set_q(self, q):
        self.q = q_normalize(q)

    def get_q(self):
        return self.q

    def shift_bias(self, delta):
        self.b = self.b + delta

    def reset_bias(self):
        """Forget the learned residual bias (after a calibration measured it directly)."""
        self.b = np.zeros(3)

    def _clamp_bias(self):
        # The calibrated offset is removed before the filter, so the residual it
        # estimates is small; a large value means bad measurements, not a real bias.
        n = float(np.linalg.norm(self.b))
        if n > 0.1:
            self.b *= 0.1 / n

    def predict(self, w, dt):
        raise NotImplementedError

    def update_acc(self, a, ctx, dt):
        pass

    def update_mag(self, m, ctx, dt):
        pass

    def diag(self):
        return {}


class ComplementaryFilter(FilterBase):
    """Gyro integration with first-order corrections toward gravity and north
    (an explicit complementary filter on SO(3), Mahony-style)."""
    key = "complementary"

    def predict(self, w, dt):
        self.q = q_normalize(q_mul(self.q, q_from_rotvec((w - self.b) * dt)))

    def update_acc(self, a, ctx, dt):
        n = float(np.linalg.norm(a))
        if n < 1e-6:
            return
        wgt = accel_weight(n, ctx.g, self.p["acc_gate"])
        if wgt <= 0.0:
            return
        e = np.cross(a / n, up_in_body(self.q))     # body-frame rotation error
        k = min(1.0, dt / max(1e-3, self.p["tau_acc"])) * wgt
        self.q = q_normalize(q_mul(self.q, q_from_rotvec(k * e)))
        self.b = self.b - self.p["bias_gain"] * wgt * e * dt
        self._clamp_bias()

    def update_mag(self, m, ctx, dt):
        n = float(np.linalg.norm(m))
        if n < 1e-6 or not mag_trusted(n, ctx.B0, self.p["mag_gate"]):
            return
        R = q_to_R(self.q)
        h = R @ m
        if math.hypot(h[0], h[1]) < 0.05 * n:
            return
        psi = math.atan2(h[0], h[1])                # heading error about world z
        k = min(1.0, dt / max(1e-3, self.p["tau_mag"]))
        self.q = q_normalize(q_mul(q_yaw(k * psi), self.q))
        self.b = self.b - self.p["bias_gain"] * R[2, :] * psi * dt
        self._clamp_bias()


def _madgwick_grad_acc(q, a):
    q0, q1, q2, q3 = q
    f = np.array([2.0 * (q1 * q3 - q0 * q2) - a[0],
                  2.0 * (q0 * q1 + q2 * q3) - a[1],
                  2.0 * (0.5 - q1 * q1 - q2 * q2) - a[2]])
    J = np.array([[-2.0 * q2, 2.0 * q3, -2.0 * q0, 2.0 * q1],
                  [2.0 * q1, 2.0 * q0, 2.0 * q3, 2.0 * q2],
                  [0.0, -4.0 * q1, -4.0 * q2, 0.0]])
    return J.T @ f


def _madgwick_grad_mag(q, m, bx, bz):
    q0, q1, q2, q3 = q
    f = np.array([
        2.0 * bx * (0.5 - q2 * q2 - q3 * q3) + 2.0 * bz * (q1 * q3 - q0 * q2) - m[0],
        2.0 * bx * (q1 * q2 - q0 * q3) + 2.0 * bz * (q0 * q1 + q2 * q3) - m[1],
        2.0 * bx * (q0 * q2 + q1 * q3) + 2.0 * bz * (0.5 - q1 * q1 - q2 * q2) - m[2]])
    J = np.array([
        [-2.0 * bz * q2, 2.0 * bz * q3, -4.0 * bx * q2 - 2.0 * bz * q0, -4.0 * bx * q3 + 2.0 * bz * q1],
        [-2.0 * bx * q3 + 2.0 * bz * q1, 2.0 * bx * q2 + 2.0 * bz * q0, 2.0 * bx * q1 + 2.0 * bz * q3,
         -2.0 * bx * q0 + 2.0 * bz * q2],
        [2.0 * bx * q2, 2.0 * bx * q3 - 4.0 * bz * q1, 2.0 * bx * q0 - 4.0 * bz * q2, 2.0 * bx * q1]])
    return J.T @ f


class MadgwickFilter(FilterBase):
    """Madgwick's gradient-descent AHRS (IMU and MARG forms). Internally it works
    in Madgwick's north-west-up earth frame; q is exposed in ENU."""
    key = "madgwick"
    QC = np.array([SQ12, 0.0, 0.0, SQ12])  # NWU -> ENU: +90 degrees about z

    def __init__(self, params):
        super().__init__(params)
        self.qn = np.array([1.0, 0.0, 0.0, 0.0])
        self.acc = None
        self.acc_w = 0.0
        self.acc_age = 1e9
        self.mag = None
        self.mag_age = 1e9

    def set_q(self, q):
        self.q = q_normalize(q)
        self.qn = q_normalize(q_mul(q_conj(self.QC), self.q))

    def update_acc(self, a, ctx, dt):
        n = float(np.linalg.norm(a))
        if n < 1e-6:
            return
        self.acc = a / n
        self.acc_w = accel_weight(n, ctx.g, self.p["acc_gate"])
        self.acc_age = 0.0

    def update_mag(self, m, ctx, dt):
        n = float(np.linalg.norm(m))
        if n < 1e-6 or not mag_trusted(n, ctx.B0, self.p["mag_gate"]):
            self.mag = None
            return
        self.mag = m / n
        self.mag_age = 0.0

    def predict(self, w, dt):
        q = self.qn
        wc = w - self.b
        qdot = 0.5 * q_mul(q, np.array([0.0, wc[0], wc[1], wc[2]]))
        if self.acc is not None and self.acc_age < 0.1 and self.acc_w > 0.0:
            grad = _madgwick_grad_acc(q, self.acc)
            if self.mag is not None and self.mag_age < 0.15:
                h = q_rotate(q, self.mag)
                grad = grad + _madgwick_grad_mag(q, self.mag, math.hypot(h[0], h[1]), h[2])
            gn = float(np.linalg.norm(grad))
            if gn > 1e-12:
                s = grad / gn
                qdot = qdot - self.p["beta"] * self.acc_w * s
                zeta = self.p["zeta"]
                if zeta > 0.0:
                    self.b = self.b + 2.0 * q_mul(q_conj(q), s)[1:] * zeta * dt
                    self._clamp_bias()
        self.qn = q_normalize(q + qdot * dt)
        self.q = q_normalize(q_mul(self.QC, self.qn))
        self.acc_age += dt
        self.mag_age += dt


class EKFFilter(FilterBase):
    """Multiplicative (error-state) EKF. Nominal state: orientation q and gyro
    bias b. Error state: small body-frame rotation and bias error (6 values).
    The accelerometer measures the gravity direction; the magnetometer is used
    only as a heading measurement so magnetic disturbances can't tilt the model."""
    key = "ekf"
    ACC_GATE = 16.0     # chi-square, 3 dof, ~99.9 %
    MAG_GATE = 9.0      # chi-square, 1 dof, 3 sigma

    def init(self, q, b=None):
        super().init(q, b)
        self.P = np.diag([math.radians(3.0) ** 2] * 3 + [0.01 ** 2] * 3)

    def _Q(self, dt):
        sg, sb = self.p["gyro_noise"], self.p["bias_walk"]
        return np.diag([sg * sg * dt] * 3 + [sb * sb * dt] * 3)

    def _inject(self, dx):
        self.q = q_normalize(q_mul(self.q, q_from_rotvec(dx[:3])))
        self.b = self.b + dx[3:]
        self._clamp_bias()

    def predict(self, w, dt):
        dq = q_from_rotvec((w - self.b) * dt)
        self.q = q_normalize(q_mul(self.q, dq))
        F = np.eye(6)
        F[:3, :3] = q_to_R(dq).T
        F[:3, 3:] = -np.eye(3) * dt
        self.P = F @ self.P @ F.T + self._Q(dt)

    def _correct(self, H, y, Rm, gate):
        P = self.P
        S = H @ P @ H.T + Rm
        try:
            nis = float(y @ np.linalg.solve(S, y))
            if nis > gate:
                # Implausible measurement (hand acceleration, a magnet nearby...):
                # inflate its noise instead of letting it yank the state around.
                Rm = Rm * (nis / gate)
                S = H @ P @ H.T + Rm
            K = np.linalg.solve(S, H @ P).T          # P H^T S^-1 (S symmetric)
        except np.linalg.LinAlgError:
            return
        self._inject(K @ y)
        IKH = np.eye(6) - K @ H
        P = IKH @ P @ IKH.T + K @ Rm @ K.T
        self.P = 0.5 * (P + P.T)

    def _acc_meas(self, a, ctx):
        n = float(np.linalg.norm(a))
        if n < 1e-6:
            return None
        dev = abs(n - ctx.g)
        if dev > self.p["acc_gate"]:
            return None
        sig = (self.p["acc_noise"] + self.p["acc_adapt"] * dev) / ctx.g
        return a / n, sig

    def update_acc(self, a, ctx, dt):
        meas = self._acc_meas(a, ctx)
        if meas is None:
            return
        z, sig = meas
        h = up_in_body(self.q)
        H = np.zeros((3, 6))
        H[:, :3] = skew(h)
        self._correct(H, z - h, np.eye(3) * sig * sig, self.ACC_GATE)

    def _mag_ok(self, m, ctx):
        n = float(np.linalg.norm(m))
        return n > 1e-6 and mag_trusted(n, ctx.B0, self.p["mag_gate"])

    def _heading_residual(self, m):
        """Heading of the measured field in the estimated world frame (0 when
        the estimate is right), plus the yaw direction in the body frame."""
        R = q_to_R(self.q)
        h = R @ m
        if h[0] * h[0] + h[1] * h[1] < (0.05 * np.linalg.norm(m)) ** 2:
            return None
        return math.atan2(h[0], h[1]), R[2, :]

    def update_mag(self, m, ctx, dt):
        if not self._mag_ok(m, ctx):
            return
        hr = self._heading_residual(m)
        if hr is None:
            return
        z0, yaw_axis = hr
        # Yaw-only measurement: a disturbed magnetometer can turn the heading
        # but can never tilt the model or push the tilt part of the gyro bias.
        H = np.zeros((1, 6))
        H[0, :3] = -yaw_axis
        sig = math.radians(self.p["mag_noise"])
        self._correct(H, np.array([-z0]), np.array([[sig * sig]]), self.MAG_GATE)

    def reset_bias(self):
        super().reset_bias()
        if hasattr(self, "P"):
            self.P[3:, :] = 0.0
            self.P[:, 3:] = 0.0
            self.P[3:, 3:] = np.eye(3) * 0.005 ** 2

    def diag(self):
        return {"att_sigma_deg": [round(math.degrees(math.sqrt(max(0.0, v))), 3) for v in np.diag(self.P)[:3]]}


class UKFFilter(EKFFilter):
    """Unscented Kalman filter on the same 6-element error state (USQUE-style):
    sigma points are small rotations applied to the nominal quaternion."""
    key = "ukf"
    N = 6

    def _ut(self):
        n = self.N
        a, b, k = self.p["alpha"], self.p["beta_ut"], self.p["kappa"]
        c = a * a * (n + k)                   # n + lambda
        lam = c - n
        Wm = np.full(2 * n + 1, 0.5 / c)
        Wc = Wm.copy()
        Wm[0] = lam / c
        Wc[0] = lam / c + (1.0 - a * a + b)
        return c, Wm, Wc

    def _sigmas(self, c):
        P = 0.5 * (self.P + self.P.T)
        try:
            L = np.linalg.cholesky(c * P)
        except np.linalg.LinAlgError:
            ev, V = np.linalg.eigh(P)
            P = (V * np.clip(ev, 1e-12, None)) @ V.T
            self.P = P
            L = np.linalg.cholesky(c * P + 1e-15 * np.eye(self.N))
        X = np.zeros((2 * self.N + 1, self.N))
        X[1:self.N + 1] = L.T
        X[self.N + 1:] = -L.T
        return X

    def _sigma_quats(self, X):
        return qb_mul(np.broadcast_to(self.q, (len(X), 4)), qb_from_rotvec(X[:, :3]))

    def predict(self, w, dt):
        c, Wm, Wc = self._ut()
        X = self._sigmas(c)
        Qs = self._sigma_quats(X)
        Bs = self.b + X[:, 3:]
        Qs = qb_mul(Qs, qb_from_rotvec((w - Bs) * dt))
        q0 = q_normalize(Qs[0])
        dQ = qb_mul(np.broadcast_to(q_conj(q0), Qs.shape), Qs)
        Y = np.hstack([qb_to_rotvec(dQ), X[:, 3:]])
        mean = Wm @ Y
        self.q = q_normalize(q_mul(q0, q_from_rotvec(mean[:3])))
        self.b = self.b + mean[3:]
        self._clamp_bias()
        D = Y - mean
        P = (D.T * Wc) @ D + self._Q(dt)
        self.P = 0.5 * (P + P.T)

    def _update(self, X, Wm, Wc, Z, z, Rm, gate, angular=False):
        zbar = Wm @ Z
        Dz = Z - zbar
        y = z - zbar
        if angular:
            y = np.array([wrap_pi(float(y[0]))])
        Pzz0 = (Dz.T * Wc) @ Dz
        Pzz = Pzz0 + Rm
        Pxz = (X.T * Wc) @ Dz
        try:
            nis = float(y @ np.linalg.solve(Pzz, y))
            if nis > gate:
                Pzz = Pzz0 + Rm * (nis / gate)
            K = np.linalg.solve(Pzz, Pxz.T).T
        except np.linalg.LinAlgError:
            return
        self._inject(K @ y)
        P = self.P - K @ Pzz @ K.T
        self.P = 0.5 * (P + P.T)

    def update_acc(self, a, ctx, dt):
        meas = self._acc_meas(a, ctx)
        if meas is None:
            return
        z, sig = meas
        c, Wm, Wc = self._ut()
        X = self._sigmas(c)
        Z = qb_up_in_body(self._sigma_quats(X))
        self._update(X, Wm, Wc, Z, z, np.eye(3) * sig * sig, self.ACC_GATE)

    def update_mag(self, m, ctx, dt):
        if not self._mag_ok(m, ctx):
            return
        hr = self._heading_residual(m)
        if hr is None:
            return
        z0, yaw_axis = hr
        c, Wm, Wc = self._ut()
        X = self._sigmas(c)
        # Each sigma point's heading residual, counting only its yaw deviation
        # (same robustness rule as the EKF: the magnetometer only steers heading).
        zs = z0 - X[:, :3] @ yaw_axis
        sig = math.radians(self.p["mag_noise"])
        self._update(X, Wm, Wc, zs[:, None], np.array([0.0]), np.array([[sig * sig]]), self.MAG_GATE, angular=True)


FILTER_CLASSES = {
    "complementary": ComplementaryFilter,
    "madgwick": MadgwickFilter,
    "ekf": EKFFilter,
    "ukf": UKFFilter,
}


# =============================================================================
# Stillness detection and position estimate
# =============================================================================

class StillDetector:
    """Three levels of calm, from loosest to strictest:
    still   - low rotation and low linear acceleration (drives zero-velocity updates)
    quiet   - low rotation and |a| close to g, independent of the orientation estimate
    resting - lying motionless (no hand tremor), used to refine biases"""

    def __init__(self):
        self.reset()

    def reset(self):
        self.gyro_ema = 0.0        # |omega| (bias-corrected), smoothed
        self.dev_ema = 0.0         # ||a| - g|, smoothed
        self.lin_ema = 0.0         # |world linear acceleration|, smoothed
        self.w_mean = None         # raw gyro mean (for resting detection)
        self.jitter = 1.0          # gyro deviation from its own mean
        self.still_time = 0.0
        self.quiet_time = 0.0
        self.rest_time = 0.0
        self.still = False

    @staticmethod
    def _k(dt, tau):
        return 1.0 - math.exp(-dt / tau) if dt > 0 else 0.0

    def update_gyro(self, w_corr, w_raw, dt):
        k = self._k(dt, 0.08)
        self.gyro_ema += k * (float(np.linalg.norm(w_corr)) - self.gyro_ema)
        if self.w_mean is None:
            self.w_mean = np.array(w_raw, dtype=float)
        self.w_mean = self.w_mean + self._k(dt, 0.3) * (w_raw - self.w_mean)
        self.jitter += self._k(dt, 0.3) * (float(np.linalg.norm(w_raw - self.w_mean)) - self.jitter)

    def update_acc(self, dev, lin, dt, thr_g, thr_a, t_min):
        k = self._k(dt, 0.08)
        self.dev_ema += k * (dev - self.dev_ema)
        self.lin_ema += k * (lin - self.lin_ema)
        calm = self.gyro_ema < thr_g
        self.still_time = self.still_time + dt if (calm and self.lin_ema < thr_a) else 0.0
        self.still = self.still_time >= t_min
        self.quiet_time = self.quiet_time + dt if (calm and self.dev_ema < 0.15) else 0.0
        rest = self.jitter < 0.012 and self.dev_ema < 0.1 and self.lin_ema < 0.25
        self.rest_time = self.rest_time + dt if rest else 0.0
        return self.still

    @property
    def quiet(self):
        return self.quiet_time > 0.3

    @property
    def resting(self):
        return self.rest_time > 0.6


class PositionEstimator:
    def __init__(self):
        self.reset()

    def reset(self):
        self.p = np.zeros(3)
        self.v = np.zeros(3)
        self.bias_w = np.zeros(3)
        self.a_lin = np.zeros(3)

    def update(self, a_body, q, g, dt, still, P, resting=False):
        if dt <= 0:
            return
        if not P["enabled"]:
            k = math.exp(-dt / 0.3)
            self.p *= k
            self.v *= k
            self.a_lin[:] = 0.0
            return
        a_w = q_to_R(q) @ a_body
        a_w[2] -= g
        if P["bias_learn"]:
            if resting:
                self.bias_w += (a_w - self.bias_w) * min(1.0, dt / 1.5)
            a_w = a_w - self.bias_w
        n = float(np.linalg.norm(a_w))
        db = P["deadband"]
        a_w = a_w * (max(0.0, n - db) / n) if n > 1e-9 else a_w * 0.0
        self.a_lin = a_w
        self.v += a_w * dt
        if still and P["zupt"]:
            self.v *= math.exp(-dt / 0.04)
        if P["vel_tau"] > 0:
            self.v *= math.exp(-dt / P["vel_tau"])
        self.p += self.v * dt
        if P["pos_tau"] > 0:
            self.p *= math.exp(-dt / P["pos_tau"])
        n = float(np.linalg.norm(self.p))
        r = P["max_range"]
        if n > r:
            self.p *= r / n
            radial = self.p / max(1e-9, float(np.linalg.norm(self.p)))
            out = float(self.v @ radial)
            if out > 0:
                self.v -= out * radial

    def rotate(self, Rz):
        self.p = Rz @ self.p
        self.v = Rz @ self.v
        self.bias_w = Rz @ self.bias_w


# =============================================================================
# Data sources: the phyphox remote-access API and a simulated phone
# =============================================================================

class SourceError(Exception):
    pass


class SourceReset(Exception):
    """phyphox switched to another experiment; buffers must be rediscovered."""


class ApiError(Exception):
    def __init__(self, message, code=400):
        super().__init__(message)
        self.code = code


NET_ERRORS = (urllib.error.URLError, OSError, http.client.HTTPException, ValueError)


def friendly_net_error(e, host):
    if isinstance(e, urllib.error.HTTPError):
        return f"{host} answered with HTTP {e.code}. Is this the address phyphox shows for remote access?"
    reason = getattr(e, "reason", e)
    err = getattr(reason, "errno", None)
    text = str(reason)
    low = text.lower()
    if isinstance(reason, (socket.timeout, TimeoutError)) or "timed out" in low:
        return (f"No answer from {host}. Check that the phone and this computer are on the same Wi-Fi, "
                "that phyphox is open on screen and that remote access is on.")
    if err in (61, 111) or "refused" in low:
        return (f"{host} refused the connection. In phyphox, open the experiment, choose "
                "\"Allow remote access\" from its menu, and check the port number.")
    if err in (65, 113, 51, 101) or "no route" in low or "unreachable" in low:
        return (f"No route to {host}. Check that both devices are on the same network. On macOS, if you "
                "started this script from VS Code, iTerm or another app instead of Terminal, allow that app "
                "under System Settings > Privacy & Security > Local Network.")
    if isinstance(reason, socket.gaierror) or "nodename" in low or "name or service" in low:
        return f"Couldn't find {host}. Type the numeric address phyphox shows, such as 192.168.1.23."
    return f"Couldn't reach {host}: {text}"


def phyphox_candidates(address):
    """Base URLs to try for what the user typed. Without a port we try 80
    (phyphox on iOS) and then 8080 (phyphox on Android)."""
    a = (address or "").strip()
    if not a:
        raise SourceError("Type the address phyphox shows, such as 192.168.1.23.")
    if any(ch.isspace() for ch in a):
        raise SourceError(f"\"{address}\" doesn't look like an address. Type it as phyphox shows it, "
                          "such as 192.168.1.23.")
    if "://" not in a:
        a = "http://" + a
    try:
        u = urllib.parse.urlsplit(a)
        port = u.port
    except ValueError:
        raise SourceError(f"\"{address}\" doesn't look like an address.")
    if u.scheme not in ("http", "https") or not u.hostname:
        raise SourceError(f"\"{address}\" doesn't look like an address.")
    host = u.hostname
    hp = f"[{host}]" if ":" in host else host
    if port:
        return [f"{u.scheme}://{hp}:{port}"]
    return [f"{u.scheme}://{hp}", f"{u.scheme}://{hp}:8080"]


SOURCE_KEYS = {"accelerometer": "acc", "gyroscope": "gyr", "magnetic_field": "mag",
               "magnetometer": "mag", "magneticfield": "mag", "attitude": "att",
               "linear_acceleration": "lin"}
SENSOR_COMPONENTS = {"acc": ("x", "y", "z"), "gyr": ("x", "y", "z"), "mag": ("x", "y", "z"),
                     "att": ("x", "y", "z", "abs"), "lin": ("x", "y", "z")}
DEFAULT_BUFFERS = {
    "acc": {"x": "accX", "y": "accY", "z": "accZ", "t": "acc_time"},
    "gyr": {"x": "gyrX", "y": "gyrY", "z": "gyrZ", "t": "gyr_time"},
    "mag": {"x": "magX", "y": "magY", "z": "magZ", "t": "mag_time"},
    "att": {"x": "attX", "y": "attY", "z": "attZ", "abs": "attW", "t": "att_time"},
    "lin": {"x": "linX", "y": "linY", "z": "linZ", "t": "lin_time"},
}


def parse_config_inputs(cfg):
    """Map phyphox /config 'inputs' to {sensor: {component: buffer}}. Written
    defensively because the exact JSON layout differs between app versions."""
    found = {}
    inputs = cfg.get("inputs") if isinstance(cfg, dict) else None
    if not isinstance(inputs, list):
        return found
    for inp in inputs:
        if not isinstance(inp, dict):
            continue
        src = str(inp.get("source") or inp.get("type") or inp.get("sensor") or "").strip().lower()
        key = SOURCE_KEYS.get(src.replace(" ", "_"))
        if key is None or key in found:
            continue
        mapping = {}

        def take(comp, buf):
            if isinstance(comp, str) and isinstance(buf, str) and buf:
                mapping.setdefault(comp.strip().lower(), buf)

        outs = inp.get("outputs", inp.get("output"))
        if isinstance(outs, dict):
            for k, v in outs.items():
                take(k, v)
        elif isinstance(outs, list):
            for o in outs:
                if isinstance(o, dict):
                    if "buffer" in o:
                        take(o.get("component") or o.get("name") or "x", o.get("buffer"))
                    else:
                        for k, v in o.items():
                            take(k, v)
        need = SENSOR_COMPONENTS[key] + ("t",)
        if all(c in mapping for c in need):
            found[key] = {c: mapping[c] for c in need}
    return found


def _finite(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _buffer_values(buf, name):
    entry = buf.get(name)
    vals = entry.get("buffer") if isinstance(entry, dict) else entry
    return vals if isinstance(vals, list) else []


class PhyphoxSource:
    kind = "phyphox"

    def __init__(self, address):
        self.address = address
        self.base = None
        self.title = ""
        self.sensors = {}
        self.last_t = {}
        self.session = None
        self.measuring = None
        self.rtt_ms = None
        self.fail_count = 0
        self.next_try = 0.0
        self.last_data = time.monotonic()
        self.last_probe = 0.0
        self.cleared = False
        # Bypass any system proxy: the phone is on the local network.
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def describe(self):
        return self.base or self.address

    def _host(self, base=None):
        return urllib.parse.urlsplit(base or self.base or "http://" + self.address).netloc

    def _get(self, path, base=None, timeout=2.5):
        url = (base or self.base) + path
        # phyphox's server misbehaves with keep-alive, so every request closes.
        req = urllib.request.Request(url, headers={"Connection": "close", "Accept": "application/json",
                                                   "User-Agent": f"phyphox-imu-viz/{VERSION}"})
        t0 = time.perf_counter()
        with self._opener.open(req, timeout=timeout) as r:
            raw = r.read()
        ms = (time.perf_counter() - t0) * 1000.0
        self.rtt_ms = ms if self.rtt_ms is None else 0.8 * self.rtt_ms + 0.2 * ms
        try:
            return json.loads(raw.decode("utf-8", "replace"))
        except ValueError:
            raise SourceError(f"{self._host(base)} didn't answer with phyphox data. "
                              "Is that the address phyphox shows for remote access?")

    def connect(self):
        first_err = None
        for base in phyphox_candidates(self.address):
            try:
                try:
                    cfg = self._get("/config", base=base, timeout=3.0)
                except urllib.error.HTTPError:
                    cfg = None          # phyphox before 1.1.6 has no /config
                except SourceError:
                    cfg = None
                if not (isinstance(cfg, dict) and "buffers" in cfg):
                    st = self._get("/get?dummy", base=base, timeout=3.0)
                    if not (isinstance(st, dict) and "status" in st):
                        raise SourceError(f"{self._host(base)} answered, but it isn't phyphox.")
                    cfg = {}
            except SourceError as e:
                first_err = first_err or str(e)
                continue
            except NET_ERRORS as e:
                first_err = first_err or friendly_net_error(e, self._host(base))
                continue
            # This base is phyphox; from here on errors are final.
            self.base = base
            try:
                self._discover(cfg)
                self._init_thresholds()
            except NET_ERRORS as e:
                raise SourceError(friendly_net_error(e, self._host()))
            return
        raise SourceError(first_err or "Couldn't connect.")

    def _discover(self, cfg):
        self.title = str(cfg.get("localTitle") or cfg.get("title") or "")
        found = parse_config_inputs(cfg)
        names = set()
        for b in cfg.get("buffers") or []:
            if isinstance(b, dict) and isinstance(b.get("name"), str):
                names.add(b["name"])
            elif isinstance(b, str):
                names.add(b)
        for key, m in DEFAULT_BUFFERS.items():
            if key not in found and names and all(v in names for v in m.values()):
                found[key] = dict(m)
        if not names and not found:
            probe = "&".join(urllib.parse.quote(n, safe="") for m in DEFAULT_BUFFERS.values() for n in m.values())
            have = set((self._get("/get?" + probe).get("buffer") or {}).keys())
            for key, m in DEFAULT_BUFFERS.items():
                if all(v in have for v in m.values()):
                    found[key] = dict(m)
        if "acc" not in found:
            if "lin" in found:
                raise SourceError("This experiment streams acceleration without g, but tilt needs gravity. "
                                  "Use the Accelerometer (with g) in the experiment.")
            raise SourceError("This phyphox experiment has no accelerometer. Create a \"New simple "
                              "experiment\" with Accelerometer, Gyroscope and Magnetometer.")
        found.pop("lin", None)
        self.sensors = found

    def _latest_times(self):
        names = [s["t"] for s in self.sensors.values()]
        resp = self._get("/get?" + "&".join(urllib.parse.quote(n, safe="") for n in names))
        buf = resp.get("buffer") or {}
        out = {}
        for key, s in self.sensors.items():
            vals = _buffer_values(buf, s["t"])
            out[key] = float(vals[-1]) if vals and _finite(vals[-1]) else None
        return out, resp.get("status") or {}

    def _init_thresholds(self):
        # Skip whatever is already recorded: start streaming from "now".
        self.last_t, st = self._latest_times()
        self.session = st.get("session")
        self.measuring = st.get("measuring")
        self.last_data = time.monotonic()

    def poll(self):
        now = time.monotonic()
        if now < self.next_try:
            return None
        parts = []
        for key, s in self.sensors.items():
            lt = self.last_t.get(key)
            # Ask from just below the last time we have; duplicates are dropped
            # below, so this works whether phyphox treats the threshold as
            # inclusive or exclusive.
            thr = repr(lt - 1e-6) if lt is not None else "-1"
            tq = urllib.parse.quote(s["t"], safe="")
            parts.append(f"{tq}={thr}")
            for comp in SENSOR_COMPONENTS[key]:
                parts.append(f"{urllib.parse.quote(s[comp], safe='')}={thr}%7C{tq}")
        try:
            resp = self._get("/get?" + "&".join(parts))
        except SourceError:
            self.fail_count += 1
            self.next_try = now + min(2.0, 0.25 * self.fail_count)
            raise
        except NET_ERRORS as e:
            self.fail_count += 1
            self.next_try = now + min(2.0, 0.25 * self.fail_count)
            raise SourceError(friendly_net_error(e, self._host()))
        self.fail_count = 0
        st = resp.get("status") or {}
        self.measuring = st.get("measuring")
        sess = st.get("session")
        if sess is not None and self.session is not None and sess != self.session:
            self.session = sess
            raise SourceReset("phyphox switched experiments")
        if self.session is None:
            self.session = sess
        buf = resp.get("buffer") or {}
        batch = {}
        for key, s in self.sensors.items():
            cols = [_buffer_values(buf, s["t"])] + [_buffer_values(buf, s[c]) for c in SENSOR_COMPONENTS[key]]
            n = min(len(c) for c in cols)   # iOS may append to some buffers mid-request
            lt = self.last_t.get(key)
            rows = []
            for i in range(n):
                row = [c[i] for c in cols]
                if not all(_finite(v) for v in row):
                    continue
                t = float(row[0])
                if lt is not None and t <= lt + 1e-7:
                    continue
                rows.append(tuple(float(v) for v in row))
                lt = t
            if rows:
                batch[key] = rows
                self.last_t[key] = lt
        if batch:
            self.last_data = now
        elif self.measuring and now - self.last_data > 1.5 and now - self.last_probe > 1.5:
            self.last_probe = now
            self._check_cleared()
        return batch or None

    def _check_cleared(self):
        """Detect the user clearing the data in phyphox (time restarts at 0)."""
        try:
            latest, _ = self._latest_times()
        except (SourceError,) + NET_ERRORS:
            return
        for key, lt in list(self.last_t.items()):
            new = latest.get(key)
            if lt is not None and (new is None or new < lt - 0.5):
                self.last_t[key] = None
                self.cleared = True

    def control(self, cmd):
        resp = self._get("/control?cmd=" + urllib.parse.quote(cmd, safe=""), timeout=3.0)
        return bool(resp.get("result"))


def local_ipv4_addresses():
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("10.255.255.255", 1))   # no packet is sent; this just picks the interface
            ips.append(s.getsockname()[0])
        finally:
            s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip not in ips:
                ips.append(ip)
    except OSError:
        pass
    return [ip for ip in ips if not ip.startswith(("127.", "169.254.", "0."))][:3]


def scan_for_phyphox(timeout=0.7):
    """Look for phyphox remote access on ports 80 and 8080 of this computer's /24 networks."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    mine = local_ipv4_addresses()
    targets = []
    for ip in mine:
        a, b, c, _ = ip.split(".")
        for h in range(1, 255):
            host = f"{a}.{b}.{c}.{h}"
            if host != ip:
                targets.append((host, 80))
                targets.append((host, 8080))

    def fetch(url, t):
        req = urllib.request.Request(url, headers={"Connection": "close"})
        with opener.open(req, timeout=t) as r:
            return json.loads(r.read(262144).decode("utf-8", "replace"))

    def probe(target):
        host, port = target
        base = f"http://{host}" if port == 80 else f"http://{host}:{port}"
        try:
            data = fetch(base + "/get?dummy", timeout)
            st = data.get("status") if isinstance(data, dict) else None
            if not (isinstance(st, dict) and "measuring" in st):
                return None
        except Exception:
            return None
        title = ""
        try:
            cfg = fetch(base + "/config", 1.5)
            title = str(cfg.get("localTitle") or cfg.get("title") or "")
        except Exception:
            pass
        return {"address": base, "title": title}

    found = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=96) as ex:
        for r in ex.map(probe, targets):
            if r:
                found.append(r)
    nets = [".".join(ip.split(".")[:3]) + ".x" for ip in mine]
    return found, nets


def _smoothstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3.0 - 2.0 * x)


class DemoSource:
    """A simulated phone in someone's hand: realistic noise, gyro bias,
    accelerometer bias and magnetometer hard/soft-iron errors. It also plays
    along with the calibration wizard (lies flat, then tumbles)."""
    kind = "demo"
    title = "Simulated phone"

    def __init__(self, seed=7):
        self.rng = np.random.default_rng(seed)
        self.t0 = time.monotonic()
        self.rates = {"acc": 100.0, "gyr": 100.0, "mag": 50.0}
        self.next_t = {"acc": 0.0031, "gyr": 0.0057, "mag": 0.0113}
        self.gen_t = 0.0
        self.measuring = True
        self.rtt_ms = None
        self.cleared = False
        self.sensors = {"acc": True, "gyr": True, "mag": True}
        self.acc_bias = np.array([0.04, -0.03, 0.05])
        self.gyr_bias = np.array([0.011, -0.007, 0.004])
        dip = math.radians(61.0)
        self.m_world = 47.0 * np.array([0.0, math.cos(dip), -math.sin(dip)])
        self.hard_iron = np.array([28.0, -17.0, -46.0])
        self.soft_iron = np.array([1.04, 0.97, 1.0])
        self.heading = math.radians(-35.0)       # the simulated person faces 35° east of north
        self.scenario = "normal"
        self.fn = self._normal
        self._target_fn = self._normal
        self._blend_end = -1.0

    def describe(self):
        return "simulated phone"

    def now(self):
        return time.monotonic() - self.t0

    def control(self, cmd):
        return True

    # --- trajectories ------------------------------------------------------
    def _normal(self, t):
        ph = t % 9.0                                   # 7 s of waving, 2 s held still
        env = _smoothstep(ph / 0.8) * (1.0 - _smoothstep((ph - 6.2) / 0.8))
        yaw = self.heading + env * (0.55 * math.sin(0.37 * t) + 0.22 * math.sin(0.95 * t + 1.0))
        pitch = math.radians(52.0) + env * (0.32 * math.sin(0.58 * t + 0.5) + 0.12 * math.sin(1.7 * t))
        roll = env * (0.45 * math.sin(0.47 * t + 2.0) + 0.15 * math.sin(1.35 * t + 0.3))
        p = env * np.array([0.16 * math.sin(1.9 * t) + 0.05 * math.sin(4.3 * t + 1.0),
                            0.07 * math.sin(1.25 * t + 1.0),
                            0.09 * math.sin(2.7 * t + 0.4)])
        return q_from_zxy(yaw, pitch, roll), rot_z(self.heading) @ p

    def _still(self, t):
        return q_yaw(self.heading), np.array([0.0, 0.0, -0.12])

    def _tumble(self, t):
        q = q_mul(q_mul(q_yaw(self.heading + 0.9 * t), q_axis(0, 0.63 * t)), q_axis(1, 0.41 * t))
        return q, np.zeros(3)

    def set_scenario(self, name):
        if name == self.scenario:
            return
        new = {"normal": self._normal, "still": self._still, "tumble": self._tumble}[name]
        old = self.fn
        ts = self.now()

        def blended(t, old=old, new=new, ts=ts):
            w = _smoothstep((t - ts) / 1.2)
            if w <= 0.0:
                return old(t)
            if w >= 1.0:
                return new(t)
            qa, pa = old(t)
            qb, pb = new(t)
            return q_slerp(qa, qb, w), pa + (pb - pa) * w

        self.fn = blended
        self._target_fn = new
        self._blend_end = ts + 1.3
        self.scenario = name

    def truth(self, t):
        return self.fn(t)

    def _sample(self, key, t):
        if key == "gyr":
            h = 0.002
            qa, _ = self.truth(t - h)
            qb, _ = self.truth(t + h)
            w = q_to_rotvec(q_mul(q_conj(qa), qb)) / (2.0 * h)
            return w + self.gyr_bias + self.rng.normal(0.0, 0.004, 3)
        q, p = self.truth(t)
        R = q_to_R(q)
        if key == "acc":
            h = 0.004
            _, pa = self.truth(t - h)
            _, pb = self.truth(t + h)
            a_lin = (pb - 2.0 * p + pa) / (h * h)
            return R.T @ (a_lin + np.array([0.0, 0.0, G0])) + self.acc_bias + self.rng.normal(0.0, 0.02, 3)
        m = self.soft_iron * (R.T @ self.m_world) + self.hard_iron
        return m + self.rng.normal(0.0, 0.35, 3)

    def poll(self):
        now = self.now()
        if now - self.gen_t < 0.018:                   # phyphox-like chunks of ~20 ms
            return None
        for key in self.next_t:
            if now - self.next_t[key] > 2.0:            # the computer slept; skip ahead
                self.next_t[key] = now - 0.05
        batch = {}
        for key, rate in self.rates.items():
            rows = []
            while self.next_t[key] <= now:
                t = self.next_t[key]
                v = self._sample(key, t)
                rows.append((t, float(v[0]), float(v[1]), float(v[2])))
                self.next_t[key] = t + (1.0 / rate) * (1.0 + 0.02 * float(self.rng.standard_normal()))
            if rows:
                batch[key] = rows
        self.gen_t = now
        if now > self._blend_end + 0.1 and self.fn is not self._target_fn:
            self.fn = self._target_fn
        if batch:
            tt = max(rows[-1][0] for rows in batch.values())
            batch["truth"] = self.truth(tt)
        return batch or None


# =============================================================================
# Engine: runs the source, the filter, the position estimate and calibration
# =============================================================================

class RateMeter:
    def __init__(self):
        self.times = deque(maxlen=300)

    def add(self, t):
        self.times.append(t)

    def rate(self):
        if len(self.times) < 5:
            return 0.0
        span = self.times[-1] - self.times[0]
        return (len(self.times) - 1) / span if span > 0 else 0.0


class Broadcaster:
    """Fan-out of server-sent events to every open browser tab."""

    def __init__(self):
        self._lock = threading.Lock()
        self._subs = set()

    def subscribe(self):
        q = queue.Queue(maxsize=300)
        with self._lock:
            self._subs.add(q)
        return q

    def unsubscribe(self, q):
        with self._lock:
            self._subs.discard(q)

    @property
    def count(self):
        return len(self._subs)

    def publish(self, event, data):
        with self._lock:
            subs = list(self._subs)
        for q in subs:
            try:
                q.put_nowait((event, data))
            except queue.Full:
                try:
                    q.get_nowait()
                    q.put_nowait((event, data))
                except (queue.Empty, queue.Full):
                    pass


def _r(v, n):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return round(v, n) if math.isfinite(v) else None


def _rl(vec, n):
    return [_r(v, n) for v in vec]


class Engine:
    ORDER = {"gyr": 0, "acc": 1, "mag": 2}

    def __init__(self, settings_path=None, poll_hz=40.0):
        self.lock = threading.RLock()
        self.bus = Broadcaster()
        self.settings_path = settings_path
        self.params = ParamStore()
        self.calib = Calibration()
        self.filter_key = "ekf"
        self.mode = "9axis"
        self.address = ""
        self._load_settings()
        self.ctx = FilterCtx()
        self.ctx.g = self.calib.g
        self.ctx.B0 = self.calib.mag_field if self.calib.mag_ok else 0.0
        self.ctx.use_mag = self.mode == "9axis"
        self.filter = FILTER_CLASSES[self.filter_key](self.params.values[self.filter_key])
        self.pos = PositionEstimator()
        self.still = StillDetector()
        self.wizard = CalibrationWizard()
        self.automag = AutoMagCalibrator()
        self.display_yaw = 0.0
        self.source = None
        self.state = "idle"
        self.message = "Not connected. Type the address phyphox shows, or try the demo."
        self.notice = None
        self._notice_until = 0.0
        self.poll_period = 1.0 / max(1.0, float(poll_hz))
        self.running = False
        self._thread = None
        self._gen = 0
        self._save_due = None
        self._last_pub = 0.0
        self._last_status = 0.0
        self._last_calib_pub = 0.0
        self._last_rest_save = 0.0
        self._reset_stream()

    # --- settings ------------------------------------------------------------
    def _load_settings(self):
        if not self.settings_path:
            return
        try:
            with open(self.settings_path, "r", encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            return
        if not isinstance(d, dict):
            return
        if d.get("filter") in FILTER_CLASSES:
            self.filter_key = d["filter"]
        if d.get("mode") in ("6axis", "9axis"):
            self.mode = d["mode"]
        self.params.load(d.get("params"))
        self.calib.load(d.get("calibration"))
        if isinstance(d.get("address"), str):
            self.address = d["address"]

    def _schedule_save(self):
        self._save_due = time.monotonic() + 1.0

    def save_settings(self):
        self._save_due = None
        if not self.settings_path:
            return
        with self.lock:
            d = {"version": VERSION, "filter": self.filter_key, "mode": self.mode,
                 "params": self.params.values, "calibration": self.calib.to_json(),
                 "address": self.address}
        tmp = str(self.settings_path) + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=1)
            os.replace(tmp, self.settings_path)
        except OSError:
            pass

    # --- lifecycle -------------------------------------------------------------
    def start(self):
        self.running = True
        self._thread = threading.Thread(target=self._run, name="imu-engine", daemon=True)
        self._thread.start()

    def stop(self):
        self.running = False
        if self._thread is not None:
            self._thread.join(timeout=3.0)
        self.save_settings()

    def _reset_stream(self):
        self.last_t = {"acc": None, "gyr": None, "mag": None}
        self.last_acc = None
        self.last_mag = None
        self.last_gyr_raw = None
        self.need_init = True
        self.heading_pending = False
        self.rates = {k: RateMeter() for k in ("acc", "gyr", "mag")}
        self.raw_out = {"acc": [], "gyr": [], "mag": []}
        self.t_latest = None
        self.ghost_kind = None
        self.ghost_q = None
        self.ghost_p = None
        self.ghost_align = None
        self.filter.initialized = False
        self.pos.reset()
        self.still.reset()
        self.automag.last_t = -1e9
        self.automag.last_fit_t = -1e9
        self.filter_us = 0.0
        self.wall_last_data = None
        self.display_yaw = 0.0
        self._hd_bad = 0.0
        self._tilt_bad = 0.0

    def _set_source(self, src):
        self.source = src
        if self.wizard.running:
            self.wizard.reset()
        self._reset_stream()
        self.bus.publish("reset", "{}")

    # --- public API (called from HTTP threads) ---------------------------------
    def api(self, path, body):
        if path == "/api/connect":
            self.connect_async(str(body.get("address", "")))
        elif path == "/api/disconnect":
            self.disconnect()
        elif path == "/api/demo":
            if body.get("on", True):
                self.start_demo()
            else:
                self.disconnect()
        elif path == "/api/phyphox":
            return {"ok": True, "result": self.phyphox_control(str(body.get("cmd", "")))}
        elif path == "/api/scan":
            found, nets = scan_for_phyphox()
            return {"ok": True, "found": found, "networks": nets}
        elif path == "/api/settings":
            self.update_settings(body)
        elif path == "/api/param":
            v = self.set_param(str(body.get("group")), str(body.get("name")), body.get("value"))
            return {"ok": True, "value": v}
        elif path == "/api/param/reset":
            self.reset_params(str(body.get("group")))
        elif path == "/api/action":
            self.action(str(body.get("action")))
        elif path == "/api/calibrate":
            self.calibrate(str(body.get("cmd")))
        else:
            raise ApiError("Unknown endpoint", 404)
        return {"ok": True}

    def connect_async(self, address):
        address = (address or "").strip()
        try:
            phyphox_candidates(address)
        except SourceError as e:
            raise ApiError(str(e))
        with self.lock:
            self._gen += 1
            gen = self._gen
            self._set_source(None)
            self.address = address
            self._schedule_save()
            self.state = "connecting"
            self.message = f"Connecting to {address}…"
        self._publish_status(force=True)
        self._publish_config()
        threading.Thread(target=self._connect_worker, args=(address, gen), daemon=True).start()

    def _connect_worker(self, address, gen):
        src = PhyphoxSource(address)
        try:
            src.connect()
        except SourceError as e:
            with self.lock:
                if gen != self._gen:
                    return
                self.state = "error"
                self.message = str(e)
            self._publish_status(force=True)
            return
        with self.lock:
            if gen != self._gen:
                return
            self._set_source(src)
            self.state = "waiting"
            names = {"acc": "accelerometer", "gyr": "gyroscope", "mag": "magnetometer", "att": "iOS attitude"}
            self.message = "Connected. Found " + ", ".join(names[k] for k in src.sensors) + ". Waiting for data…"
        self._publish_status(force=True)
        self._publish_config()

    def disconnect(self):
        with self.lock:
            self._gen += 1
            self._set_source(None)
            self.state = "idle"
            self.message = "Disconnected."
        self._publish_status(force=True)
        self._publish_config()

    def start_demo(self):
        with self.lock:
            self._gen += 1
            self._set_source(DemoSource())
            self.state = "waiting"
            self.message = "Demo: a simulated phone with realistic noise, gyro bias and magnetometer offsets."
        self._publish_status(force=True)
        self._publish_config()

    def phyphox_control(self, cmd):
        src = self.source
        if not isinstance(src, PhyphoxSource):
            raise ApiError("Connect to phyphox first.")
        if cmd not in ("start", "stop", "clear"):
            raise ApiError("Unknown phyphox command")
        try:
            ok = src.control(cmd)
        except SourceError as e:
            raise ApiError(str(e))
        except NET_ERRORS as e:
            raise ApiError(friendly_net_error(e, src._host()))
        if cmd == "clear":
            with self.lock:
                src.last_t = {k: None for k in src.sensors}
                self._reset_stream()
                self.bus.publish("reset", "{}")
        self._publish_status(force=True)
        return ok

    def update_settings(self, body):
        with self.lock:
            f = body.get("filter")
            m = body.get("mode")
            if f is not None:
                if f not in FILTER_CLASSES:
                    raise ApiError("Unknown filter")
                if f != self.filter_key:
                    old = self.filter
                    new = FILTER_CLASSES[f](self.params.values[f])
                    if old.initialized:
                        new.init(old.get_q(), old.b)   # hand over so the model doesn't jump
                    self.filter = new
                    self.filter_key = f
            if m is not None:
                if m not in ("6axis", "9axis"):
                    raise ApiError("Unknown sensor mode")
                if m != self.mode:
                    self.mode = m
                    self.ctx.use_mag = m == "9axis"
                    if m == "9axis" and self.filter.initialized:
                        self._align_heading_to_mag()
                    self.ghost_align = None
            self._schedule_save()
        self._publish_config()
        self._publish_status(force=True)

    def set_param(self, group, name, value):
        with self.lock:
            try:
                v = self.params.set(group, name, value)
            except (KeyError, ValueError, TypeError) as e:
                raise ApiError(str(e))
            self._schedule_save()
        self._publish_config()
        return v

    def reset_params(self, group):
        with self.lock:
            if group not in PARAM_SCHEMA:
                raise ApiError("Unknown parameter group")
            self.params.reset(group)
            self._schedule_save()
        self._publish_config()

    def action(self, name):
        with self.lock:
            if name == "zero_heading":
                if self.filter.initialized:
                    self.display_yaw = forward_heading(self.filter.get_q())
            elif name == "reset_position":
                self.pos.reset()
            elif name == "reset_orientation":
                if self.last_acc is not None:
                    self._initialize()
            else:
                raise ApiError("Unknown action")
        self._publish_state(force=True)

    def calibrate(self, cmd):
        with self.lock:
            if cmd in ("imu", "mag"):
                if self.source is None:
                    raise ApiError("Connect to the phone (or start the demo) first.")
                self.wizard.start(cmd)
                self._demo_scenario("still" if cmd == "imu" else "tumble")
            elif cmd == "finish":
                self.wizard.finish_now()
            elif cmd == "cancel":
                self.wizard.reset()
                self._demo_scenario("normal")
            elif cmd == "clear":
                old = self.calib.gyro_bias.copy()
                self.calib.clear_imu()
                self.calib.clear_mag()
                self.filter.shift_bias(old)
                self.ctx.g = self.calib.g
                self.ctx.B0 = 0.0
                self.automag.reset()
                self._schedule_save()
            else:
                raise ApiError("Unknown calibration command")
        self._publish_calib(force=True)
        self._publish_config()

    def _demo_scenario(self, name):
        if isinstance(self.source, DemoSource):
            self.source.set_scenario(name)

    # --- processing --------------------------------------------------------------
    def process(self, batch, src=None):
        events = []
        for key in ("gyr", "acc", "mag"):
            for row in batch.get(key) or ():
                events.append((row[0], self.ORDER[key], key, row))
        events.sort(key=lambda e: (e[0], e[1]))
        with self.lock:
            if src is not None and src is not self.source:
                return
            if self.source is not None and getattr(self.source, "cleared", False):
                self.source.cleared = False
                self._reset_stream()
                self.bus.publish("reset", "{}")
            t0 = time.perf_counter()
            for t, _, key, row in events:
                v = np.array(row[1:4], dtype=float)
                if key == "gyr":
                    self._on_gyr(t, v)
                elif key == "acc":
                    self._on_acc(t, v)
                else:
                    self._on_mag(t, v)
                self.raw_out[key].append(row)
                self.rates[key].add(t)
                if self.t_latest is None or t > self.t_latest:
                    self.t_latest = t
            if events:
                us = (time.perf_counter() - t0) / len(events) * 1e6
                self.filter_us = us if self.filter_us == 0.0 else 0.9 * self.filter_us + 0.1 * us
                self.wall_last_data = time.monotonic()
                if self.state != "streaming":
                    self.state = "streaming"
                    self.message = ""
            self._handle_ghost(batch)
            self._after_batch()
        self._publish_state()

    def _dt(self, key, t):
        lt = self.last_t[key]
        self.last_t[key] = t
        if lt is None:
            return 0.0
        dt = t - lt
        return dt if 0.0 < dt <= 0.25 else 0.0     # duplicates, reordering and pauses give 0

    def _on_gyr(self, t, raw):
        self.wizard.feed_gyr(t, raw)
        dt = self._dt("gyr", t)
        self.last_gyr_raw = raw
        w = raw - self.calib.gyro_bias
        self.still.update_gyro(w - self.filter.b, raw, dt)
        if self.filter.initialized and dt > 0.0:
            self.filter.predict(w, dt)

    def _on_acc(self, t, raw):
        self.wizard.feed_acc(t, raw)
        dt = self._dt("acc", t)
        a = raw * self.calib.acc_scale
        self.last_acc = a
        n = float(np.linalg.norm(a))
        dev = abs(n - self.ctx.g)
        lin = dev
        if self.filter.initialized:
            aw = q_to_R(self.filter.get_q()) @ a
            aw[2] -= self.ctx.g
            lin = float(np.linalg.norm(aw))
        P = self.params.values["position"]
        still = self.still.update_acc(dev, lin, dt, P["still_gyro"], P["still_acc"], P["still_time"])
        if self.need_init:
            if 0.4 * G0 < n < 1.6 * G0:
                self._initialize()
            return
        if dt <= 0.0:
            return
        if self.last_gyr_raw is None:              # no gyroscope: let the filter's uncertainty grow
            self.filter.predict(np.zeros(3), dt)
        self.filter.update_acc(a, self.ctx, dt)
        self._tilt_watchdog(a, n, dt, self.still.quiet)
        if self.still.resting:
            self._learn_at_rest(dt, n)
        self.pos.update(a, self.filter.get_q(), self.ctx.g, dt, still, P, self.still.resting)

    def _on_mag(self, t, raw):
        self.wizard.feed_mag(t, raw)
        self.automag.feed(t, raw)
        dt = self._dt("mag", t)
        m = self.calib.apply_mag(raw)
        self.last_mag = m
        if self.mode != "9axis" or not self.filter.initialized:
            return
        if self.heading_pending:
            self.heading_pending = False
            self._align_heading_to_mag()
            return
        self.filter.update_mag(m, self.ctx, dt if dt > 0.0 else 0.02)
        self._heading_watchdog(m, dt)

    def _heading_watchdog(self, m, dt):
        """If the heading stays far from the magnetometer's for two seconds (slow
        convergence after a disturbance, or a filter that lost track), snap it."""
        if not self.calib.mag_ok or dt <= 0.0:
            return
        n = float(np.linalg.norm(m))
        if self.ctx.B0 > 0 and abs(n - self.ctx.B0) > 0.2 * self.ctx.B0:
            return
        h = q_to_R(self.filter.get_q()) @ m
        if math.hypot(h[0], h[1]) < 0.05 * n:
            return
        if abs(math.atan2(h[0], h[1])) > math.radians(30.0):
            self._hd_bad += dt
            if self._hd_bad > 2.0:
                self._hd_bad = 0.0
                self._align_heading_to_mag()
                self._set_notice("Heading re-synced to the magnetometer.")
        else:
            self._hd_bad = max(0.0, self._hd_bad - 2.0 * dt)

    def _tilt_watchdog(self, a, n, dt, quiet):
        """Same idea for tilt: while the phone is quiet, gravity is trustworthy."""
        if not quiet or abs(n - self.ctx.g) > 0.3:
            self._tilt_bad = 0.0
            return
        u = a / n
        ub = up_in_body(self.filter.get_q())
        e = np.cross(u, ub)
        s = float(np.linalg.norm(e))
        ang = math.atan2(s, float(u @ ub))
        if ang > math.radians(10.0) and s > 1e-9:
            self._tilt_bad += dt
            if self._tilt_bad > 0.8:
                self._tilt_bad = 0.0
                self.filter.set_q(q_mul(self.filter.get_q(), q_from_rotvec(e / s * ang)))
        else:
            self._tilt_bad = 0.0

    def _initialize(self):
        use_mag = self.mode == "9axis" and self.last_mag is not None
        q = triad(self.last_acc, self.last_mag if use_mag else None)
        self.filter.init(q)
        self.need_init = False
        self.heading_pending = self.mode == "9axis" and not use_mag
        self.display_yaw = forward_heading(q)      # start with the phone facing into the screen
        self.pos.reset()
        self.ghost_align = None

    def _align_heading_to_mag(self):
        if self.last_mag is None:
            self.heading_pending = True
            return
        h = q_to_R(self.filter.get_q()) @ self.last_mag
        if math.hypot(h[0], h[1]) < 1e-6:
            return
        self._rotate_world(math.atan2(h[0], h[1]))

    def _rotate_world(self, ang):
        """Turn the estimate's world frame about vertical while keeping the
        on-screen pose unchanged (used when the heading snaps to north)."""
        self.filter.set_q(q_mul(q_yaw(ang), self.filter.get_q()))
        self.pos.rotate(rot_z(ang))
        self.display_yaw = wrap_pi(self.display_yaw - ang)
        self.ghost_align = None

    def _learn_at_rest(self, dt, a_norm):
        if self.wizard.running:
            return
        opts = self.params.values["calibration"]
        changed = False
        if opts["learn_g"] and abs(a_norm - self.calib.g) < 0.35:
            self.calib.g += (a_norm - self.calib.g) * min(1.0, dt / 6.0)
            self.ctx.g = self.calib.g
            changed = True
        if opts["learn_gyro"] and self.still.w_mean is not None:
            target = self.still.w_mean
            if float(np.linalg.norm(target - self.calib.gyro_bias)) < 0.05:
                old = self.calib.gyro_bias.copy()
                self.calib.gyro_bias = old + (target - old) * min(1.0, dt / 4.0)
                self.filter.shift_bias(old - self.calib.gyro_bias)
                changed = True
        now = time.monotonic()
        if changed and now - self._last_rest_save > 20.0:
            self._last_rest_save = now
            self._schedule_save()

    def _handle_ghost(self, batch):
        tr = batch.get("truth")
        if tr is not None:
            self.ghost_kind = "truth"
            self.ghost_q = np.asarray(tr[0], dtype=float)
            self.ghost_p = np.asarray(tr[1], dtype=float)
        att = batch.get("att")
        if att:
            _, x, y, z, w = att[-1]
            self.ghost_kind = "ios"
            self.ghost_q = q_normalize(np.array([w, x, y, z]))
            self.ghost_p = None
        if self.ghost_q is not None and self.ghost_align is None and self.filter.initialized:
            if self.ghost_kind == "truth" and self.mode == "9axis":
                self.ghost_align = 0.0        # the simulation's world is magnetic ENU too
            else:
                self.ghost_align = wrap_pi(forward_heading(self.ghost_q) - forward_heading(self.filter.get_q()))

    def _after_batch(self):
        res = self.wizard.take_result()
        if res is not None:
            if res["step"] == "imu":
                old = self.calib.gyro_bias.copy()
                self.calib.gyro_bias = np.asarray(res["gyro_bias"], dtype=float)
                self.calib.acc_scale = float(res["acc_scale"])
                self.calib.g = float(res["g"])
                self.calib.gyro_noise = float(res["gyro_noise"])
                self.calib.acc_noise = float(res["acc_noise"])
                self.calib.imu_done = True
                self.ctx.g = self.calib.g
                self.filter.reset_bias()
            else:
                self.calib.set_mag(res, "manual")
                self.ctx.B0 = self.calib.mag_field
                self.automag.center = np.asarray(res["offset"], dtype=float)
                if self.mode == "9axis" and self.filter.initialized:
                    self.heading_pending = True
                    self.filter.reset_bias()   # it was learned against a wrong heading
            self._demo_scenario("normal")
            self._schedule_save()
            self._publish_config()
            self._publish_calib(force=True)
            self._publish_status(force=True)
        opts = self.params.values["calibration"]
        if (opts["auto_mag"] and self.calib.mag_source != "manual" and self.t_latest is not None
                and not self.wizard.running and "mag" in self._sensors()):
            r = self.automag.maybe_fit(self.t_latest, self.calib)
            if r is not None:
                first = not self.calib.mag_ok
                self.calib.set_mag(r, "auto")
                self.ctx.B0 = self.calib.mag_field
                if self.mode == "9axis" and self.filter.initialized:
                    self.heading_pending = True
                    if first:
                        self.filter.reset_bias()
                self._set_notice("Magnetometer calibrated automatically from your movements."
                                 if first else "Magnetometer calibration refreshed.")
                self._schedule_save()
                self._publish_config()
                self._publish_status(force=True)
        if self.wizard.step is not None:
            self._publish_calib()

    def _set_notice(self, text):
        self.notice = text
        self._notice_until = time.monotonic() + 6.0

    def _sensors(self):
        src = self.source
        if src is None:
            return {}
        return src.sensors

    # --- outgoing messages ---------------------------------------------------------
    def _state_msg(self):
        ok = self.filter.initialized
        q = self.filter.get_q() if ok else np.array([1.0, 0.0, 0.0, 0.0])
        qd = q_normalize(q_mul(q_yaw(self.display_yaw), q))
        Rz = rot_z(self.display_yaw)
        gain = self.params.values["position"]["gain"]
        p = Rz @ self.pos.p * gain
        pitch, roll, yaw = euler_zxy(qd)
        msg = {"t": _r(self.t_latest, 4), "ok": ok, "q": _rl(qd, 5), "p": _rl(p, 4),
               "e": [_r(math.degrees(pitch), 2), _r(math.degrees(roll), 2), _r(math.degrees(yaw), 2)],
               "dy": _r(self.display_yaw, 4), "still": bool(self.still.still), "rest": bool(self.still.resting),
               "fb": _rl(self.calib.gyro_bias + self.filter.b, 5), "us": int(self.filter_us)}
        if ok and self.mode == "9axis":
            msg["hd"] = _r(math.degrees(forward_heading(q)) % 360.0, 1)
        for k in ("acc", "gyr", "mag"):
            if self.raw_out[k]:
                msg[k] = [[_r(v, 5) for v in row] for row in self.raw_out[k]]
        if ok and self.ghost_q is not None and self.ghost_align is not None:
            qg = q_mul(q_yaw(self.ghost_align), self.ghost_q)
            msg["gq"] = _rl(q_normalize(q_mul(q_yaw(self.display_yaw), qg)), 5)
            if self.ghost_p is not None:
                msg["gp"] = _rl(Rz @ (rot_z(self.ghost_align) @ self.ghost_p) * gain, 4)
            msg["gk"] = self.ghost_kind
            msg["err"] = _r(math.degrees(q_angle(qg, q)), 2)
        return msg

    def _publish_state(self, force=False):
        now = time.monotonic()
        with self.lock:
            if not force and now - self._last_pub < 1.0 / 60.0:
                return
            self._last_pub = now
            msg = self._state_msg()
            for k in self.raw_out:
                self.raw_out[k] = []
        self.bus.publish("state", json.dumps(msg, separators=(",", ":")))

    def _status_msg(self):
        now = time.monotonic()
        src = self.source
        state, message = self.state, self.message
        if src is not None and state in ("streaming", "waiting"):
            if isinstance(src, PhyphoxSource) and src.measuring is False:
                state, message = "paused", "phyphox is paused. Press play on the phone, or Start here."
            elif state == "streaming" and (self.wall_last_data is None or now - self.wall_last_data > 1.5):
                state, message = "waiting", "No new samples for a moment…"
        sensors = {k: (k in src.sensors) for k in ("acc", "gyr", "mag", "att")} if src is not None else {}
        warnings = []
        if src is not None:
            if not sensors.get("gyr"):
                warnings.append("This experiment has no gyroscope, so the model can only follow the "
                                "accelerometer slowly. Add the Gyroscope to the experiment.")
            if self.mode == "9axis":
                if not sensors.get("mag"):
                    warnings.append("9-axis needs the magnetometer, which this experiment doesn't stream. "
                                    "Switch to 6-axis or add the Magnetometer to the experiment.")
                elif not self.calib.mag_ok:
                    warnings.append("The magnetometer isn't calibrated yet, so the 9-axis heading will be off. "
                                    "Turn the phone through many directions or run Auto-calibrate.")
        if self.notice and now > self._notice_until:
            self.notice = None
        return {"source": src.kind if src is not None else None, "state": state, "message": message,
                "address": src.describe() if src is not None else self.address,
                "title": getattr(src, "title", "") if src is not None else "",
                "rates": {k: round(m.rate(), 1) for k, m in self.rates.items()},
                "rtt": _r(src.rtt_ms, 1) if src is not None and src.rtt_ms else None,
                "sensors": sensors, "warnings": warnings, "notice": self.notice,
                "mode": self.mode, "filter": self.filter_key}

    def _publish_status(self, force=False):
        now = time.monotonic()
        if not force and now - self._last_status < 0.5:
            return
        self._last_status = now
        with self.lock:
            st = self._status_msg()
        self.bus.publish("status", json.dumps(st))

    def _publish_calib(self, force=False):
        now = time.monotonic()
        if not force and now - self._last_calib_pub < 0.1:
            return
        self._last_calib_pub = now
        with self.lock:
            st = self.wizard.status()
        self.bus.publish("calib", json.dumps(st))

    def config_snapshot(self):
        with self.lock:
            return {"version": VERSION, "filter": self.filter_key, "mode": self.mode,
                    "filters": FILTER_INFO, "schema": PARAM_SCHEMA, "params": self.params.values,
                    "calibration": self.calib.summary(), "address": self.address,
                    "source": self.source.kind if self.source is not None else None}

    def _publish_config(self):
        self.bus.publish("config", json.dumps(self.config_snapshot()))

    # --- worker thread -------------------------------------------------------------
    def _run(self):
        while self.running:
            t0 = time.monotonic()
            src = self.source
            if src is not None:
                try:
                    batch = src.poll()
                    if batch:
                        self.process(batch, src)
                    elif self.state == "error" and src is self.source and getattr(src, "fail_count", 0) == 0:
                        with self.lock:
                            self.state, self.message = "waiting", "Connected again. Waiting for data…"
                except SourceReset:
                    self._rediscover(src)
                except SourceError as e:
                    with self.lock:
                        if src is self.source:
                            self.state, self.message = "error", str(e)
                except Exception as e:      # keep the loop alive no matter what
                    traceback.print_exc()
                    with self.lock:
                        if src is self.source:
                            self.state, self.message = "error", f"Internal error: {e}"
                    time.sleep(0.5)
            self._publish_status()
            if self.wall_last_data is None or time.monotonic() - self.wall_last_data > 0.25:
                if time.monotonic() - self._last_pub > 0.2:
                    self._publish_state(force=True)
            if self._save_due is not None and time.monotonic() > self._save_due:
                self.save_settings()
            if src is None:
                period = 0.1
            elif isinstance(src, DemoSource):
                period = 0.02
            else:
                period = self.poll_period
            spent = time.monotonic() - t0
            if spent < period:
                time.sleep(period - spent)

    def _rediscover(self, src):
        try:
            src.connect()
        except SourceError as e:
            with self.lock:
                if src is self.source:
                    self.state, self.message = "error", str(e)
            return
        with self.lock:
            if src is not self.source:
                return
            self._reset_stream()
            self.bus.publish("reset", "{}")
            self.state, self.message = "waiting", "phyphox switched experiments; reconnected."
        self._publish_config()


# =============================================================================
# Web server
# =============================================================================

class Handler(BaseHTTPRequestHandler):
    server_version = "phyphox-imu-viz/" + VERSION
    engine = None

    def log_message(self, fmt, *args):
        pass

    def _host_ok(self):
        host = (self.headers.get("Host") or "").strip().lower()
        if host.startswith("["):
            host = host[1:].split("]")[0]
        else:
            host = host.split(":")[0]
        return host in ("", "localhost", "127.0.0.1", "::1") or host in getattr(self.server, "extra_hosts", ())

    def _send(self, code, ctype, body, headers=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD" and body:
            self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, "application/json; charset=utf-8", json.dumps(obj).encode("utf-8"))

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, "text/plain; charset=utf-8", b"Forbidden host")
        path = urllib.parse.urlsplit(self.path).path
        if path in ("/", "/index.html"):
            return self._send(200, "text/html; charset=utf-8", HTML_PAGE.encode("utf-8"))
        if path == "/events":
            return self._events()
        if path == "/api/state":
            return self._json(self.engine.config_snapshot())
        if path == "/phyphox-imu-stream.phyphox":
            return self._send(200, "application/octet-stream", PHYPHOX_EXPERIMENT.encode("utf-8"),
                              {"Content-Disposition": 'attachment; filename="IMU stream.phyphox"'})
        if path == "/favicon.ico":
            return self._send(204, "image/x-icon", b"")
        self._send(404, "text/plain; charset=utf-8", b"Not found")

    def do_POST(self):
        if not self._host_ok():
            return self._json({"ok": False, "error": "Forbidden host"}, 403)
        if "application/json" not in (self.headers.get("Content-Type") or ""):
            return self._json({"ok": False, "error": "Send JSON"}, 415)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n).decode("utf-8") or "{}") if n > 0 else {}
            if not isinstance(body, dict):
                raise ValueError
        except (ValueError, UnicodeDecodeError):
            return self._json({"ok": False, "error": "Bad JSON"}, 400)
        path = urllib.parse.urlsplit(self.path).path
        try:
            res = self.engine.api(path, body)
        except ApiError as e:
            return self._json({"ok": False, "error": str(e)}, e.code)
        except Exception as e:
            traceback.print_exc()
            return self._json({"ok": False, "error": f"Internal error: {e}"}, 500)
        self._json(res)

    def _sse(self, event, data):
        self.wfile.write(f"event: {event}\ndata: {data}\n\n".encode("utf-8"))
        self.wfile.flush()

    def _events(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        eng = self.engine
        q = eng.bus.subscribe()
        try:
            with eng.lock:
                cfg = json.dumps(eng.config_snapshot())
                st = json.dumps(eng._status_msg())
                cal = json.dumps(eng.wizard.status())
            self._sse("config", cfg)
            self._sse("status", st)
            self._sse("calib", cal)
            while True:
                try:
                    ev, data = q.get(timeout=15.0)
                except queue.Empty:
                    self.wfile.write(b": keep-alive\n\n")
                    self.wfile.flush()
                    continue
                self._sse(ev, data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            eng.bus.unsubscribe(q)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    extra_hosts = ()


# =============================================================================
# The web page (HTML, CSS and JavaScript in one string)
# =============================================================================

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Phone pose from phyphox</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=B612:wght@400;700&family=B612+Mono:wght@400;700&display=swap">
<style>
:root{
  color-scheme:dark;
  --enamel-0:#10252c; --enamel-1:#17303a; --enamel-2:#1e3d49; --enamel-3:#27505e;
  --hair:#2b5361; --grid:#23434f; --axis:#3a6676;
  --ivory:#ece6d6; --ink-2:#a3b8bb; --ink-3:#86a0a4;
  --brass:#d0a650; --brass-hi:#e2bb68; --brass-ink:#1b1508; --brass-dim:rgba(208,166,80,.16);
  --x:#e76624; --y:#00a888; --z:#338ced;
  --good:#0aac23; --warn:#fbb315; --bad:#dc3c3d;
  --font:"B612",system-ui,-apple-system,"Segoe UI",sans-serif;
  --mono:"B612 Mono",ui-monospace,"SF Mono",Menlo,monospace;
}
*{box-sizing:border-box}
html,body{margin:0;height:100%}
body{background:var(--enamel-0);color:var(--ivory);font:400 13px/1.5 var(--font);-webkit-font-smoothing:antialiased}
button,input,select{font:inherit;color:inherit}
a{color:var(--brass)}
:focus-visible{outline:2px solid var(--brass);outline-offset:2px}
[hidden]{display:none!important}
.visually-hidden{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}

.app{display:grid;grid-template-columns:minmax(0,1fr) 352px;grid-template-rows:auto minmax(0,1fr);height:100vh}
.topbar{grid-column:1/-1;display:flex;align-items:center;gap:12px 16px;padding:10px 16px;background:var(--enamel-1);border-bottom:1px solid var(--hair);flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:9px}
.brand-name{font-weight:700;font-size:15px}
.connect{display:flex;gap:6px;align-items:center;flex:1 1 440px;max-width:660px}
.connect input{flex:1;min-width:150px;background:var(--enamel-0);border:1px solid var(--hair);border-radius:4px;padding:6px 10px;font:13px var(--mono)}
.connect input::placeholder{color:var(--ink-3);font-family:var(--font)}
.status{display:flex;align-items:center;gap:7px;font-size:12.5px;color:var(--ink-2);white-space:nowrap}
.status-icon{width:14px;text-align:center}
.status[data-tone=good] .status-icon{color:var(--good)}
.status[data-tone=warn] .status-icon{color:var(--warn)}
.status[data-tone=bad] .status-icon{color:var(--bad)}
.status b{color:var(--ivory);font-weight:400}
.top-right{margin-left:auto;display:flex;gap:6px;align-items:center}
.btn{background:var(--enamel-2);border:1px solid var(--hair);border-radius:4px;padding:6px 12px;cursor:pointer;line-height:1.3;white-space:nowrap}
.btn:hover{background:var(--enamel-3)}
.btn[aria-pressed=true]{background:var(--enamel-3);box-shadow:inset 0 -2px 0 var(--brass)}
.btn.primary{background:var(--brass);border-color:var(--brass);color:var(--brass-ink);font-weight:700}
.btn.primary:hover{background:var(--brass-hi)}
.btn:disabled{opacity:.5;cursor:default}
.btn.small{padding:4px 9px;font-size:12px}
.btn.quiet{background:transparent;border-color:transparent;color:var(--ink-2)}
.btn.quiet:hover{color:var(--ivory);background:var(--enamel-2)}
.btn-row{display:flex;gap:6px;flex-wrap:wrap;margin-top:12px}

.stage{grid-column:1;grid-row:2;display:grid;grid-template-rows:minmax(0,1fr) auto;min-height:0}
.viewport{position:relative;min-height:0;overflow:hidden;background:radial-gradient(120% 95% at 50% 30%,#23495a 0%,#183440 46%,#10252c 100%)}
#scene{position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;cursor:grab}
#scene:active{cursor:grabbing}
.scene-fallback{position:absolute;inset:0;display:grid;place-items:center;padding:24px;text-align:center;color:var(--ink-2)}
.scene-fallback p{max-width:420px}
.hud{position:absolute;left:16px;top:14px;display:grid;gap:9px;pointer-events:none}
.readouts{display:flex;gap:20px}
.read{display:grid;gap:2px;min-width:74px}
.read-label{font-size:11.5px;color:var(--ink-2);display:flex;align-items:center;gap:6px}
.read-label i{display:inline-block;width:10px;height:3px;border-radius:2px;background:var(--c)}
.read-val{font:400 21px/1.1 var(--mono);font-variant-numeric:tabular-nums}
.readouts.pos .read{min-width:64px}
.readouts.pos .read-val{font-size:14px}
.chips{display:flex;gap:6px;flex-wrap:wrap;max-width:440px}
.chip{font-size:11.5px;padding:2px 9px;border-radius:999px;border:1px solid var(--hair);background:rgba(16,37,44,.75);color:var(--ink-2)}
.chip[data-on=true]{color:var(--ivory);border-color:var(--brass)}
.view-actions{position:absolute;right:14px;top:14px;display:flex;gap:6px}
.view-actions .btn{background:rgba(30,61,73,.85)}
.notices{position:absolute;left:16px;right:16px;bottom:14px;display:grid;gap:6px;justify-items:start;pointer-events:none}
.notice{pointer-events:auto;max-width:660px;display:flex;gap:9px;align-items:flex-start;padding:8px 12px;border-radius:6px;background:rgba(16,37,44,.92);border:1px solid var(--hair);font-size:12.5px}
.notice .ic{flex:none;width:14px;text-align:center}
.notice[data-tone=warn] .ic{color:var(--warn)}
.notice[data-tone=bad] .ic{color:var(--bad)}
.notice[data-tone=good] .ic{color:var(--good)}
.empty{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:min(430px,88%);padding:20px 22px;background:rgba(23,48,58,.94);border:1px solid var(--hair);border-radius:10px}
.empty h2{margin:0 0 6px;font-size:18px}
.empty p{margin:0;color:var(--ink-2)}
.popover{position:absolute;top:14px;left:50%;transform:translateX(-50%);width:min(460px,90%);background:var(--enamel-1);border:1px solid var(--hair);border-radius:8px;padding:14px 16px;box-shadow:0 14px 36px rgba(0,0,0,.35);z-index:5}
.popover h3{margin:0 0 6px;font-size:14px}
.popover p{margin:0 0 8px;color:var(--ink-2)}
.popover ul{list-style:none;margin:0 0 8px;padding:0;display:grid;gap:6px}
.popover li .btn{width:100%;text-align:left;display:flex;justify-content:space-between;gap:12px}
.popover li .btn span{color:var(--ink-2)}

.plots{border-top:1px solid var(--hair);background:var(--enamel-1);padding:10px 16px 12px}
.plots-bar{display:flex;align-items:center;gap:10px 18px;flex-wrap:wrap;margin-bottom:8px}
.plots-bar h2{font-size:14px;margin:0}
.plots-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px 20px}
.chart{margin:0;min-width:0}
.chart-head{display:flex;gap:8px;align-items:baseline}
.chart-title{font-weight:700;font-size:12.5px}
.chart-unit{color:var(--ink-2);font-size:11.5px}
.legend{display:flex;gap:12px;list-style:none;padding:0;margin:3px 0 4px;font-size:11.5px;color:var(--ink-2);flex-wrap:wrap}
.key{display:inline-block;width:14px;height:2px;border-radius:1px;background:var(--c);vertical-align:middle;margin-right:5px}
.lg-val{font-family:var(--mono);color:var(--ivory);margin-left:5px;font-variant-numeric:tabular-nums}
.chart-canvas{position:relative;height:150px}
.chart-canvas canvas{width:100%;height:100%;display:block}
.tip{position:absolute;top:4px;pointer-events:none;background:var(--enamel-0);border:1px solid var(--hair);border-radius:6px;padding:6px 9px;font-size:11.5px;min-width:118px;z-index:2}
.tip-time{color:var(--ink-2);margin-bottom:2px}
.tip-row{display:flex;align-items:center;gap:6px}
.tip-row b{font:700 12px var(--mono);font-variant-numeric:tabular-nums;min-width:58px;text-align:right}
.tip-row span:last-child{color:var(--ink-2)}

.rail{grid-column:2;grid-row:2;overflow-y:auto;background:var(--enamel-1);border-left:1px solid var(--hair)}
.panel{padding:14px 16px 16px;border-bottom:1px solid var(--hair)}
.panel h2{font-size:14px;margin:0;font-weight:700}
details.panel>summary{list-style:none;cursor:pointer;display:flex;align-items:baseline;gap:8px}
details.panel>summary::-webkit-details-marker{display:none}
details.panel>summary::after{content:"";margin-left:auto;width:7px;height:7px;border-right:1.5px solid var(--ink-2);border-bottom:1.5px solid var(--ink-2);transform:rotate(45deg);align-self:center}
details.panel[open]>summary::after{transform:rotate(-135deg)}
details.panel[open]>summary{margin-bottom:10px}
.summary-meta{color:var(--ink-2);font-size:12px}
fieldset.field{border:0;padding:0;margin:12px 0 0;min-width:0}
.field-label{font-size:12px;color:var(--ink-2);padding:0;margin:0 0 6px}
.seg{display:grid;grid-template-columns:1fr 1fr;border:1px solid var(--hair);border-radius:6px;overflow:hidden}
.seg label{position:relative;display:block;cursor:pointer}
.seg input{position:absolute;inset:0;opacity:0;margin:0;cursor:pointer;width:100%;height:100%}
.seg .opt{display:block;height:100%;padding:7px 10px;background:var(--enamel-1);border-left:1px solid var(--hair)}
.seg label:nth-child(odd) .opt{border-left:0}
.seg label:nth-child(n+3) .opt{border-top:1px solid var(--hair)}
.seg .opt b{display:block;font-size:12.5px}
.seg .opt small{display:block;color:var(--ink-2);font-size:11px}
.seg label:hover .opt{background:var(--enamel-2)}
.seg input:checked+.opt{background:var(--enamel-3);box-shadow:inset 0 -2px 0 var(--brass)}
.seg input:focus-visible+.opt{outline:2px solid var(--brass);outline-offset:-3px}
.filter-desc{margin:8px 0 0;color:var(--ink-2);font-size:12px}
.params{display:grid}
.param{padding:9px 0;border-top:1px solid var(--grid)}
.param:first-child{border-top:0;padding-top:2px}
.param-head{display:flex;align-items:center;gap:8px}
.param-head label{flex:1;font-size:12.5px}
.param .num{width:84px;background:var(--enamel-0);border:1px solid var(--hair);border-radius:4px;padding:3px 6px;font:12px var(--mono);text-align:right;font-variant-numeric:tabular-nums}
.param .unit{width:56px;color:var(--ink-2);font-size:11px}
.param input[type=range]{width:100%;margin:6px 0 1px;accent-color:var(--brass)}
.help{margin:2px 0 0;font-size:11.5px;color:var(--ink-3);line-height:1.4}
.switch{display:flex;align-items:center;gap:10px;cursor:pointer;font-size:12.5px;position:relative}
.switch input{position:absolute;opacity:0;width:1px;height:1px}
.switch-ui{flex:none;width:30px;height:17px;border-radius:999px;background:var(--enamel-0);border:1px solid var(--hair);position:relative;transition:background .15s}
.switch-ui::after{content:"";position:absolute;top:2px;left:2px;width:11px;height:11px;border-radius:50%;background:var(--ink-2);transition:transform .15s}
.switch input:checked+.switch-ui{background:var(--brass-dim);border-color:var(--brass)}
.switch input:checked+.switch-ui::after{transform:translateX(13px);background:var(--brass)}
.switch input:focus-visible+.switch-ui{outline:2px solid var(--brass);outline-offset:2px}
.view-opts{display:grid;gap:10px}
.calib-rows{display:grid;gap:10px;margin:0 0 4px}
.calib-row{display:grid;grid-template-columns:16px 1fr;gap:1px 8px}
.calib-row .ic{grid-row:span 2;text-align:center}
.calib-row[data-tone=good] .ic{color:var(--good)}
.calib-row[data-tone=warn] .ic{color:var(--warn)}
.calib-row[data-tone=idle] .ic{color:var(--ink-3)}
.calib-row b{font-weight:400}
.calib-row span{color:var(--ink-2);font-size:11.5px}
.sub-h{font-size:12px;color:var(--ink-2);margin:16px 0 4px}
.stats{display:grid;grid-template-columns:auto 1fr;gap:3px 12px;margin:0;font-size:12px}
.stats dt{color:var(--ink-2)}
.stats dd{margin:0;font-family:var(--mono);font-variant-numeric:tabular-nums}

dialog{background:var(--enamel-1);color:var(--ivory);border:1px solid var(--hair);border-radius:10px;padding:0;width:min(590px,94vw);max-height:90vh}
dialog::backdrop{background:rgba(6,16,20,.62)}
.dlg-head{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:16px 20px 4px}
.dlg-head h2{margin:0;font-size:17px}
.dlg-body{padding:6px 20px 6px;overflow:auto;max-height:calc(90vh - 130px)}
.dlg-body h3{font-size:14px;margin:16px 0 4px}
.dlg-body p,.dlg-body li{color:var(--ink-2)}
.dlg-body b{color:var(--ivory);font-weight:700}
.dlg-body ol,.dlg-body ul{padding-left:20px;margin:6px 0}
.dlg-body li{margin:4px 0}
.dlg-foot{display:flex;gap:8px;justify-content:flex-end;padding:12px 20px 18px}
.icon-btn{background:none;border:0;color:var(--ink-2);font-size:18px;line-height:1;cursor:pointer;padding:4px 6px;border-radius:4px}
.icon-btn:hover{color:var(--ivory);background:var(--enamel-2)}
.steps{list-style:none;margin:8px 0 0;padding:0!important;display:grid;gap:16px}
.step{display:grid;grid-template-columns:30px 1fr;gap:12px;opacity:.55}
.step[data-state=active],.step[data-state=done],.step[data-state=failed]{opacity:1}
.step-num{width:28px;height:28px;border-radius:50%;border:1.5px solid var(--hair);display:grid;place-items:center;font:700 13px var(--mono)}
.step[data-state=active] .step-num{border-color:var(--brass);color:var(--brass)}
.step[data-state=done] .step-num{background:var(--brass);border-color:var(--brass);color:var(--brass-ink)}
.step[data-state=failed] .step-num{border-color:var(--bad);color:var(--bad)}
.step h3{margin:3px 0 2px!important}
.step p{margin:0}
.meter{height:6px;border-radius:999px;background:var(--enamel-0);margin:10px 0 6px;overflow:hidden}
.meter-fill{height:100%;width:0;background:var(--brass);border-radius:999px;transition:width .15s linear}
.step-msg{min-height:1.5em;color:var(--ivory)!important}
.results{display:grid;grid-template-columns:auto 1fr;gap:3px 14px;margin:8px 0 0;font-size:12px}
.results dt{color:var(--ink-2)}
.results dd{margin:0;font-family:var(--mono);font-variant-numeric:tabular-nums}
.toasts{position:fixed;right:16px;bottom:16px;display:grid;gap:8px;z-index:50}
.toast{background:var(--enamel-2);border:1px solid var(--hair);border-left:3px solid var(--brass);padding:8px 12px;border-radius:6px;max-width:440px;font-size:12.5px}
.toast[data-tone=bad]{border-left-color:var(--bad)}

@media (max-width:980px){
  .app{grid-template-columns:1fr;grid-template-rows:auto auto auto;height:auto}
  .stage{grid-row:2}
  .viewport{height:62vh;min-height:380px}
  .rail{grid-column:1;grid-row:3;border-left:0;border-top:1px solid var(--hair);overflow:visible}
  .readouts{gap:12px}
  .read-val{font-size:17px}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
</style>
</head>
<body>
<div class="app">
  <header class="topbar">
    <div class="brand">
      <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="#d0a650" stroke-width="1.6">
        <circle cx="12" cy="12" r="10"/><ellipse cx="12" cy="12" rx="10" ry="4.2"/><ellipse cx="12" cy="12" rx="4.2" ry="10"/>
        <rect x="9.6" y="7.2" width="4.8" height="9.6" rx="1.2" fill="#ece6d6" stroke="none"/>
      </svg>
      <span class="brand-name">Phone pose</span>
    </div>
    <form class="connect" id="connect-form" autocomplete="off">
      <label class="visually-hidden" for="addr">Address phyphox shows for remote access</label>
      <input id="addr" name="addr" placeholder="Address phyphox shows, e.g. 192.168.1.23" spellcheck="false" autocapitalize="off">
      <button type="submit" class="btn primary" id="btn-connect">Connect</button>
      <button type="button" class="btn" id="btn-scan">Find phone</button>
      <button type="button" class="btn" id="btn-demo" aria-pressed="false">Demo</button>
    </form>
    <div class="status" id="status" role="status" aria-live="polite">
      <span class="status-icon" id="status-icon" aria-hidden="true">○</span>
      <span id="status-text">Starting…</span>
    </div>
    <div class="top-right">
      <span id="phyphox-ctl" hidden>
        <button type="button" class="btn small" id="btn-start">Start</button>
        <button type="button" class="btn small" id="btn-pause">Pause</button>
      </span>
      <button type="button" class="btn" id="btn-plots" aria-pressed="false" aria-controls="plots">Show plots</button>
      <button type="button" class="btn quiet" id="btn-help">Setup help</button>
    </div>
  </header>

  <main class="stage">
    <div class="viewport" id="viewport">
      <canvas id="scene" tabindex="0" aria-label="3D view of the phone. Drag to orbit, right-drag to pan, scroll to zoom, double-click to reset the view."></canvas>
      <div class="scene-fallback" id="scene-fallback" hidden>
        <p>The 3D view needs the three.js library from the internet, and it couldn't be loaded. Everything else on this page still works. Check the connection and reload.</p>
      </div>
      <div class="hud" aria-label="Current estimate">
        <div class="readouts">
          <div class="read"><span class="read-label"><i style="--c:var(--x)"></i>Pitch</span><span class="read-val" id="r-pitch">0.0°</span></div>
          <div class="read"><span class="read-label"><i style="--c:var(--y)"></i>Roll</span><span class="read-val" id="r-roll">0.0°</span></div>
          <div class="read"><span class="read-label"><i style="--c:var(--z)"></i>Yaw</span><span class="read-val" id="r-yaw">0.0°</span></div>
        </div>
        <div class="readouts pos">
          <div class="read"><span class="read-label">x, cm</span><span class="read-val" id="r-px">0.0</span></div>
          <div class="read"><span class="read-label">y, cm</span><span class="read-val" id="r-py">0.0</span></div>
          <div class="read"><span class="read-label">z, cm</span><span class="read-val" id="r-pz">0.0</span></div>
        </div>
        <div class="chips">
          <span class="chip" id="chip-motion">Moving</span>
          <span class="chip" id="chip-filter">EKF, 9-axis</span>
          <span class="chip" id="chip-heading" hidden></span>
          <span class="chip" id="chip-err" hidden></span>
        </div>
      </div>
      <div class="view-actions">
        <button type="button" class="btn small" id="btn-zero" title="Turn the view so the phone faces into the screen">Zero heading</button>
        <button type="button" class="btn small" id="btn-recentre">Re-centre</button>
        <button type="button" class="btn small" id="btn-view">Reset view</button>
      </div>
      <div class="empty" id="empty" hidden>
        <h2>Connect your phone</h2>
        <p>In phyphox, open an experiment with the accelerometer, gyroscope and magnetometer, choose <b>Allow remote access</b> from its menu, then type the address it shows at the top of this page.</p>
        <div class="btn-row">
          <button type="button" class="btn primary" id="empty-help">Setup help</button>
          <button type="button" class="btn" id="empty-demo">Try the demo</button>
        </div>
      </div>
      <div class="popover" id="scan-pop" hidden role="dialog" aria-labelledby="scan-title">
        <h3 id="scan-title">Phones running phyphox</h3>
        <p id="scan-note"></p>
        <ul id="scan-list"></ul>
        <button type="button" class="btn small" id="scan-close">Close</button>
      </div>
      <div class="notices" id="notices" aria-live="polite"></div>
    </div>

    <section class="plots" id="plots" hidden aria-label="Live sensor plots">
      <div class="plots-bar">
        <h2>Sensor streams</h2>
        <fieldset class="field" style="margin:0">
          <legend class="visually-hidden">Time window</legend>
          <div class="seg" id="seg-win" style="grid-template-columns:repeat(4,auto)"></div>
        </fieldset>
        <label class="switch"><input type="checkbox" id="opt-calibrated"><span class="switch-ui" aria-hidden="true"></span>Calibrated values</label>
        <label class="switch"><input type="checkbox" id="opt-deg"><span class="switch-ui" aria-hidden="true"></span>Gyro in °/s</label>
        <button type="button" class="btn small" id="btn-plot-pause" aria-pressed="false">Pause</button>
      </div>
      <div class="plots-grid" id="plots-grid"></div>
    </section>
  </main>

  <aside class="rail" aria-label="Settings">
    <section class="panel">
      <h2>Sensor fusion</h2>
      <fieldset class="field">
        <legend class="field-label">Sensors</legend>
        <div class="seg">
          <label><input type="radio" name="mode" value="6axis"><span class="opt"><b>6-axis</b><small>Accelerometer and gyro</small></span></label>
          <label><input type="radio" name="mode" value="9axis"><span class="opt"><b>9-axis</b><small>Adds the magnetometer</small></span></label>
        </div>
      </fieldset>
      <fieldset class="field">
        <legend class="field-label">Filter</legend>
        <div class="seg" id="seg-filter"></div>
      </fieldset>
      <p class="filter-desc" id="filter-desc"></p>
      <div class="btn-row"><button type="button" class="btn small" id="btn-restart" title="Re-initialise the orientation from the current accelerometer and magnetometer readings">Restart filter</button></div>
    </section>

    <details class="panel" id="panel-tuning" open>
      <summary><h2>Tuning</h2><span class="summary-meta" id="tuning-name"></span></summary>
      <div class="params" id="params-filter"></div>
      <div class="btn-row"><button type="button" class="btn small" id="btn-reset-filter">Reset to defaults</button></div>
    </details>

    <details class="panel" id="panel-calib" open>
      <summary><h2>Calibration</h2></summary>
      <div class="calib-rows" id="calib-rows"></div>
      <div class="btn-row">
        <button type="button" class="btn primary" id="btn-calibrate">Auto-calibrate</button>
        <button type="button" class="btn small" id="btn-calib-clear">Clear calibration</button>
      </div>
      <p class="sub-h">While you use it</p>
      <div class="params" id="params-calibration"></div>
    </details>

    <details class="panel" id="panel-position">
      <summary><h2>Position</h2></summary>
      <div class="params" id="params-position"></div>
      <div class="btn-row"><button type="button" class="btn small" id="btn-reset-position">Reset to defaults</button></div>
    </details>

    <details class="panel" id="panel-view">
      <summary><h2>View</h2></summary>
      <div class="view-opts">
        <label class="switch"><input type="checkbox" data-view="axes"><span class="switch-ui" aria-hidden="true"></span>Phone axes</label>
        <label class="switch"><input type="checkbox" data-view="trail"><span class="switch-ui" aria-hidden="true"></span>Motion trail</label>
        <label class="switch"><input type="checkbox" data-view="ghost"><span class="switch-ui" aria-hidden="true"></span>Reference phone (demo truth or iPhone attitude)</label>
        <label class="switch"><input type="checkbox" data-view="compass"><span class="switch-ui" aria-hidden="true"></span>Compass floor</label>
        <label class="switch"><input type="checkbox" data-view="follow"><span class="switch-ui" aria-hidden="true"></span>Camera follows the phone</label>
        <div class="param">
          <div class="param-head"><label for="opt-smooth">Display smoothing</label><input class="num" id="opt-smooth-num" type="number" min="0" max="300" step="5" aria-label="Display smoothing in milliseconds"><span class="unit">ms</span></div>
          <input type="range" id="opt-smooth" min="0" max="300" step="5">
          <p class="help">Eases the model between updates. 0 shows each estimate as it arrives.</p>
        </div>
      </div>
    </details>

    <section class="panel">
      <h2>Filter health</h2>
      <dl class="stats" style="margin-top:8px">
        <dt>Sample rates</dt><dd id="s-rates">—</dd>
        <dt>Poll round trip</dt><dd id="s-rtt">—</dd>
        <dt>Filter time</dt><dd id="s-us">—</dd>
        <dt>Gyro bias</dt><dd id="s-bias">—</dd>
      </dl>
    </section>
  </aside>
</div>

<dialog id="dlg-calib" aria-labelledby="calib-title">
  <div class="dlg-head"><h2 id="calib-title">Calibrate the sensors</h2><button type="button" class="icon-btn" id="calib-x" aria-label="Close">✕</button></div>
  <div class="dlg-body">
    <ol class="steps">
      <li class="step" id="step-imu" data-state="active">
        <div class="step-num" aria-hidden="true">1</div>
        <div>
          <h3>Keep it still</h3>
          <p>Lay the phone flat on a table and don't touch it for 3 seconds. This measures the gyro offset and the size of gravity.</p>
          <div class="meter" role="progressbar" aria-label="Still measurement" aria-valuemin="0" aria-valuemax="100" id="m-imu"><div class="meter-fill"></div></div>
          <p class="step-msg" id="msg-imu"></p>
          <dl class="results" id="res-imu"></dl>
        </div>
      </li>
      <li class="step" id="step-mag" data-state="idle">
        <div class="step-num" aria-hidden="true">2</div>
        <div>
          <h3>Turn it every way</h3>
          <p>Pick the phone up and slowly turn it through every orientation for about 15 seconds: flip it over, roll it, spin it. Stay away from laptops, magnets and metal. <span style="white-space:nowrap">9-axis</span> needs this.</p>
          <div class="meter" role="progressbar" aria-label="Magnetometer coverage" aria-valuemin="0" aria-valuemax="100" id="m-mag"><div class="meter-fill"></div></div>
          <p class="step-msg" id="msg-mag"></p>
          <dl class="results" id="res-mag"></dl>
        </div>
      </li>
    </ol>
  </div>
  <div class="dlg-foot">
    <button type="button" class="btn" id="calib-cancel">Cancel</button>
    <button type="button" class="btn" id="calib-skip">Magnetometer only</button>
    <button type="button" class="btn primary" id="calib-next">Start</button>
  </div>
</dialog>

<dialog id="dlg-help" aria-labelledby="help-title">
  <div class="dlg-head"><h2 id="help-title">Connect phyphox</h2><button type="button" class="icon-btn" id="help-x" aria-label="Close">✕</button></div>
  <div class="dlg-body">
    <ol>
      <li>Put the iPhone and this computer on the same Wi-Fi network.</li>
      <li>In phyphox, tap <b>+</b> and choose <b>New simple experiment</b>. Turn on <b>Accelerometer</b>, <b>Gyroscope</b> and <b>Magnetometer</b>, set the rate to 100 Hz and save it. Or <a href="/phyphox-imu-stream.phyphox" download>download a ready-made experiment</a> that also streams the iPhone's own attitude for comparison, AirDrop it to the phone and open it in phyphox.</li>
      <li>Open the experiment, tap the menu and choose <b>Allow remote access</b>. phyphox shows an address such as http://192.168.1.23 (iPhones use port 80, Android phones 8080).</li>
      <li>Type that address at the top of this page and choose <b>Connect</b>, or choose <b>Find phone</b> to search your network. Then press play in phyphox, or <b>Start</b> here.</li>
      <li>Run <b>Auto-calibrate</b> once: 3 seconds still on a table, then about 15 seconds of turning. <span style="white-space:nowrap">9-axis</span> needs the second part.</li>
    </ol>
    <h3>If it doesn't connect</h3>
    <ul>
      <li>Keep phyphox open with the screen on. iOS pauses it in the background.</li>
      <li>Guest and office Wi-Fi often block traffic between devices. A home network or the iPhone's Personal Hotspot usually works.</li>
      <li>On macOS, "No route to host" for a script started from VS Code, iTerm or another app (not Terminal) means that app needs Local Network access: System Settings &gt; Privacy &amp; Security &gt; Local Network.</li>
    </ul>
    <h3>About the position</h3>
    <p>An IMU has no absolute position reference: integrating acceleration twice turns tiny errors into drift within seconds. The model follows quick movements, then velocity damping and the return to centre pull it back. Tune both under Position.</p>
    <h3>Moving the view</h3>
    <p>Drag to orbit, right-drag or Shift-drag to pan, scroll to zoom, double-click to reset. Zero heading turns the scene so the phone faces into the screen.</p>
  </div>
  <div class="dlg-foot"><button type="button" class="btn primary" id="help-close">Close</button></div>
</dialog>

<div class="toasts" id="toasts" aria-live="polite"></div>

<script type="module">
// ---------------------------------------------------------------- utilities
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
function el(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  if (attrs) for (const [k, v] of Object.entries(attrs)) {
    if (v === false || v == null) continue;
    if (k === 'class') e.className = v;
    else if (k.startsWith('on') && typeof v === 'function') e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? '' : String(v));
  }
  for (const k of kids) if (k != null) e.append(k instanceof Node ? k : document.createTextNode(String(k)));
  return e;
}
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const cssVar = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const C = {x: cssVar('--x'), y: cssVar('--y'), z: cssVar('--z'), grid: cssVar('--grid'), axis: cssVar('--axis'),
           ink2: cssVar('--ink-2'), ink3: cssVar('--ink-3'), ivory: cssVar('--ivory'), surface: cssVar('--enamel-1'),
           brass: cssVar('--brass')};
const FONT = cssVar('--font'), MONO = cssVar('--mono');
const Z3 = [0, 0, 0], O3 = [1, 1, 1];
const RAD = 180 / Math.PI;
const minus = v => (v < 0 ? '−' : '');
function fmtNum(v, d) { if (v == null || !isFinite(v)) return '—'; const s = Math.abs(v).toFixed(d); return (v < 0 && Number(s) !== 0 ? '−' : '') + s; }
function fmtSigned(v, d) { if (v == null || !isFinite(v)) return '—'; const s = Math.abs(v).toFixed(d); return (Number(s) === 0 ? ' ' : v < 0 ? '−' : '+') + s; }
function decimalsOf(step) { let d = 0; while (d < 5 && Math.abs(Math.round(step * 10 ** d) - step * 10 ** d) > 1e-6) d++; return d; }
function niceStep(raw) {
  if (!(raw > 0)) return 1;
  const p = 10 ** Math.floor(Math.log10(raw)), m = raw / p;
  return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p;
}
function wrapPi(a) { return ((a + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI; }

function toast(text, tone = 'info') {
  const t = el('div', {class: 'toast', 'data-tone': tone}, text);
  $('#toasts').append(t);
  setTimeout(() => t.remove(), tone === 'bad' ? 7000 : 4000);
}
async function api(path, body) {
  try {
    const r = await fetch(path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body || {})});
    const j = await r.json().catch(() => ({ok: false, error: `The server answered with HTTP ${r.status}.`}));
    if (!j.ok) toast(j.error || 'That didn’t work.', 'bad');
    return j;
  } catch (e) {
    toast('The Python script isn’t answering. Is it still running?', 'bad');
    return {ok: false};
  }
}

// ---------------------------------------------------------------- view preferences
const VIEW_DEFAULTS = {axes: true, trail: true, ghost: true, compass: true, follow: false, smoothing: 35,
                       plots: false, win: 10, calibrated: false, gyroDeg: false};
const view = Object.assign({}, VIEW_DEFAULTS, (() => {
  try { return JSON.parse(localStorage.getItem('phyphox-imu-viz.view') || '{}'); } catch (e) { return {}; }
})());
function savePrefs() { try { localStorage.setItem('phyphox-imu-viz.view', JSON.stringify(view)); } catch (e) { /* storage unavailable */ } }

const app = {cfg: null, status: null, last: null, calib: null, linkUp: false};

// ---------------------------------------------------------------- parameter editors
function stepDecimals(p) { return decimalsOf(p.step); }
function fmtParam(v, p) {
  if (p.log) return String(Number(Number(v).toPrecision(3)));
  return Number(v).toFixed(stepDecimals(p));
}
function paramRow(group, p) {
  const id = `p-${group}-${p.name}`;
  if (p.kind === 'bool') {
    const input = el('input', {type: 'checkbox', id});
    const row = el('div', {class: 'param', 'data-name': p.name},
      el('label', {class: 'switch', for: id}, input, el('span', {class: 'switch-ui', 'aria-hidden': 'true'}), p.label),
      p.help ? el('p', {class: 'help'}, p.help) : null);
    input.addEventListener('change', () => api('/api/param', {group, name: p.name, value: input.checked}));
    row.setValue = v => { if (document.activeElement !== input) input.checked = !!v; };
    return row;
  }
  const logOk = p.log && p.min > 0;
  const toS = v => clamp(logOk ? 1000 * Math.log(v / p.min) / Math.log(p.max / p.min) : 1000 * (v - p.min) / (p.max - p.min), 0, 1000);
  const fromS = s => {
    const v = logOk ? p.min * Math.pow(p.max / p.min, s / 1000) : p.min + (p.max - p.min) * s / 1000;
    return logOk ? Number(v.toPrecision(3)) : Number((Math.round(v / p.step) * p.step).toFixed(stepDecimals(p)));
  };
  const num = el('input', {type: 'number', class: 'num', id, min: p.min, max: p.max, step: logOk ? 'any' : p.step, inputmode: 'decimal'});
  const range = el('input', {type: 'range', min: 0, max: 1000, step: 1, 'aria-label': `${p.label} slider`});
  const row = el('div', {class: 'param', 'data-name': p.name},
    el('div', {class: 'param-head'}, el('label', {for: id}, p.label), num, el('span', {class: 'unit'}, p.unit || '')),
    range, p.help ? el('p', {class: 'help'}, p.help) : null);
  let timer = null;
  const send = v => { clearTimeout(timer); timer = setTimeout(() => api('/api/param', {group, name: p.name, value: v}), 120); };
  range.addEventListener('input', () => { const v = fromS(+range.value); num.value = fmtParam(v, p); send(v); });
  num.addEventListener('change', () => {
    const v = parseFloat(num.value);
    if (!isFinite(v)) return;
    const c = clamp(v, p.min, p.max);
    num.value = fmtParam(c, p); range.value = toS(c); send(c);
  });
  row.setValue = v => {
    if (document.activeElement === num || document.activeElement === range) return;
    num.value = fmtParam(v, p); range.value = toS(v);
  };
  return row;
}
function renderParams(host, group, cfg) {
  const schema = cfg.schema[group] || [];
  if (host.dataset.group !== group) {
    host.replaceChildren(...schema.map(p => paramRow(group, p)));
    host.dataset.group = group;
  }
  const vals = cfg.params[group] || {};
  for (const row of host.children) if (row.setValue) row.setValue(vals[row.dataset.name]);
}

// ---------------------------------------------------------------- config / status / state handlers
function buildFilterRadios(filters) {
  const host = $('#seg-filter');
  host.replaceChildren(...filters.map(f => el('label', null,
    el('input', {type: 'radio', name: 'filter', value: f.key}),
    el('span', {class: 'opt'}, el('b', null, f.title), el('small', null, {
      complementary: 'Fixed time constants', madgwick: 'Gradient descent', ekf: 'Extended Kalman', ukf: 'Unscented Kalman'}[f.key] || '')))));
  for (const r of $$('input[name=filter]')) r.addEventListener('change', () => api('/api/settings', {filter: r.value}));
}
function onConfig(cfg) {
  const first = !app.cfg;
  app.cfg = cfg;
  if (first) buildFilterRadios(cfg.filters);
  for (const r of $$('input[name=mode]')) r.checked = r.value === cfg.mode;
  for (const r of $$('input[name=filter]')) r.checked = r.value === cfg.filter;
  const info = cfg.filters.find(f => f.key === cfg.filter);
  $('#filter-desc').textContent = info ? info.desc : '';
  $('#tuning-name').textContent = info ? info.title : '';
  renderParams($('#params-filter'), cfg.filter, cfg);
  renderParams($('#params-position'), 'position', cfg);
  renderParams($('#params-calibration'), 'calibration', cfg);
  renderCalibSummary(cfg.calibration);
  const addr = $('#addr');
  if (cfg.address && !addr.value && document.activeElement !== addr) addr.value = cfg.address;
  $('#chip-filter').textContent = `${info ? info.title : ''}, ${cfg.mode === '9axis' ? '9-axis' : '6-axis'}`;
  if (scene) scene.setMode(cfg.mode);
}

function renderCalibSummary(c) {
  const rows = [];
  const deg = v => fmtNum(v * RAD, 2);
  if (c.imu_done) rows.push(['good', '✓', 'Gyro and gravity measured', `Offset ${c.gyro_bias.map(deg).join(', ')} °/s, g ${c.g.toFixed(3)} m/s²`]);
  else rows.push(['idle', '○', 'Gyro and gravity not measured', `Using g ${c.g.toFixed(3)} m/s²; the filters learn the gyro offset as they go`]);
  if (c.mag_source) {
    const how = c.mag_source === 'manual' ? 'Magnetometer calibrated' : 'Magnetometer calibrated automatically';
    rows.push(['good', '✓', how, `Field ${c.mag_field.toFixed(1)} µT${c.mag_residual != null ? `, fit scatter ${c.mag_residual.toFixed(1)}%` : ''}${c.mag_dip != null ? `, dip ${c.mag_dip.toFixed(0)}°` : ''}`]);
  } else rows.push(['warn', '▲', 'Magnetometer not calibrated', '9-axis heading will be off until it is']);
  $('#calib-rows').replaceChildren(...rows.map(([tone, ic, title, sub]) =>
    el('div', {class: 'calib-row', 'data-tone': tone}, el('span', {class: 'ic', 'aria-hidden': 'true'}, ic), el('b', null, title), el('span', null, sub))));
}

const STATUS_LOOK = {
  streaming: ['good', '●', 'Streaming'], waiting: ['warn', '▲', 'Waiting for data'],
  paused: ['warn', '▲', 'phyphox paused'], connecting: ['warn', '…', 'Connecting'],
  error: ['bad', '✕', 'Not receiving'], idle: ['idle', '○', 'Not connected'],
};
function onStatus(st) {
  app.status = st;
  const [tone, icon, label] = STATUS_LOOK[st.state] || STATUS_LOOK.idle;
  const s = $('#status');
  s.dataset.tone = app.linkUp ? tone : 'bad';
  $('#status-icon').textContent = app.linkUp ? icon : '✕';
  const rate = Math.round(Math.max(st.rates.gyr || 0, st.rates.acc || 0));
  const where = st.source === 'demo' ? 'demo' : (st.title || '');
  $('#status-text').replaceChildren(el('b', null, app.linkUp ? label : 'Script not running'),
    app.linkUp && st.state === 'streaming' && rate ? ` at ${rate} Hz` : '', app.linkUp && where ? `, ${where}` : '');
  const phy = st.source === 'phyphox';
  $('#phyphox-ctl').hidden = !phy;
  const busy = phy || (st.state === 'connecting' && st.source == null);
  const b = $('#btn-connect');
  b.textContent = busy ? (st.state === 'connecting' ? 'Cancel' : 'Disconnect') : 'Connect';
  b.dataset.mode = busy ? 'disconnect' : 'connect';
  $('#btn-demo').setAttribute('aria-pressed', String(st.source === 'demo'));
  $('#empty').hidden = !(st.source == null && st.state !== 'connecting');
  const r = st.rates;
  $('#s-rates').textContent = st.source ? `acc ${Math.round(r.acc)}, gyro ${Math.round(r.gyr)}, mag ${Math.round(r.mag)} Hz` : '—';
  $('#s-rtt').textContent = st.rtt != null ? `${st.rtt.toFixed(0)} ms` : '—';
  renderNotices(st);
}
function renderNotices(st) {
  const host = $('#notices');
  const items = [];
  const add = (tone, icon, text) => items.push(el('div', {class: 'notice', 'data-tone': tone},
    el('span', {class: 'ic', 'aria-hidden': 'true'}, icon), el('span', null, text)));
  if (!app.linkUp) add('bad', '✕', 'Lost contact with the Python script. Start it again and this page reconnects by itself.');
  else if (st) {
    if (st.state === 'error' && st.message) add('bad', '✕', st.message);
    else if (['connecting', 'waiting', 'paused'].includes(st.state) && st.message) add('warn', '▲', st.message);
    for (const w of st.warnings || []) add('warn', '▲', w);
    if (st.notice) add('good', '✓', st.notice);
  }
  host.replaceChildren(...items);
}

let hudT = 0;
function onState(msg) {
  app.last = msg;
  if (scene) scene.setTarget(msg);
  plots.ingest(msg);
  const now = performance.now();
  if (now - hudT < 70) return;
  hudT = now;
  const ang = i => msg.ok ? `${fmtSigned(msg.e[i], 1)}°` : '—';
  const cm = i => msg.ok ? fmtSigned(msg.p[i] * 100, 1) : '—';
  $('#r-pitch').textContent = ang(0); $('#r-roll').textContent = ang(1); $('#r-yaw').textContent = ang(2);
  $('#r-px').textContent = cm(0); $('#r-py').textContent = cm(1); $('#r-pz').textContent = cm(2);
  const m = $('#chip-motion');
  m.textContent = !msg.ok ? 'Waiting' : msg.rest ? 'Resting' : msg.still ? 'Still' : 'Moving';
  m.dataset.on = String(!!msg.still);
  const hd = $('#chip-heading');
  hd.hidden = msg.hd == null;
  if (msg.hd != null) hd.textContent = `Heading ${msg.hd.toFixed(0)}°`;
  const er = $('#chip-err');
  er.hidden = msg.err == null;
  if (msg.err != null) er.textContent = `${msg.err.toFixed(1)}° from ${msg.gk === 'truth' ? 'truth' : 'iPhone attitude'}`;
  $('#s-us').textContent = msg.us ? `${msg.us} µs per sample` : '—';
  $('#s-bias').textContent = msg.fb ? `${msg.fb.map(v => fmtNum(v * RAD, 2)).join(', ')} °/s` : '—';
}
function onReset() { plots.clear(); if (scene) scene.reset(); }

// ---------------------------------------------------------------- live plots
class StripChart {
  constructor(host, o) {
    this.o = o;
    this.cap = 8192;
    this.t = new Float64Array(this.cap);
    this.v = [0, 1, 2].map(() => new Float32Array(this.cap));
    this.n = 0; this.head = 0; this.range = null; this.hover = null; this.focus = false;
    this.unitEl = el('span', {class: 'chart-unit'}, o.unit);
    this.legend = el('ul', {class: 'legend'});
    this.vals = o.names.map((nm, i) => {
      const val = el('span', {class: 'lg-val'}, '—');
      this.legend.append(el('li', null, el('span', {class: 'key', style: `--c:${o.colors[i]}`}), nm, val));
      return val;
    });
    this.box = el('div', {class: 'chart-canvas'});
    this.canvas = el('canvas', {tabindex: '0', role: 'img', 'aria-label': `${o.title} plot. Current values are listed above it.`});
    this.tip = el('div', {class: 'tip', hidden: true});
    this.box.append(this.canvas, this.tip);
    this.root = el('figure', {class: 'chart'},
      el('figcaption', {class: 'chart-head'}, el('span', {class: 'chart-title'}, o.title), this.unitEl), this.legend, this.box);
    host.append(this.root);
    this.ctx = this.canvas.getContext('2d');
    this.canvas.addEventListener('pointermove', e => { const r = this.canvas.getBoundingClientRect(); this.hover = {x: e.clientX - r.left, y: e.clientY - r.top}; });
    this.canvas.addEventListener('pointerleave', () => { this.hover = null; this.tip.hidden = true; });
    this.canvas.addEventListener('focus', () => { this.focus = true; });
    this.canvas.addEventListener('blur', () => { this.focus = false; this.tip.hidden = true; });
    new ResizeObserver(() => this.resize()).observe(this.box);
    this.resize();
  }
  setUnit(u) { this.unitEl.textContent = u; this.range = null; }
  resize() {
    const r = this.box.getBoundingClientRect();
    this.dpr = Math.min(2, window.devicePixelRatio || 1);
    this.w = r.width; this.h = r.height;
    this.canvas.width = Math.max(1, Math.round(r.width * this.dpr));
    this.canvas.height = Math.max(1, Math.round(r.height * this.dpr));
  }
  push(t, a, b, c) {
    const i = this.head;
    this.t[i] = t; this.v[0][i] = a; this.v[1][i] = b; this.v[2][i] = c;
    this.head = (i + 1) % this.cap;
    if (this.n < this.cap) this.n++;
  }
  clear() { this.n = 0; this.head = 0; this.range = null; this.setVals(null); }
  at(k) { return (this.head - this.n + k + 2 * this.cap) % this.cap; }
  latest() { return this.n ? this.t[this.at(this.n - 1)] : null; }
  search(t) {   // first logical index with time >= t
    let lo = 0, hi = this.n - 1, ans = this.n;
    while (lo <= hi) { const m = (lo + hi) >> 1; if (this.t[this.at(m)] >= t) { ans = m; hi = m - 1; } else lo = m + 1; }
    return ans;
  }
  setVals(vals) { for (let s = 0; s < 3; s++) this.vals[s].textContent = vals ? fmtNum(vals[s], this.o.dec) : '—'; }
  draw(win, tEnd, tf) {
    const ctx = this.ctx, W = this.w, H = this.h;
    if (!W || !H) return;
    ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const L = 48, R = 24, T = 6, B = 20, pw = W - L - R, ph = H - T - B;
    if (pw < 40 || ph < 30) return;
    const off = tf ? tf.off : Z3, sc = tf ? tf.sc : O3;
    const dec = tf && tf.dec != null ? tf.dec : this.o.dec;
    const t1 = tEnd != null ? tEnd : this.latest();
    if (t1 == null || this.n === 0) {
      ctx.fillStyle = C.ink3; ctx.font = `12px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText('Waiting for data', L + pw / 2, T + ph / 2);
      return;
    }
    const t0 = t1 - win;
    const k0 = Math.max(0, this.search(t0) - 1);
    const k1 = Math.min(this.n - 1, this.search(t1 + 1e-9) - 1);
    const val = (s, i) => (this.v[s][i] - off[s]) * sc[s];
    let lo, hi;
    if (this.o.fixed) [lo, hi] = this.o.fixed;
    else {
      lo = Infinity; hi = -Infinity;
      for (let k = k0; k <= k1; k++) { const i = this.at(k); for (let s = 0; s < 3; s++) { const y = val(s, i); if (y < lo) lo = y; if (y > hi) hi = y; } }
      if (!isFinite(lo)) { lo = -1; hi = 1; }
      const span = Math.max(hi - lo, this.o.minSpan * (tf && tf.unitScale || 1));
      const mid = (hi + lo) / 2;
      lo = mid - span * 0.56; hi = mid + span * 0.56;
      if (!this.range) this.range = [lo, hi];
      else {
        const r = this.range;
        r[0] = lo < r[0] ? lo : r[0] + (lo - r[0]) * 0.05;
        r[1] = hi > r[1] ? hi : r[1] + (hi - r[1]) * 0.05;
      }
      [lo, hi] = this.range;
    }
    const X = t => L + (t - t0) / win * pw;
    const Y = v => T + (hi - v) / (hi - lo) * ph;
    ctx.lineWidth = 1;
    ctx.font = `10.5px ${MONO}`; ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; ctx.fillStyle = C.ink2;
    const step = this.o.fixedStep || niceStep((hi - lo) / 4);
    const td = decimalsOf(step);
    for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-6; v += step) {
      const y = Math.round(Y(v)) + 0.5;
      ctx.strokeStyle = Math.abs(v) < step * 1e-6 ? C.axis : C.grid;
      ctx.beginPath(); ctx.moveTo(L, y); ctx.lineTo(L + pw, y); ctx.stroke();
      ctx.fillText(fmtNum(v, td), L - 6, y);
    }
    const xs = win <= 6 ? 1 : win <= 12 ? 2 : 5;
    ctx.textAlign = 'center'; ctx.textBaseline = 'top'; ctx.font = `10.5px ${FONT}`;
    for (let s = 0; s <= win + 1e-9; s += xs) {
      const x = Math.round(X(t1 - s)) + 0.5;
      ctx.strokeStyle = C.grid; ctx.beginPath(); ctx.moveTo(x, T); ctx.lineTo(x, T + ph); ctx.stroke();
      ctx.fillText(s === 0 ? 'now' : `−${s} s`, x, T + ph + 5);
    }
    ctx.save();
    ctx.beginPath(); ctx.rect(L, T - 3, pw, ph + 6); ctx.clip();
    ctx.lineWidth = 2; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    const dense = (k1 - k0) > pw * 2.5;
    for (let s = 0; s < 3 && k1 >= k0; s++) {
      ctx.strokeStyle = this.o.colors[s];
      ctx.beginPath();
      let started = false, prev = null, colX = null, fV = 0, mn = 0, mx = 0, lV = 0;
      const flush = () => {
        if (colX == null) return;
        if (!started) { ctx.moveTo(colX, Y(fV)); started = true; } else ctx.lineTo(colX, Y(fV));
        ctx.lineTo(colX, Y(mn)); ctx.lineTo(colX, Y(mx)); ctx.lineTo(colX, Y(lV));
        colX = null;
      };
      for (let k = k0; k <= k1; k++) {
        const i = this.at(k), v = val(s, i);
        if (this.o.wrap && prev != null && Math.abs(v - prev) > 180) { flush(); ctx.stroke(); ctx.beginPath(); started = false; }
        prev = v;
        const x = X(this.t[i]);
        if (!dense) { if (!started) { ctx.moveTo(x, Y(v)); started = true; } else ctx.lineTo(x, Y(v)); continue; }
        const px = Math.round(x);
        if (px !== colX) { flush(); colX = px; fV = mn = mx = lV = v; }
        else { if (v < mn) mn = v; if (v > mx) mx = v; lV = v; }
      }
      flush();
      ctx.stroke();
    }
    ctx.restore();
    const dot = (x, y, color) => {
      ctx.beginPath(); ctx.arc(x, y, 4, 0, 2 * Math.PI); ctx.fillStyle = color; ctx.fill();
      ctx.lineWidth = 2; ctx.strokeStyle = C.surface; ctx.stroke();
    };
    const last = this.at(Math.max(k0, k1));
    const ends = [0, 1, 2].map(s => ({s, x: X(this.t[last]), y: Y(val(s, last))})).filter(e => e.y >= T - 1 && e.y <= T + ph + 1);
    for (const e of ends) dot(e.x, e.y, this.o.colors[e.s]);
    ends.sort((a, b) => a.y - b.y);
    ctx.font = `11px ${FONT}`; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.fillStyle = C.ink2;
    ends.forEach((e, j) => {
      const crowded = (j > 0 && e.y - ends[j - 1].y < 11) || (j < ends.length - 1 && ends[j + 1].y - e.y < 11);
      if (!crowded) ctx.fillText(this.o.short[e.s], e.x + 8, e.y);
    });
    let hk = null;
    if (this.hover && this.hover.x >= L && this.hover.x <= L + pw && k1 >= k0) {
      const th = t0 + (this.hover.x - L) / pw * win;
      let k = clamp(this.search(th), k0, k1);
      if (k > k0 && Math.abs(this.t[this.at(k - 1)] - th) < Math.abs(this.t[this.at(k)] - th)) k--;
      hk = k;
    } else if (this.focus && k1 >= k0) hk = k1;
    if (hk != null) {
      const i = this.at(hk), x = Math.round(X(this.t[i])) + 0.5;
      ctx.strokeStyle = C.ink3; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x, T); ctx.lineTo(x, T + ph); ctx.stroke();
      const vals = [0, 1, 2].map(s => val(s, i));
      vals.forEach((v, s) => dot(x, Y(v), this.o.colors[s]));
      this.showTip(x, vals, t1 - this.t[i], dec);
      this.setValsDec(vals, dec);
    } else {
      this.tip.hidden = true;
      this.setValsDec([0, 1, 2].map(s => val(s, last)), dec);
    }
  }
  setValsDec(vals, dec) { for (let s = 0; s < 3; s++) this.vals[s].textContent = fmtNum(vals[s], dec); }
  showTip(x, vals, ago, dec) {
    if (!this.tipRows) {
      this.tipTime = el('div', {class: 'tip-time'});
      this.tip.append(this.tipTime);
      this.tipRows = this.o.names.map((nm, s) => {
        const b = el('b');
        this.tip.append(el('div', {class: 'tip-row'}, el('span', {class: 'key', style: `--c:${this.o.colors[s]}`}), b, el('span', null, nm)));
        return b;
      });
    }
    this.tipTime.textContent = ago < 0.005 ? 'Latest sample' : `${ago.toFixed(2)} s ago`;
    vals.forEach((v, s) => { this.tipRows[s].textContent = fmtNum(v, dec); });
    this.tip.hidden = false;
    const tw = this.tip.offsetWidth;
    let left = x + 12;
    if (left + tw > this.w) left = x - 12 - tw;
    this.tip.style.left = `${Math.max(0, left)}px`;
  }
}

const plots = {
  charts: null, paused: false, pauseT: null,
  init() {
    const host = $('#plots-grid'), xyz = [C.x, C.y, C.z];
    this.charts = {
      acc: new StripChart(host, {title: 'Accelerometer', unit: 'm/s²', names: ['x', 'y', 'z'], short: ['x', 'y', 'z'], colors: xyz, dec: 2, minSpan: 0.5}),
      gyr: new StripChart(host, {title: 'Gyroscope', unit: 'rad/s', names: ['x', 'y', 'z'], short: ['x', 'y', 'z'], colors: xyz, dec: 3, minSpan: 0.06}),
      mag: new StripChart(host, {title: 'Magnetometer', unit: 'µT', names: ['x', 'y', 'z'], short: ['x', 'y', 'z'], colors: xyz, dec: 1, minSpan: 6}),
      att: new StripChart(host, {title: 'Estimated attitude', unit: 'degrees', names: ['Pitch', 'Roll', 'Yaw'], short: ['P', 'R', 'Y'], colors: xyz, dec: 1, fixed: [-180, 180], fixedStep: 90, wrap: true}),
    };
    this.units();
  },
  units() { if (this.charts) this.charts.gyr.setUnit(view.gyroDeg ? '°/s' : 'rad/s'); },
  ingest(msg) {
    if (!this.charts) return;
    for (const k of ['acc', 'gyr', 'mag']) {
      const rows = msg[k];
      if (rows) for (const r of rows) this.charts[k].push(r[0], r[1], r[2], r[3]);
    }
    if (msg.ok && msg.t != null) this.charts.att.push(msg.t, msg.e[0], msg.e[1], msg.e[2]);
  },
  clear() { if (this.charts) for (const c of Object.values(this.charts)) c.clear(); },
  tf(key) {
    const cal = view.calibrated && app.cfg ? app.cfg.calibration : null;
    if (key === 'gyr') {
      const d = view.gyroDeg ? RAD : 1;
      return {off: cal ? cal.gyro_bias : Z3, sc: [d, d, d], unitScale: d, dec: view.gyroDeg ? 1 : 3};
    }
    if (key === 'acc') { const s = cal ? cal.acc_scale : 1; return {off: Z3, sc: [s, s, s]}; }
    if (key === 'mag' && cal && cal.mag_source) return {off: cal.mag_offset, sc: cal.mag_scale};
    return null;
  },
  togglePause() {
    this.paused = !this.paused;
    this.pauseT = this.paused ? Object.fromEntries(Object.entries(this.charts).map(([k, c]) => [k, c.latest()])) : null;
    const b = $('#btn-plot-pause');
    b.setAttribute('aria-pressed', String(this.paused));
    b.textContent = this.paused ? 'Resume' : 'Pause';
  },
  draw() {
    if (!view.plots || !this.charts) return;
    for (const [k, c] of Object.entries(this.charts)) c.draw(view.win, this.paused ? this.pauseT[k] : null, this.tf(k));
  },
};

// ---------------------------------------------------------------- 3D scene
const THREE_URLS = ['https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js',
                    'https://unpkg.com/three@0.160.0/build/three.module.js'];
async function loadThree() {
  let err;
  for (const u of THREE_URLS) {
    try { return await import(u); } catch (e) { err = e; console.warn('three.js did not load from', u, e); }
  }
  throw err;
}
const PH = {W: 0.0715, H: 0.1467, D: 0.0078, R: 0.0105};
const FLOOR_Z = -0.22;

function roundedRect(THREE, w, h, r) {
  const s = new THREE.Shape(), x = w / 2, y = h / 2;
  s.moveTo(-x + r, -y);
  s.lineTo(x - r, -y); s.absarc(x - r, -y + r, r, -Math.PI / 2, 0, false);
  s.lineTo(x, y - r); s.absarc(x - r, y - r, r, 0, Math.PI / 2, false);
  s.lineTo(-x + r, y); s.absarc(-x + r, y - r, r, Math.PI / 2, Math.PI, false);
  s.lineTo(-x, -y + r); s.absarc(-x + r, -y + r, r, Math.PI, Math.PI * 1.5, false);
  return s;
}
function canvasRoundRect(g, x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
function smoothNormals(THREE, geo) {
  // ExtrudeGeometry is non-indexed, so its normals are per face. Average the
  // area-weighted face normals of coincident vertices for smooth bevels.
  const pos = geo.attributes.position, n = pos.count, acc = new Map(), keys = new Array(n);
  for (let i = 0; i < n; i++) keys[i] = `${Math.round(pos.getX(i) * 1e6)},${Math.round(pos.getY(i) * 1e6)},${Math.round(pos.getZ(i) * 1e6)}`;
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (let i = 0; i + 2 < n; i += 3) {
    a.fromBufferAttribute(pos, i); b.fromBufferAttribute(pos, i + 1); c.fromBufferAttribute(pos, i + 2);
    b.sub(a); c.sub(a); b.cross(c);
    for (let k = 0; k < 3; k++) { const v = acc.get(keys[i + k]); if (v) v.add(b); else acc.set(keys[i + k], b.clone()); }
  }
  const out = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const v = acc.get(keys[i]);
    if (!v) continue;
    const l = v.length() || 1;
    out[i * 3] = v.x / l; out[i * 3 + 1] = v.y / l; out[i * 3 + 2] = v.z / l;
  }
  geo.setAttribute('normal', new THREE.BufferAttribute(out, 3));
}
function remapUV(geo, w, h) {
  const pos = geo.attributes.position, uv = geo.attributes.uv;
  for (let i = 0; i < pos.count; i++) uv.setXY(i, pos.getX(i) / w + 0.5, pos.getY(i) / h + 0.5);
  uv.needsUpdate = true;
}
function makeScreenTexture(THREE, sw, sh) {
  const w = 512, h = Math.round(512 * sh / sw);
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d');
  const bg = g.createLinearGradient(0, 0, w, h);
  bg.addColorStop(0, '#0d2027'); bg.addColorStop(1, '#173540');
  g.fillStyle = bg; g.fillRect(0, 0, w, h);
  const cx = w / 2, cy = h * 0.56;
  g.strokeStyle = 'rgba(208,166,80,0.30)'; g.lineWidth = 2;
  for (const r of [78, 160, 240]) { g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.stroke(); }
  const arrow = (x1, y1, color) => {
    g.strokeStyle = color; g.fillStyle = color; g.lineWidth = 10; g.lineCap = 'round';
    g.beginPath(); g.moveTo(cx, cy); g.lineTo(x1, y1); g.stroke();
    const a = Math.atan2(y1 - cy, x1 - cx);
    g.beginPath(); g.moveTo(x1 + Math.cos(a) * 28, y1 + Math.sin(a) * 28);
    g.lineTo(x1 + Math.cos(a + 2.5) * 24, y1 + Math.sin(a + 2.5) * 24);
    g.lineTo(x1 + Math.cos(a - 2.5) * 24, y1 + Math.sin(a - 2.5) * 24); g.closePath(); g.fill();
  };
  arrow(cx + 150, cy, C.x);
  arrow(cx, cy - 200, C.y);
  g.strokeStyle = C.z; g.lineWidth = 8; g.beginPath(); g.arc(cx, cy, 24, 0, Math.PI * 2); g.stroke();
  g.fillStyle = C.z; g.beginPath(); g.arc(cx, cy, 8, 0, Math.PI * 2); g.fill();
  g.font = `700 46px ${FONT}`; g.fillStyle = 'rgba(236,230,214,0.92)'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText('x', cx + 210, cy); g.fillText('y', cx, cy - 262); g.fillText('z', cx - 50, cy + 52);
  g.fillStyle = '#040809'; canvasRoundRect(g, cx - 96, -20, 192, 62, 24); g.fill();
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  return tex;
}
function makePhone(THREE) {
  const {W, H, D, R} = PH, bev = 0.0016;
  const g = new THREE.Group();
  const frameMat = new THREE.MeshStandardMaterial({color: 0xd3d7da, metalness: 0.85, roughness: 0.3});
  const bodyGeo = new THREE.ExtrudeGeometry(roundedRect(THREE, W - 2 * bev, H - 2 * bev, R - bev),
    {depth: D - 2 * bev, bevelEnabled: true, bevelThickness: bev, bevelSize: bev, bevelSegments: 6, curveSegments: 24});
  bodyGeo.translate(0, 0, -(D - 2 * bev) / 2);
  smoothNormals(THREE, bodyGeo);
  g.add(new THREE.Mesh(bodyGeo, frameMat));
  const back = new THREE.Mesh(new THREE.ShapeGeometry(roundedRect(THREE, W - 2 * bev - 0.0006, H - 2 * bev - 0.0006, R - bev - 0.0003), 24),
    new THREE.MeshStandardMaterial({color: 0xe8e4da, metalness: 0.0, roughness: 0.4}));
  back.position.z = -D / 2 - 0.00006; back.rotation.y = Math.PI; g.add(back);
  const sw = W - 0.0062, sh = H - 0.0062;
  const screenGeo = new THREE.ShapeGeometry(roundedRect(THREE, sw, sh, R - 0.0031), 24);
  remapUV(screenGeo, sw, sh);
  const tex = makeScreenTexture(THREE, sw, sh);
  const screen = new THREE.Mesh(screenGeo, new THREE.MeshStandardMaterial({map: tex, emissive: 0xffffff, emissiveMap: tex,
    emissiveIntensity: 0.6, roughness: 0.12, metalness: 0.0}));
  screen.position.z = D / 2 + 0.00006; g.add(screen);
  // single rear camera: top-left seen from the back, so +x, +y in the phone frame
  const cx = W / 2 - 0.0165, cy = H / 2 - 0.0165;
  const bumpGeo = new THREE.ExtrudeGeometry(roundedRect(THREE, 0.0185, 0.0185, 0.0055),
    {depth: 0.0007, bevelEnabled: true, bevelThickness: 0.0003, bevelSize: 0.0003, bevelSegments: 3, curveSegments: 16});
  smoothNormals(THREE, bumpGeo);
  const bump = new THREE.Mesh(bumpGeo, new THREE.MeshStandardMaterial({color: 0xe2ded4, metalness: 0.1, roughness: 0.3}));
  bump.rotation.y = Math.PI; bump.position.set(cx, cy, -D / 2); g.add(bump);
  const glass = new THREE.MeshStandardMaterial({color: 0x0b1215, metalness: 0.3, roughness: 0.08});
  const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.0052, 0.0052, 0.0014, 40), glass);
  lens.rotation.x = Math.PI / 2; lens.position.set(cx, cy, -D / 2 - 0.0012); g.add(lens);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.0054, 0.0005, 12, 48), frameMat);
  ring.position.set(cx, cy, -D / 2 - 0.0019); g.add(ring);
  const flash = new THREE.Mesh(new THREE.CircleGeometry(0.0011, 20), new THREE.MeshStandardMaterial({color: 0xf4e6c0, emissive: 0x3a3020}));
  flash.rotation.y = Math.PI; flash.position.set(cx - 0.0064, cy + 0.0064, -D / 2 - 0.00106); g.add(flash);
  const btn = (x, y, len) => { const m = new THREE.Mesh(new THREE.BoxGeometry(0.0009, len, 0.0024), frameMat); m.position.set(x, y, 0); g.add(m); };
  btn(-W / 2 - 0.0003, 0.040, 0.0065);
  btn(-W / 2 - 0.0003, 0.0265, 0.0105);
  btn(-W / 2 - 0.0003, 0.0135, 0.0105);
  btn(W / 2 + 0.0003, 0.028, 0.017);
  return g;
}
function makeAxes(THREE) {
  const g = new THREE.Group();
  const add = (axis, len, color) => {
    const mat = new THREE.MeshBasicMaterial({color, toneMapped: false});
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.0011, 0.0011, len, 10), mat);
    shaft.position.y = len / 2;
    const head = new THREE.Mesh(new THREE.ConeGeometry(0.0042, 0.012, 16), mat);
    head.position.y = len + 0.006;
    const a = new THREE.Group(); a.add(shaft, head);
    if (axis === 'x') a.rotation.z = -Math.PI / 2;
    if (axis === 'z') a.rotation.x = Math.PI / 2;
    g.add(a);
  };
  add('x', 0.072, C.x); add('y', 0.105, C.y); add('z', 0.055, C.z);
  return g;
}
function makeGhost(THREE) {
  const {W, H, D} = PH, g = new THREE.Group();
  const geo = new THREE.BoxGeometry(W, H, D);
  const ivory = 0xece6d6;
  g.add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({color: ivory, transparent: true, opacity: 0.08, depthWrite: false, toneMapped: false})));
  g.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo), new THREE.LineBasicMaterial({color: ivory, transparent: true, opacity: 0.55, toneMapped: false})));
  // a bar near the top edge of the screen side tells front from back
  const top = new THREE.Mesh(new THREE.PlaneGeometry(W * 0.45, 0.004), new THREE.MeshBasicMaterial({color: ivory, transparent: true, opacity: 0.6, side: THREE.DoubleSide, depthWrite: false, toneMapped: false}));
  top.position.set(0, H / 2 - 0.008, D / 2 + 0.0004); g.add(top);
  return g;
}
function makeCompassTexture(THREE, magnetic) {
  const S = 1024, c = document.createElement('canvas'); c.width = c.height = S;
  const g = c.getContext('2d'), m = S / 2;
  const fade = g.createRadialGradient(m, m, 0, m, m, m);
  fade.addColorStop(0, 'rgba(36,74,88,0.50)'); fade.addColorStop(0.86, 'rgba(36,74,88,0.30)'); fade.addColorStop(1, 'rgba(36,74,88,0)');
  g.fillStyle = fade; g.beginPath(); g.arc(m, m, m, 0, Math.PI * 2); g.fill();
  const brass = a => `rgba(208,166,80,${a})`;
  const ring = (r, w, a) => { g.strokeStyle = brass(a); g.lineWidth = w; g.beginPath(); g.arc(m, m, r, 0, Math.PI * 2); g.stroke(); };
  ring(S * 0.46, 3, 0.7); ring(S * 0.405, 1.5, 0.45); ring(S * 0.2, 1.2, 0.25);
  g.strokeStyle = brass(0.18); g.lineWidth = 1.2;
  g.beginPath(); g.moveTo(m, m - S * 0.4); g.lineTo(m, m + S * 0.4); g.moveTo(m - S * 0.4, m); g.lineTo(m + S * 0.4, m); g.stroke();
  for (let d = 0; d < 360; d += 5) {
    const a = d * Math.PI / 180, len = d % 90 === 0 ? 36 : d % 30 === 0 ? 24 : 11;
    const r1 = S * 0.46, r0 = r1 - len;
    g.strokeStyle = brass(d % 30 === 0 ? 0.8 : 0.5); g.lineWidth = d % 30 === 0 ? 3 : 1.6;
    g.beginPath(); g.moveTo(m + Math.sin(a) * r0, m - Math.cos(a) * r0); g.lineTo(m + Math.sin(a) * r1, m - Math.cos(a) * r1); g.stroke();
  }
  g.textAlign = 'center'; g.textBaseline = 'middle';
  if (magnetic) {
    const lab = [['N', 0, brass(0.95)], ['E', 90, 'rgba(236,230,214,0.75)'], ['S', 180, 'rgba(236,230,214,0.75)'], ['W', 270, 'rgba(236,230,214,0.75)']];
    g.font = `700 54px ${FONT}`;
    for (const [t, d, col] of lab) { const a = d * Math.PI / 180, r = S * 0.35; g.fillStyle = col; g.fillText(t, m + Math.sin(a) * r, m - Math.cos(a) * r); }
  } else {
    g.fillStyle = brass(0.9);
    g.beginPath(); g.moveTo(m, m - S * 0.385); g.lineTo(m - 20, m - S * 0.335); g.lineTo(m + 20, m - S * 0.335); g.closePath(); g.fill();
  }
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  return tex;
}
function makeShadow(THREE) {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d'), grad = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  grad.addColorStop(0, 'rgba(4,12,15,0.55)'); grad.addColorStop(1, 'rgba(4,12,15,0)');
  g.fillStyle = grad; g.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(c);
  return new THREE.Mesh(new THREE.PlaneGeometry(0.2, 0.2), new THREE.MeshBasicMaterial({map: tex, transparent: true, depthWrite: false, toneMapped: false}));
}
function makeTrail(THREE, n) {
  const pos = new Float32Array(n * 3), col = new Float32Array(n * 3);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  geo.setDrawRange(0, 0);
  const line = new THREE.Line(geo, new THREE.LineBasicMaterial({vertexColors: true, toneMapped: false}));
  line.frustumCulled = false;
  const bg = new THREE.Color(0x183440), br = new THREE.Color(C.brass), tmp = new THREE.Color();
  for (let i = 0; i < n; i++) { tmp.copy(bg).lerp(br, i / (n - 1)); col.set([tmp.r, tmp.g, tmp.b], i * 3); }
  let count = 0;
  return {
    line,
    push(p) {
      if (count < n) count++;
      pos.copyWithin(0, 3, n * 3);
      pos[n * 3 - 3] = p.x; pos[n * 3 - 2] = p.y; pos[n * 3 - 1] = p.z;
      geo.setDrawRange(n - count, count);
      geo.attributes.position.needsUpdate = true;
    },
    clear() { count = 0; geo.setDrawRange(0, 0); },
  };
}
function makeEnvironment(THREE, renderer) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const env = new THREE.Scene();
  env.add(new THREE.Mesh(new THREE.BoxGeometry(10, 10, 10), new THREE.MeshBasicMaterial({color: 0x1d3e4a, side: THREE.BackSide})));
  const panel = (w, h, color, k, x, y, z) => {
    const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({color: new THREE.Color(color).multiplyScalar(k), side: THREE.DoubleSide}));
    p.position.set(x, y, z); p.lookAt(0, 0, 0); env.add(p);
  };
  panel(4, 2.2, 0xfff0d8, 3.2, -2.2, 3.0, 2.4);
  panel(3, 3, 0x9fd4e6, 1.4, 3.2, 1.0, -2.2);
  panel(7, 0.7, 0xffffff, 1.3, 0, 4.6, 0);
  const tex = pmrem.fromScene(env, 0.04).texture;
  pmrem.dispose();
  return tex;
}
class Orbit {
  constructor(dom, camera, THREE) {
    this.dom = dom; this.cam = camera; this.T = THREE;
    this.target = new THREE.Vector3(0, -0.02, 0);
    this.home = {az: 0, el: 0.4, dist: 0.62};
    this.reset();
    dom.addEventListener('pointerdown', e => {
      if (e.button !== 0 && e.button !== 2) return;
      dom.setPointerCapture(e.pointerId);
      this.drag = {x: e.clientX, y: e.clientY, pan: e.button === 2 || e.shiftKey};
    });
    dom.addEventListener('pointermove', e => {
      if (!this.drag) return;
      const dx = e.clientX - this.drag.x, dy = e.clientY - this.drag.y;
      this.drag.x = e.clientX; this.drag.y = e.clientY;
      if (this.drag.pan) this.pan(dx, dy);
      else { this.az -= dx * 0.0065; this.el = clamp(this.el + dy * 0.0065, -1.45, 1.45); }
    });
    const end = () => { this.drag = null; };
    dom.addEventListener('pointerup', end); dom.addEventListener('pointercancel', end);
    dom.addEventListener('contextmenu', e => e.preventDefault());
    dom.addEventListener('wheel', e => {
      e.preventDefault();
      this.dist = clamp(this.dist * Math.exp(e.deltaY * (e.ctrlKey ? 0.01 : 0.0015)), 0.18, 5);
    }, {passive: false});
    dom.addEventListener('dblclick', () => this.reset());
    dom.addEventListener('keydown', e => {
      const k = e.key;
      if (k === 'ArrowLeft') this.az += 0.08; else if (k === 'ArrowRight') this.az -= 0.08;
      else if (k === 'ArrowUp') this.el = clamp(this.el + 0.06, -1.45, 1.45);
      else if (k === 'ArrowDown') this.el = clamp(this.el - 0.06, -1.45, 1.45);
      else if (k === '+' || k === '=') this.dist = clamp(this.dist * 0.9, 0.18, 5);
      else if (k === '-') this.dist = clamp(this.dist / 0.9, 0.18, 5);
      else if (k === '0') this.reset();
      else return;
      e.preventDefault();
    });
  }
  reset() { Object.assign(this, this.home); this.target.set(0, -0.02, 0); }
  pan(dx, dy) {
    const s = this.dist * 0.0011, T = this.T;
    const right = new T.Vector3().setFromMatrixColumn(this.cam.matrix, 0);
    const up = new T.Vector3().setFromMatrixColumn(this.cam.matrix, 1);
    this.target.addScaledVector(right, -dx * s).addScaledVector(up, dy * s);
  }
  update() {
    const ce = Math.cos(this.el), t = this.target;
    this.cam.position.set(t.x + this.dist * Math.sin(this.az) * ce, t.y + this.dist * Math.sin(this.el), t.z + this.dist * Math.cos(this.az) * ce);
    this.cam.lookAt(t);
  }
}

async function initScene() {
  let THREE;
  try { THREE = await loadThree(); } catch (e) { $('#scene-fallback').hidden = false; $('#scene').hidden = true; return null; }
  try { await Promise.race([document.fonts.ready, new Promise(r => setTimeout(r, 1500))]); } catch (e) { /* fonts optional */ }
  const canvas = $('#scene'), vp = $('#viewport');
  const renderer = new THREE.WebGLRenderer({canvas, antialias: true, alpha: true, powerPreference: 'high-performance'});
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  const scene3 = new THREE.Scene();
  scene3.environment = makeEnvironment(THREE, renderer);
  const camera = new THREE.PerspectiveCamera(36, 1, 0.01, 60);
  scene3.add(new THREE.HemisphereLight(0xf2ead8, 0x16303a, 0.9));
  const key = new THREE.DirectionalLight(0xfff0d8, 2.4); key.position.set(-0.8, 1.6, 1.2); scene3.add(key);
  const rim = new THREE.DirectionalLight(0x8fd3e8, 1.1); rim.position.set(1.0, 0.6, -1.4); scene3.add(rim);
  const world = new THREE.Group();          // children use phyphox/ENU coordinates: x east, y north, z up
  world.rotation.x = -Math.PI / 2;
  scene3.add(world);
  const texMag = makeCompassTexture(THREE, true), texFwd = makeCompassTexture(THREE, false);
  const compass = new THREE.Mesh(new THREE.CircleGeometry(0.55, 96), new THREE.MeshBasicMaterial({map: texMag, transparent: true, depthWrite: false, toneMapped: false}));
  compass.position.z = FLOOR_Z; world.add(compass);
  const shadow = makeShadow(THREE); shadow.position.z = FLOOR_Z + 0.0005; world.add(shadow);
  const trail = makeTrail(THREE, 200); world.add(trail.line);
  const phone = makePhone(THREE); world.add(phone);
  const axes = makeAxes(THREE); phone.add(axes);
  const ghost = makeGhost(THREE); ghost.visible = false; world.add(ghost);
  const orbit = new Orbit(canvas, camera, THREE);
  const resize = () => {
    const r = vp.getBoundingClientRect();
    renderer.setSize(Math.max(1, r.width), Math.max(1, r.height), false);
    camera.aspect = r.width / Math.max(1, r.height);
    camera.updateProjectionMatrix();
  };
  new ResizeObserver(resize).observe(vp);
  resize();
  const tq = new THREE.Quaternion(), dq = new THREE.Quaternion(), tp = new THREE.Vector3(), dp = new THREE.Vector3();
  const gq = new THREE.Quaternion(), gdq = new THREE.Quaternion(), gp = new THREE.Vector3(), gdp = new THREE.Vector3();
  const follow = new THREE.Vector3();
  let snap = true, ghostSeen = false, ghostHasPos = false, yawT = 0, yaw = 0;
  return {
    setTarget(msg) {
      tq.set(msg.q[1], msg.q[2], msg.q[3], msg.q[0]);
      tp.set(msg.p[0], msg.p[1], msg.p[2]);
      yawT = msg.dy || 0;
      if (msg.gq) {
        gq.set(msg.gq[1], msg.gq[2], msg.gq[3], msg.gq[0]);
        ghostHasPos = !!msg.gp;
        if (msg.gp) gp.set(msg.gp[0], msg.gp[1], msg.gp[2]);
        if (!ghostSeen) { gdq.copy(gq); gdp.copy(ghostHasPos ? gp : tp); }
        ghostSeen = true;
      } else ghostSeen = false;
    },
    setMode(mode) { compass.material.map = mode === '9axis' ? texMag : texFwd; compass.material.needsUpdate = true; },
    reset() { snap = true; trail.clear(); },
    frame(dt) {
      const k = view.smoothing > 0 ? 1 - Math.exp(-dt * 1000 / view.smoothing) : 1;
      if (snap) { dq.copy(tq); dp.copy(tp); yaw = yawT; snap = false; }
      else { dq.slerp(tq, k); dp.lerp(tp, k); }
      phone.quaternion.copy(dq); phone.position.copy(dp);
      axes.visible = view.axes;
      ghost.visible = view.ghost && ghostSeen;
      if (ghost.visible) {
        gdq.slerp(gq, k); gdp.lerp(ghostHasPos ? gp : dp, k);
        ghost.quaternion.copy(gdq); ghost.position.copy(gdp);
      }
      yaw += wrapPi(yawT - yaw) * k;
      compass.rotation.z = yaw;
      compass.visible = view.compass;
      const hgt = Math.max(0, dp.z - FLOOR_Z);
      shadow.position.x = dp.x; shadow.position.y = dp.y;
      shadow.material.opacity = 1 / (1 + hgt * 5);
      shadow.scale.setScalar(1 + hgt * 1.4);
      trail.line.visible = view.trail;
      if (view.trail) trail.push(dp);
      if (view.follow) {
        follow.set(dp.x, dp.z, -dp.y);
        orbit.target.lerp(follow, 1 - Math.exp(-dt / 0.35));
      }
      orbit.update();
      renderer.render(scene3, camera);
    },
    resetView() { orbit.reset(); },
  };
}

// ---------------------------------------------------------------- calibration wizard
const wiz = {stage: 'intro', open: false, did: {}};
function wizOpen() {
  wiz.stage = 'intro'; wiz.did = {};
  for (const id of ['res-imu', 'res-mag']) $('#' + id).replaceChildren();
  for (const id of ['msg-imu', 'msg-mag']) $('#' + id).textContent = '';
  setMeter('m-imu', 0); setMeter('m-mag', 0);
  wizRender(null);
  $('#dlg-calib').showModal();
  wiz.open = true;
}
function wizClose() {
  if (app.calib && app.calib.phase === 'running') api('/api/calibrate', {cmd: 'cancel'});
  if ($('#dlg-calib').open) $('#dlg-calib').close();
  wiz.open = false;
}
function setMeter(id, frac) {
  const m = $('#' + id);
  m.firstElementChild.style.width = `${Math.round(clamp(frac, 0, 1) * 100)}%`;
  m.setAttribute('aria-valuenow', String(Math.round(clamp(frac, 0, 1) * 100)));
}
function results(id, rows) {
  $('#' + id).replaceChildren(...rows.flatMap(([k, v]) => [el('dt', null, k), el('dd', null, v)]));
}
function onCalib(cal) {
  app.calib = cal;
  if (!wiz.open || !cal.step) return;
  const pre = cal.step === 'imu' ? 'imu' : 'mag';
  wiz.stage = cal.phase === 'running' ? pre : cal.phase === 'done' ? `${pre}-done` : cal.phase === 'failed' ? `${pre}-failed` : wiz.stage;
  $('#msg-' + pre).textContent = cal.message || '';
  setMeter('m-' + pre, cal.progress || 0);
  if (cal.phase === 'done' && cal.result) {
    const r = cal.result;
    wiz.did[pre] = true;
    if (pre === 'imu') results('res-imu', [
      ['Gyro offset', `${r.gyro_bias.map(v => fmtNum(v * RAD, 2)).join(', ')} °/s`],
      ['Gravity', `${r.g.toFixed(3)} m/s²`],
      ['Gyro noise', `${(r.gyro_noise * RAD).toFixed(3)} °/s`],
      ['Accel noise', `${r.acc_noise.toFixed(3)} m/s²`]]);
    else results('res-mag', [
      ['Offset', `${r.offset.map(v => fmtNum(v, 1)).join(', ')} µT`],
      ['Scale', r.scale.map(v => v.toFixed(3)).join(', ')],
      ['Field strength', `${r.field.toFixed(1)} µT`],
      ['Fit scatter', `${r.residual.toFixed(2)}%`],
      ['Directions covered', `${r.coverage}%`],
      ...(r.dip != null ? [['Dip angle', `${r.dip.toFixed(1)}°`]] : [])]);
  }
  wizRender(cal);
}
function wizRender(cal) {
  const s = wiz.stage;
  const imu = $('#step-imu'), mag = $('#step-mag');
  imu.dataset.state = s === 'imu-failed' ? 'failed' : wiz.did.imu ? 'done' : (s === 'intro' || s === 'imu') ? 'active' : 'idle';
  mag.dataset.state = s === 'mag-failed' ? 'failed' : wiz.did.mag ? 'done' : (s === 'mag' || s === 'imu-done') ? 'active' : 'idle';
  const next = $('#calib-next'), skip = $('#calib-skip'), cancel = $('#calib-cancel');
  skip.hidden = true; cancel.hidden = false; next.disabled = false; cancel.textContent = 'Cancel';
  if (s === 'intro') { next.textContent = 'Start'; skip.hidden = false; skip.textContent = 'Magnetometer only'; }
  else if (s === 'imu') { next.textContent = 'Measuring…'; next.disabled = true; }
  else if (s === 'imu-done') { next.textContent = 'Next: magnetometer'; skip.hidden = false; skip.textContent = 'Skip magnetometer'; cancel.hidden = true; }
  else if (s === 'imu-failed' || s === 'mag-failed') { next.textContent = 'Try again'; cancel.textContent = 'Close'; }
  else if (s === 'mag') { next.textContent = 'Finish now'; next.disabled = !(cal && cal.coverage >= 0.4); }
  else if (s === 'mag-done') { next.textContent = 'Done'; cancel.hidden = true; }
}
function wizNext() {
  const s = wiz.stage;
  if (s === 'intro' || s === 'imu-failed') { wiz.stage = 'imu'; wizRender(null); api('/api/calibrate', {cmd: 'imu'}); }
  else if (s === 'imu-done' || s === 'mag-failed') { wiz.stage = 'mag'; wizRender(null); api('/api/calibrate', {cmd: 'mag'}); }
  else if (s === 'mag') api('/api/calibrate', {cmd: 'finish'});
  else if (s === 'mag-done') wizClose();
}
function wizSkip() {
  if (wiz.stage === 'intro') { wiz.stage = 'mag'; wizRender(null); api('/api/calibrate', {cmd: 'mag'}); }
  else wizClose();
}

// ---------------------------------------------------------------- controls
function initControls() {
  $('#connect-form').addEventListener('submit', e => {
    e.preventDefault();
    if ($('#btn-connect').dataset.mode === 'disconnect') { api('/api/disconnect'); return; }
    const a = $('#addr').value.trim();
    if (!a) { $('#addr').focus(); toast('Type the address phyphox shows, such as 192.168.1.23.'); return; }
    api('/api/connect', {address: a});
  });
  const demo = () => api('/api/demo', {on: !(app.status && app.status.source === 'demo')});
  $('#btn-demo').addEventListener('click', demo);
  $('#empty-demo').addEventListener('click', demo);
  $('#btn-scan').addEventListener('click', async () => {
    const b = $('#btn-scan'); b.disabled = true; b.textContent = 'Searching…';
    const r = await api('/api/scan');
    b.disabled = false; b.textContent = 'Find phone';
    if (!r.ok) return;
    const list = $('#scan-list');
    list.replaceChildren(...r.found.map(f => el('li', null, el('button', {type: 'button', class: 'btn', onclick: () => {
      $('#addr').value = f.address; $('#scan-pop').hidden = true; api('/api/connect', {address: f.address});
    }}, f.address, el('span', null, f.title || 'phyphox')))));
    $('#scan-note').textContent = r.found.length
      ? 'Choose one to connect.'
      : `Nothing answered on ${r.networks.join(' or ') || 'this network'}. Make sure remote access is on, the phone's screen is awake and both devices share the network.`;
    $('#scan-pop').hidden = false;
  });
  $('#scan-close').addEventListener('click', () => { $('#scan-pop').hidden = true; });
  $('#btn-start').addEventListener('click', () => api('/api/phyphox', {cmd: 'start'}));
  $('#btn-pause').addEventListener('click', () => api('/api/phyphox', {cmd: 'stop'}));
  const help = () => $('#dlg-help').showModal();
  $('#btn-help').addEventListener('click', help);
  $('#empty-help').addEventListener('click', help);
  $('#help-close').addEventListener('click', () => $('#dlg-help').close());
  $('#help-x').addEventListener('click', () => $('#dlg-help').close());
  $('#btn-zero').addEventListener('click', () => api('/api/action', {action: 'zero_heading'}));
  $('#btn-recentre').addEventListener('click', () => api('/api/action', {action: 'reset_position'}));
  $('#btn-view').addEventListener('click', () => { if (scene) scene.resetView(); });
  $('#btn-restart').addEventListener('click', () => api('/api/action', {action: 'reset_orientation'}));
  for (const r of $$('input[name=mode]')) r.addEventListener('change', () => api('/api/settings', {mode: r.value}));
  $('#btn-reset-filter').addEventListener('click', () => app.cfg && api('/api/param/reset', {group: app.cfg.filter}));
  $('#btn-reset-position').addEventListener('click', () => api('/api/param/reset', {group: 'position'}));
  $('#btn-calibrate').addEventListener('click', wizOpen);
  const clr = $('#btn-calib-clear');
  clr.addEventListener('click', () => {
    if (clr.dataset.armed === '1') { clr.dataset.armed = ''; clr.textContent = 'Clear calibration'; api('/api/calibrate', {cmd: 'clear'}); return; }
    clr.dataset.armed = '1'; clr.textContent = 'Click again to clear';
    setTimeout(() => { clr.dataset.armed = ''; clr.textContent = 'Clear calibration'; }, 3000);
  });
  $('#calib-next').addEventListener('click', wizNext);
  $('#calib-skip').addEventListener('click', wizSkip);
  $('#calib-cancel').addEventListener('click', wizClose);
  $('#calib-x').addEventListener('click', wizClose);
  $('#dlg-calib').addEventListener('cancel', e => { e.preventDefault(); wizClose(); });
  // view options
  for (const cb of $$('input[data-view]')) {
    cb.checked = !!view[cb.dataset.view];
    cb.addEventListener('change', () => { view[cb.dataset.view] = cb.checked; savePrefs(); });
  }
  const sm = $('#opt-smooth'), smn = $('#opt-smooth-num');
  sm.value = smn.value = view.smoothing;
  sm.addEventListener('input', () => { view.smoothing = +sm.value; smn.value = sm.value; savePrefs(); });
  smn.addEventListener('change', () => { view.smoothing = clamp(+smn.value || 0, 0, 300); sm.value = smn.value = view.smoothing; savePrefs(); });
  // plots
  const pb = $('#btn-plots');
  const showPlots = on => {
    view.plots = on; savePrefs();
    $('#plots').hidden = !on;
    pb.setAttribute('aria-pressed', String(on)); pb.textContent = on ? 'Hide plots' : 'Show plots';
  };
  pb.addEventListener('click', () => showPlots(!view.plots));
  const segWin = $('#seg-win');
  segWin.replaceChildren(...[5, 10, 20, 30].map(w => el('label', null,
    el('input', {type: 'radio', name: 'win', value: w, checked: view.win === w}), el('span', {class: 'opt'}, `${w} s`))));
  for (const r of $$('input[name=win]')) r.addEventListener('change', () => { view.win = +r.value; savePrefs(); });
  const oc = $('#opt-calibrated'), od = $('#opt-deg');
  oc.checked = view.calibrated; od.checked = view.gyroDeg;
  oc.addEventListener('change', () => { view.calibrated = oc.checked; savePrefs(); for (const c of Object.values(plots.charts)) c.range = null; });
  od.addEventListener('change', () => { view.gyroDeg = od.checked; savePrefs(); plots.units(); });
  $('#btn-plot-pause').addEventListener('click', () => plots.togglePause());
  showPlots(view.plots);
}

// ---------------------------------------------------------------- server events
function setLink(up) {
  app.linkUp = up;
  if (app.status) onStatus(app.status); else renderNotices(null);
}
function connectEvents() {
  const es = new EventSource('/events');
  es.addEventListener('open', () => setLink(true));
  es.addEventListener('error', () => setLink(false));
  es.addEventListener('config', e => onConfig(JSON.parse(e.data)));
  es.addEventListener('status', e => onStatus(JSON.parse(e.data)));
  es.addEventListener('state', e => onState(JSON.parse(e.data)));
  es.addEventListener('calib', e => onCalib(JSON.parse(e.data)));
  es.addEventListener('reset', () => onReset());
}

// ---------------------------------------------------------------- boot
let scene = null;
plots.init();
initControls();
connectEvents();
let lastFrame = performance.now(), plotClock = 0;
function tick(now) {
  const dt = Math.min(0.1, (now - lastFrame) / 1000);
  lastFrame = now;
  if (scene) scene.frame(dt);
  plotClock += dt;
  if (plotClock >= 1 / 30) { plotClock = 0; plots.draw(); }
  requestAnimationFrame(tick);
}
requestAnimationFrame(tick);
initScene().then(s => {
  scene = s;
  if (scene && app.cfg) scene.setMode(app.cfg.mode);
  if (scene && app.last) scene.setTarget(app.last);
}).catch(e => {
  console.error(e);
  const fb = $('#scene-fallback');
  fb.firstElementChild.textContent = `The 3D view couldn't start (${e && e.message ? e.message : 'WebGL error'}). Plots and controls still work; try another browser if this persists.`;
  fb.hidden = false;
});
</script>
</body>
</html>
"""


# =============================================================================
# A ready-made phyphox experiment (served at /phyphox-imu-stream.phyphox):
# accelerometer, gyroscope and magnetometer at 100 Hz plus the system's own
# attitude estimate, which the page shows as a reference phone.
# =============================================================================

def _phyphox_experiment():
    sensors = [
        ("accelerometer", "acc", "Acceleration", "m/s²", ("x", "y", "z"), False),
        ("gyroscope", "gyr", "Rotation rate", "rad/s", ("x", "y", "z"), False),
        ("magnetic_field", "mag", "Magnetic field", "µT", ("x", "y", "z"), False),
        ("attitude", "att", "Attitude", "", ("x", "y", "z", "abs"), True),
    ]
    names = {"x": "X", "y": "Y", "z": "Z", "abs": "W"}
    containers, inputs, values, exports = [], [], [], []
    for stype, pre, label, unit, comps, optional in sensors:
        bufs = {c: f"{pre}{names[c]}" for c in comps}
        bufs["t"] = f"{pre}_time"
        containers += [f'        <container size="0">{b}</container>' for b in bufs.values()]
        outs = "\n".join(f'            <output component="{c}">{b}</output>' for c, b in bufs.items())
        extra = ' ignoreUnavailable="true"' if optional else ""
        inputs.append(f'        <sensor type="{stype}" rate="100"{extra}>\n{outs}\n        </sensor>')
        if not optional:
            for c in comps:
                values.append(f'            <value label="{label} {c}" size="1" precision="2" unit="{unit}">'
                              f'<input>{bufs[c]}</input></value>')
        cols = [f'            <data name="Time (s)">{bufs["t"]}</data>']
        cols += [f'            <data name="{label} {names[c]}">{bufs[c]}</data>' for c in comps]
        exports.append(f'        <set name="{label}">\n' + "\n".join(cols) + "\n        </set>")
    nl = "\n"
    return f"""<phyphox version="1.15" locale="en">
    <title>IMU stream (100 Hz)</title>
    <category>Remote IMU</category>
    <description>Accelerometer, gyroscope and magnetometer at 100 Hz, plus the phone's own attitude estimate, for streaming to phyphox_imu_viz.py. Choose "Allow remote access" from the menu and press play.</description>
    <data-containers>
{nl.join(containers)}
    </data-containers>
    <input>
{nl.join(inputs)}
    </input>
    <views>
        <view label="Live values">
            <info label="Enable remote access from the menu, then connect from phyphox_imu_viz.py on your computer."/>
{nl.join(values)}
        </view>
    </views>
    <export>
{nl.join(exports)}
    </export>
</phyphox>
"""


PHYPHOX_EXPERIMENT = _phyphox_experiment()


# =============================================================================
# Entry point
# =============================================================================

def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Live 3D orientation and motion of your phone from phyphox IMU data.",
        epilog="Example: uv run phyphox_imu_viz.py --phone 192.168.1.23   or   uv run phyphox_imu_viz.py --demo")
    ap.add_argument("--phone", metavar="ADDRESS",
                    help="the address phyphox shows for remote access, e.g. 192.168.1.23 or http://192.168.1.23:8080")
    ap.add_argument("--demo", action="store_true", help="start with a simulated phone")
    ap.add_argument("--port", type=int, default=8000, help="port for the web page (default 8000)")
    ap.add_argument("--host", default="127.0.0.1",
                    help="interface for the web page (default 127.0.0.1: this computer only)")
    ap.add_argument("--poll-hz", type=float, default=40.0, help="how often to ask phyphox for new samples (default 40)")
    ap.add_argument("--no-browser", action="store_true", help="don't open a browser tab")
    ap.add_argument("--settings", default=str(Path(__file__).resolve().with_name("phyphox_imu_viz_settings.json")),
                    help="where settings and calibration are saved")
    args = ap.parse_args(argv)

    engine = Engine(args.settings, poll_hz=args.poll_hz)
    Handler.engine = engine
    server, err = None, None
    for port in range(args.port, args.port + 11):
        try:
            server = Server((args.host, port), Handler)
            break
        except OSError as e:
            err = e
    if server is None:
        print(f"Couldn't open a port between {args.port} and {args.port + 10}: {err}")
        return 1
    if args.host not in ("127.0.0.1", "localhost", "::1"):
        extra = {args.host.lower(), socket.gethostname().lower()}
        extra.update(local_ipv4_addresses())
        server.extra_hosts = extra
    port = server.server_address[1]
    url = f"http://localhost:{port}/"
    engine.start()
    if args.demo:
        engine.start_demo()
    elif args.phone:
        try:
            engine.connect_async(args.phone)
        except ApiError as e:
            print(e)
    print(f"phyphox IMU viewer {VERSION}: open {url}")
    if args.host not in ("127.0.0.1", "localhost", "::1"):
        print(f"Also listening on {args.host}:{port} for other devices.")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print("\nStopping…")
    finally:
        engine.stop()
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())