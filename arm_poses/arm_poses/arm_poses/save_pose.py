"""ros2 run arm_poses save_pose <name>   (saves current joints to ~/arm_poses.yaml)"""
import math, os, sys
import yaml
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from arm_poses.common import USER_FILE


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--ros')]
    if not args:
        print('Usage: ros2 run arm_poses save_pose <name>')
        return
    rclpy.init()
    node = Node('save_pose')
    box = {}
    node.create_subscription(JointState, '/joint_states', lambda m: box.setdefault('m', m), 10)
    for _ in range(50):
        rclpy.spin_once(node, timeout_sec=0.1)
        if 'm' in box:
            break
    if 'm' not in box:
        print('No message on /joint_states. Is the bringup running?')
        return
    deg = [round(math.degrees(p), 3) for p in box['m'].position[:6]]
    poses = (yaml.safe_load(open(USER_FILE)) if os.path.exists(USER_FILE) else {}) or {}
    poses[args[0]] = deg
    yaml.safe_dump(poses, open(USER_FILE, 'w'), default_flow_style=None)
    print(f'Saved "{args[0]}": {deg} -> {USER_FILE}')
    node.destroy_node()
    rclpy.shutdown()
