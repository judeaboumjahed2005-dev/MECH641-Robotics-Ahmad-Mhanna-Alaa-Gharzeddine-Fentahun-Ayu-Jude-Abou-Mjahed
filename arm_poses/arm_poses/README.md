# arm_poses - saved Dobot CR10 poses

Poses (degrees, J1..J6) are in config/poses.yaml:
- initial: arm above the table (camera scan pose)
- tray_above: above the tray

## Install
cd ~/ros2_ws/src && tar xzf ~/arm_poses.tar.gz
cd ~/ros2_ws && colcon build --packages-select arm_poses && source install/setup.bash

## Use (robot in TCP mode, bringup running, low speed, hand near E-stop)
ros2 launch dobot_bringup_v4 dobot_bringup_ros2.launch.py   # terminal 1
ros2 run arm_poses go_pose --list                            # show poses
ros2 run arm_poses go_pose initial                           # move to a pose
ros2 run arm_poses go_pose tray_above
ros2 run arm_poses demo                                      # initial -> tray_above -> initial
ros2 run arm_poses save_pose my_pose                         # save current joints to ~/arm_poses.yaml

Poses saved with save_pose (in ~/arm_poses.yaml) override the package ones with the same name.
