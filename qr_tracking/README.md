# qr_tracking

ROS 2 (Humble) package for the snack-bar robot (Dobot CR10 + wrist camera).
It finds the QR code on the tray and moves the arm so the camera is centred
above it and close to it.

## Programs
| Command | What it does |
|---|---|
| `qr_detector` | Reads `/image_raw`, publishes every QR found on `/qr_detections` (JSON: text, centre, size in px) |
| `tray_center` | Prints how far (mm) the camera is from the tray QR. Never moves the robot |
| `tray_approach` | Phase 1: centres the camera on the tray QR and moves towards it until `stop_distance_mm`. Phase 2 (optional): shifts by the camera-to-gripper offset |
| `image_pub` | Publishes a photo on `/image_raw`, to test without a camera |

## Build
```bash
cd ~/ros2_ws/src && git clone <this repo> qr_tracking
cd ~/ros2_ws && colcon build --packages-select qr_tracking && source install/setup.bash
```

## Marker
Print `tray_qr_marker_cropped.pdf` at 100 % (black square = 60 mm) and stick it flat on the tray.

## Run on the robot
Robot in TCP mode, low speed, hand near the E-stop, arm at `tray_above` with the QR in view.
```bash
ros2 launch dobot_bringup_v4 dobot_bringup_ros2.launch.py   # terminal 1
ros2 run v4l2_camera v4l2_camera_node                         # terminal 2 (camera)
ros2 run qr_tracking qr_detector                              # terminal 3
```
1. Find which way the camera image points (once, after mounting the camera):
   ```bash
   ros2 run qr_tracking tray_approach --ros-args -p calibrate:=true -p dry_run:=false
   ```
   It moves 15 mm along tool X and Y (and back) and prints
   `RESULT: -p img_right_axis:=.. -p img_down_axis:=..`.
2. Dry run (prints the first move, does not move):
   ```bash
   ros2 run qr_tracking tray_approach --ros-args -p img_right_axis:=+y -p img_down_axis:=+x
   ```
3. Real run:
   ```bash
   ros2 run qr_tracking tray_approach --ros-args -p img_right_axis:=+y -p img_down_axis:=+x -p dry_run:=false
   ```

### Main parameters
| Parameter | Default | Meaning |
|---|---|---|
| `dry_run` | `true` | `true` = print one move, never move the robot |
| `img_right_axis`, `img_down_axis` | `+x`, `+y` | Tool axis that moves the camera image right / down (from calibration) |
| `approach_axis` | `+z` | Tool axis pointing towards the tray |
| `stop_distance_mm` | `120` | Stop when the camera is this far from the QR |
| `qr_size_mm` | `60` | Printed size of the black square |
| `hfov_deg` | `60` | Camera horizontal field of view (first guess; corrected automatically while descending) |
| `max_step_xy`, `max_step_z` | `30`, `40` | Largest single move (mm) |
| `max_total_descent_mm` | `400` | Safety limit on the total approach |
| `phase2`, `gripper_offset_x_mm`, `gripper_offset_y_mm` | `false`, `0`, `0` | Phase 2: gripper position relative to the camera lens, in image directions (x right, y down) |

### Safety
- Moves are small steps (`RelMovLTool`, tool frame), each followed by a new camera check.
- Stops if the QR is lost, if the error grows (wrong axis parameters), after 40 steps, or after 400 mm of descent.
- Ctrl+C sends `Stop` to the robot.

## Offline test (no ROS, no robot)
```bash
python3 test/sim_approach.py 0 66
```
A simulated camera (wrong field of view, 3 deg tilt, image noise) above the QR. It should finish
with `done` about 120 mm from the QR and within ~1.5 mm of centre.
