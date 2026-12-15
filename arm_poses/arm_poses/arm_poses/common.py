import math, os, time, yaml
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from ament_index_python.packages import get_package_share_directory

USER_FILE = os.path.expanduser('~/arm_poses.yaml')   # poses you save yourself


def load_poses():
    poses = {}
    pkg = os.path.join(get_package_share_directory('arm_poses'), 'config', 'poses.yaml')
    for f in (pkg, USER_FILE):
        if os.path.exists(f):
            poses.update(yaml.safe_load(open(f)) or {})
    return poses


class Arm(Node):
    def __init__(self, name='arm_poses'):
        super().__init__(name)
        from dobot_msgs_v4.srv import EnableRobot, MovJ
        self.EnableRobot, self.MovJ = EnableRobot, MovJ
        self.q = None
        self.create_subscription(JointState, '/joint_states', self._js, 10)
        self.en = self.create_client(EnableRobot, '/dobot_bringup_ros2/srv/EnableRobot')
        self.mj = self.create_client(MovJ, '/dobot_bringup_ros2/srv/MovJ')

    def _js(self, m):
        self.q = m.position[:6]

    def call(self, cli, req):
        if not cli.wait_for_service(timeout_sec=5.0):
            raise RuntimeError(f'{cli.srv_name} not available (is the bringup running?)')
        f = cli.call_async(req)
        rclpy.spin_until_future_complete(self, f, timeout_sec=10.0)
        return f.result()

    def enable(self):
        self.call(self.en, self.EnableRobot.Request())
        time.sleep(1.0)

    def go(self, name, j, tol=0.5, timeout=30.0):
        if all(abs(x) < 1e-6 for x in j):
            raise RuntimeError(f'pose "{name}" is all zeros: fill it in config/poses.yaml first')
        r = self.MovJ.Request()
        r.mode = True
        r.a, r.b, r.c, r.d, r.e, r.f = [float(x) for x in j]
        r.param_value = []
        self.call(self.mj, r)
        print(f'-> {name} {j}', flush=True)
        t0 = time.time()
        while time.time() - t0 < timeout:
            rclpy.spin_once(self, timeout_sec=0.05)
            if self.q and all(abs(((math.degrees(a) - b + 180) % 360) - 180) < tol
                              for a, b in zip(self.q, j)):
                return True
        print(f'   timeout reaching {name}', flush=True)
        return False
