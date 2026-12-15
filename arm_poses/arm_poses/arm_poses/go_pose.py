"""ros2 run arm_poses go_pose <name>    |   ros2 run arm_poses go_pose --list"""
import sys
import rclpy
from arm_poses.common import Arm, load_poses


def main():
    poses = load_poses()
    args = [a for a in sys.argv[1:] if not a.startswith('--ros')]
    if not args or args[0] == '--list':
        for k, v in poses.items():
            print(f'{k}: {v}')
        return
    name = args[0]
    if name not in poses:
        print(f'No pose "{name}". Saved: {list(poses)}')
        return
    rclpy.init()
    arm = Arm('go_pose')
    try:
        arm.enable()
        arm.go(name, poses[name])
    except RuntimeError as e:
        print('ERROR:', e)
    arm.destroy_node()
    rclpy.shutdown()
