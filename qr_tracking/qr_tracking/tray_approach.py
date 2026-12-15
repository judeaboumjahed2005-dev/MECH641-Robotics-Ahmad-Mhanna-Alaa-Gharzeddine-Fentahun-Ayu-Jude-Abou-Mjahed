"""Centre the camera on the tray QR and move towards it (phase 1).

Needs: dobot bringup (TCP mode), camera node, qr_detector.
  ros2 run qr_tracking tray_approach                          # dry run: 1 step, no motion
  ros2 run qr_tracking tray_approach --ros-args -p dry_run:=false
  ros2 run qr_tracking tray_approach --ros-args -p calibrate:=true -p dry_run:=false
Moves are relative, in the TOOL frame (RelMovLTool), so they do not depend on
where the arm is. Start from tray_above with the QR in view.
"""
import json
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from qr_tracking.approach_logic import ApproachLogic, axes_from_calibration

ROBOT_RUNNING = 7          # Dobot robot_mode while a motion is executing
SRV = '/dobot_bringup_ros2/srv/'


class TrayApproach(Node):
    def __init__(self):
        super().__init__('tray_approach')
        p = {'target': 'TRAY', 'qr_size_mm': 60.0, 'hfov_deg': 60.0,
             'img_right_axis': '+x', 'img_down_axis': '+y', 'approach_axis': '+z',
             'stop_distance_mm': 120.0, 'tol_mm': 2.0, 'max_step_xy': 30.0,
             'max_step_z': 40.0, 'max_total_descent_mm': 400.0, 'max_iterations': 40,
             'dry_run': True, 'calibrate': False, 'calib_step_mm': 15.0,
             'phase2': False, 'gripper_offset_x_mm': 0.0, 'gripper_offset_y_mm': 0.0}
        for k, v in p.items():
            self.declare_parameter(k, v)
        self.P = {k: self.get_parameter(k).value for k in p}
        from dobot_msgs_v4.srv import EnableRobot, RelMovLTool, Stop
        self.EnableRobot, self.RelMovLTool, self.Stop = EnableRobot, RelMovLTool, Stop
        self.en = self.create_client(EnableRobot, SRV + 'EnableRobot')
        self.rel = self.create_client(RelMovLTool, SRV + 'RelMovLTool')
        self.stop = self.create_client(Stop, SRV + 'Stop')
        self.det, self.det_time, self.size = None, 0.0, (640, 480)
        self.mode = None
        self.create_subscription(String, '/qr_detections', self.on_det, 10)
        self.create_subscription(String, '/dobot_bringup_ros2/msg/FeedInfo', self.on_feed, 10)

    # ---------- inputs ----------
    def on_det(self, msg):
        d = json.loads(msg.data)
        self.size = (d['width'], d['height'])
        tray = [x for x in d['detections'] if x['data'] == self.P['target']]
        self.det = tray[0] if tray else None
        self.det_time = time.time()

    def on_feed(self, msg):
        try:
            self.mode = json.loads(msg.data).get('robot_mode')
        except ValueError:
            pass

    def spin_for(self, seconds):
        t0 = time.time()
        while time.time() - t0 < seconds:
            rclpy.spin_once(self, timeout_sec=0.02)

    def fresh_detection(self, after, timeout=3.0):
        """Wait for a camera result taken after `after`; retry until the QR is seen."""
        t0 = time.time()
        while time.time() - t0 < timeout:
            rclpy.spin_once(self, timeout_sec=0.05)
            if self.det_time > after and self.det is not None:
                return self.det
        return None

    # ---------- robot ----------
    def call(self, cli, req):
        if not cli.wait_for_service(timeout_sec=5.0):
            raise RuntimeError(f'{cli.srv_name} not available (is the bringup running?)')
        f = cli.call_async(req)
        rclpy.spin_until_future_complete(self, f, timeout_sec=10.0)
        return f.result()

    def move_tool(self, x, y, z):
        if self.P['dry_run']:
            self.get_logger().info(f'[dry run] RelMovLTool x={x:+.1f} y={y:+.1f} z={z:+.1f} mm')
            return
        r = self.RelMovLTool.Request()
        r.a, r.b, r.c, r.d, r.e, r.f = float(x), float(y), float(z), 0.0, 0.0, 0.0
        r.param_value = []
        res = self.call(self.rel, r)
        if res is None or res.res != 0:
            raise RuntimeError(f'RelMovLTool refused (res={getattr(res, "res", None)})')
        self.wait_motion()

    def wait_motion(self, timeout=20.0):
        if self.mode is None:              # no FeedInfo: just wait
            self.spin_for(2.0)
            return
        t0 = time.time()
        while time.time() - t0 < 1.0 and self.mode != ROBOT_RUNNING:
            rclpy.spin_once(self, timeout_sec=0.02)     # wait for motion to start
        while time.time() - t0 < timeout and self.mode == ROBOT_RUNNING:
            rclpy.spin_once(self, timeout_sec=0.02)     # wait for it to finish
        self.spin_for(0.4)                              # let the image settle

    # ---------- tasks ----------
    def approach(self):
        P = self.P
        logic = ApproachLogic(
            qr_size_mm=P['qr_size_mm'], hfov_deg=P['hfov_deg'], image_width=self.size[0],
            img_right_axis=P['img_right_axis'], img_down_axis=P['img_down_axis'],
            approach_axis=P['approach_axis'], tol_mm=P['tol_mm'],
            max_step_xy=P['max_step_xy'], max_step_z=P['max_step_z'],
            stop_distance_mm=P['stop_distance_mm'],
            max_total_descent_mm=P['max_total_descent_mm'], max_iterations=P['max_iterations'],
            gripper_offset_x_mm=P['gripper_offset_x_mm'], gripper_offset_y_mm=P['gripper_offset_y_mm'])
        while True:
            det = self.fresh_detection(after=time.time())
            status, move, info = logic.step(det, *self.size)
            self.get_logger().info(f'{status}: {info}')
            if status == 'done':
                break
            if status == 'abort':
                return False
            self.move_tool(*move)
            if P['dry_run']:
                self.get_logger().info('dry run: stopping after one step (set dry_run:=false to move)')
                return True
        if P['phase2']:
            gx, gy, gz = logic.gripper_shift()
            self.get_logger().info('phase 2: moving the gripper over the QR')
            self.move_tool(gx, gy, gz)
        self.get_logger().info('DONE: camera centred over the tray QR')
        return True

    def calibrate(self):
        D = self.P['calib_step_mm']
        shifts = []
        for axis in ('x', 'y'):
            a = self.fresh_detection(after=time.time())
            if a is None:
                raise RuntimeError('QR not visible for calibration')
            mv = {'x': (D, 0, 0), 'y': (0, D, 0)}[axis]
            self.move_tool(*mv)
            b = self.fresh_detection(after=time.time())
            self.move_tool(*[-v for v in mv])
            if b is None:
                raise RuntimeError('QR lost during calibration (use a smaller calib_step_mm)')
            shifts.append((b['cx'] - a['cx'], b['cy'] - a['cy']))
            self.get_logger().info(f'tool +{axis} {D} mm -> QR moved {shifts[-1][0]:+.0f}, {shifts[-1][1]:+.0f} px')
        right, down = axes_from_calibration(*shifts)
        self.get_logger().info(f'RESULT: -p img_right_axis:={right} -p img_down_axis:={down}')


def main():
    rclpy.init()
    node = TrayApproach()
    try:
        node.spin_for(1.0)
        if not node.P['dry_run']:
            node.call(node.en, node.EnableRobot.Request())
        if node.P['calibrate']:
            node.calibrate()
        else:
            node.approach()
    except KeyboardInterrupt:
        node.get_logger().warn('Ctrl+C: stopping the robot')
        if not node.P['dry_run']:
            node.call(node.stop, node.Stop.Request())
    except RuntimeError as e:
        node.get_logger().error(str(e))
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
