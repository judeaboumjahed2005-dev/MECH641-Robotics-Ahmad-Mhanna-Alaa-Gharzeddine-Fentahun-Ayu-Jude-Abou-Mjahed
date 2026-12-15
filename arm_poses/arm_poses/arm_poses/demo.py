"""ros2 run arm_poses demo   ->  initial -> tray_above -> initial"""
import rclpy
from arm_poses.common import Arm, load_poses

SEQ = ['initial', 'tray_above', 'initial']


def main():
    poses = load_poses()
    rclpy.init()
    arm = Arm('arm_demo')
    try:
        arm.enable()
        for s in SEQ:
            if not arm.go(s, poses[s]):
                break
    except RuntimeError as e:
        print('ERROR:', e)
    arm.destroy_node()
    rclpy.shutdown()
