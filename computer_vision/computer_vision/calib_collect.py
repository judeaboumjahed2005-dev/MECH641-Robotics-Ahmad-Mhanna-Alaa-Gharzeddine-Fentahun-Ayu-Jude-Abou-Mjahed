"""
CALIBRATION: find the homography that converts camera pixels into robot X, Y (mm).

Run:   python3 calib_collect.py
Needs: the camera only (no ROS). Robot positions are typed in by hand.

TWO PHASES
  Phase 1 - CLICK (arm at the LOOK POSE, it must not move during this phase)
      Click the centre of every tape mark, in any order. They get numbers 0, 1, 2 ...
      Keys: u = undo last click,  d = done (go to phase 2),  q = quit without saving
  Phase 2 - TOUCH (in the terminal)
      For each numbered mark, move the fingertip onto it (drag mode), read the pose
      with GetPose(), and type the X and Y it reports. Type s to skip a mark.
  The script then computes the homography, prints the error of every mark in mm,
  and saves calib.json (+ calib_marks.jpg showing the numbered marks).
"""
import json
import cv2
import numpy as np

CAMERA_INDEX = 0
CALIB_FILE = "calib.json"

clicks = []   # pixel positions of the marks, in click order


def on_click(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        clicks.append((x, y))
        print(f"mark {len(clicks) - 1}: pixel ({x}, {y})")


def draw_marks(img):
    for i, (u, v) in enumerate(clicks):
        cv2.drawMarker(img, (u, v), (0, 255, 0), cv2.MARKER_CROSS, 18, 2)
        cv2.putText(img, str(i), (u + 8, v - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)


# ---------------- Phase 1: click the marks ----------------
cap = cv2.VideoCapture(CAMERA_INDEX)
if not cap.isOpened():
    print("Cannot open camera. Check CAMERA_INDEX.")
    exit()
cv2.namedWindow("calibration")
cv2.setMouseCallback("calibration", on_click)
print("PHASE 1: click the centre of every mark. d = done, u = undo, q = quit")

last_frame = None
while True:
    ok, frame = cap.read()
    if not ok:
        break
    last_frame = frame.copy()
    draw_marks(frame)
    cv2.putText(frame, f"marks: {len(clicks)}   click=add  u=undo  d=done  q=quit",
                (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    cv2.imshow("calibration", frame)
    key = cv2.waitKey(1) & 0xFF
    if key == ord('u') and clicks:
        print(f"removed mark {len(clicks) - 1}")
        clicks.pop()
    elif key == ord('d'):
        break
    elif key == ord('q'):
        cap.release()
        cv2.destroyAllWindows()
        exit()

cap.release()
cv2.destroyAllWindows()
if len(clicks) < 4:
    print("Need at least 4 marks (6-9 recommended).")
    exit()

# Save a picture of the numbered marks so you know which number is which mark
snapshot = last_frame.copy()
draw_marks(snapshot)
cv2.imwrite("calib_marks.jpg", snapshot)
print("\nSaved calib_marks.jpg (open it to see which number is which mark).")

# ---------------- Phase 2: type the robot positions ----------------
print("\nPHASE 2: move the fingertip onto each mark, run GetPose(), type its X and Y.")
pixels, robot = [], []
for i, (u, v) in enumerate(clicks):
    while True:
        text = input(f"mark {i}: robot X Y (mm), e.g. 512.3 -84.0   (s = skip): ").strip()
        if text.lower() == "s":
            break
        try:
            X, Y = [float(t) for t in text.replace(",", " ").split()[:2]]
        except ValueError:
            print("  type two numbers separated by a space")
            continue
        pixels.append([u, v])
        robot.append([X, Y])
        with open("calib_points.json", "w") as f:            # saved after every mark
            json.dump({"pixels": pixels, "robot": robot}, f, indent=2)
        break

if len(pixels) < 4:
    print("Need at least 4 measured marks.")
    exit()

# ---------------- Compute the homography ----------------
px = np.array(pixels, dtype=np.float64)
rb = np.array(robot, dtype=np.float64)
H, _ = cv2.findHomography(px, rb, 0)      # least squares over all points
pred = cv2.perspectiveTransform(px.reshape(-1, 1, 2), H).reshape(-1, 2)
errors = np.linalg.norm(pred - rb, axis=1)

print("\n  #   pixel          robot (mm)            predicted (mm)         error")
for i, (p, r, q, e) in enumerate(zip(px, rb, pred, errors)):
    flag = "   <-- check this one" if e > 5 else ""
    print(f"{i:3d}  ({p[0]:4.0f},{p[1]:4.0f})   ({r[0]:8.1f},{r[1]:8.1f})   "
          f"({q[0]:8.1f},{q[1]:8.1f})   {e:5.1f} mm{flag}")
rms = float(np.sqrt(np.mean(errors ** 2)))
print(f"\nRMS error: {rms:.1f} mm   (under ~3 mm is good for grasping)")

with open(CALIB_FILE, "w") as f:
    json.dump({"H": H.tolist(), "rms_mm": rms, "n_points": len(pixels),
               "note": "valid ONLY from the look pose used during calibration"}, f, indent=2)
print(f"Saved {CALIB_FILE}")
