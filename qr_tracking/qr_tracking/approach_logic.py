"""Pure logic for centring the camera on the tray QR and moving towards it.

No ROS here, so it can be tested in a simulation. tray_approach.py wraps it.
Phase 1: centre the CAMERA on the QR and approach until stop_distance_mm.
Phase 2 (later): shift by the camera->gripper offset so the GRIPPER is centred.
"""
import math

AXES = {'+x': (1, 0, 0), '-x': (-1, 0, 0), '+y': (0, 1, 0), '-y': (0, -1, 0),
        '+z': (0, 0, 1), '-z': (0, 0, -1)}


def clamp(v, lim):
    return max(-lim, min(lim, v))


class ApproachLogic:
    def __init__(self, qr_size_mm=60.0, hfov_deg=60.0, image_width=640,
                 img_right_axis='+x', img_down_axis='+y', approach_axis='+z',
                 gain_xy=0.8, gain_z=0.6, max_step_xy=30.0, max_step_z=40.0,
                 tol_mm=2.0, centred_for_descent_mm=10.0, stop_distance_mm=120.0,
                 max_total_descent_mm=400.0, max_iterations=40,
                 gripper_offset_x_mm=0.0, gripper_offset_y_mm=0.0):
        self.qr = qr_size_mm
        self.f_px = (image_width / 2) / math.tan(math.radians(hfov_deg) / 2)
        self.right, self.down = AXES[img_right_axis], AXES[img_down_axis]
        self.app = AXES[approach_axis]
        self.gxy, self.gz = gain_xy, gain_z
        self.mxy, self.mz = max_step_xy, max_step_z
        self.tol, self.cfd, self.stop = tol_mm, centred_for_descent_mm, stop_distance_mm
        self.max_desc, self.max_it = max_total_descent_mm, max_iterations
        self.grip = (gripper_offset_x_mm, gripper_offset_y_mm)
        self.descended, self.it = 0.0, 0
        self.last = None          # (qr size px, descent mm) of the previous step
        self.prev_lateral = None
        self.grew = 0

    def measure(self, det, width, height):
        """det: one detection from qr_detector. Returns (dx, dy, dist) in mm.
        dx = QR right of image centre, dy = QR below centre, dist = camera to QR."""
        mm_per_px = self.qr / det['size']
        dx = (det['cx'] - width / 2) * mm_per_px
        dy = (det['cy'] - height / 2) * mm_per_px
        dist = self.f_px * self.qr / det['size']
        return dx, dy, dist

    def step(self, det, width, height):
        """Returns (status, move, info). status: 'move' | 'done' | 'abort'.
        move = (x, y, z) relative move in the TOOL frame, mm."""
        self.it += 1
        if self.it > self.max_it:
            return 'abort', None, 'too many iterations'
        if det is None:
            return 'abort', None, 'tray QR not visible'
        if self.last and self.last[1] > 10 and det['size'] > self.last[0] * 1.03:
            # moved closer by d mm and the QR grew from s1 to s2 px -> real distance
            s1, d = self.last
            dist_now = d * s1 / (det['size'] - s1)
            f_new = dist_now * det['size'] / self.qr
            self.f_px = 0.5 * self.f_px + 0.5 * f_new      # smooth the estimate
        dx, dy, dist = self.measure(det, width, height)
        lateral = math.hypot(dx, dy)
        info = f'off right {dx:+.1f} down {dy:+.1f} mm, distance ~{dist:.0f} mm'
        # safety: if the error keeps growing, the axis mapping is wrong
        if self.prev_lateral is not None and lateral > self.prev_lateral + 2:
            self.grew += 1
            if self.grew >= 2:
                return 'abort', None, info + ' -> error growing: check img_*_axis params'
        else:
            self.grew = 0
        self.prev_lateral = lateral
        if lateral < self.tol and dist <= self.stop + 5:
            return 'done', None, info
        mx, my = clamp(self.gxy * dx, self.mxy), clamp(self.gxy * dy, self.mxy)
        mz = 0.0
        if lateral < self.cfd and dist > self.stop:
            mz = min(self.gz * (dist - self.stop) + 2.0, self.mz, dist - self.stop,
                     self.max_desc - self.descended)
            mz = max(mz, 0.0)
        if mz == 0.0 and lateral < self.tol:
            return 'done', None, info + ' (descent limit)'
        self.descended += mz
        self.last = (det['size'], mz)
        move = tuple(mx * r + my * d + mz * a for r, d, a in zip(self.right, self.down, self.app))
        return 'move', move, info

    def gripper_shift(self):
        """Phase 2: tool-frame move that puts the gripper where the camera points.
        gripper_offset_x/y_mm = where the gripper is relative to the camera lens,
        measured in image directions (x = image right, y = image down)."""
        gx, gy = self.grip
        return tuple(-gx * r - gy * d for r, d in zip(self.right, self.down))


def axes_from_calibration(shift_for_tool_x, shift_for_tool_y):
    """Calibration helper. Move the tool +D mm along tool x, then along tool y,
    and pass the QR's image shift (dx_px, dy_px) for each. The QR moves OPPOSITE
    to the camera, so a camera move to the image-right shows as a QR shift left.
    Returns (img_right_axis, img_down_axis)."""
    best = {}
    for name, (sx, sy) in (('x', shift_for_tool_x), ('y', shift_for_tool_y)):
        if abs(sx) >= abs(sy):      # this tool axis moves the view left/right
            best['right'] = ('+' if sx < 0 else '-') + name
        else:
            best['down'] = ('+' if sy < 0 else '-') + name
    if 'right' not in best or 'down' not in best:
        raise ValueError('both tool axes moved the image the same way; repeat with the QR in view')
    return best['right'], best['down']
