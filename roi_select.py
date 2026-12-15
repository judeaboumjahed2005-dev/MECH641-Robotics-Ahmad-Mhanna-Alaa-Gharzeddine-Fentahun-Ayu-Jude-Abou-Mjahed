"""
REGION OF INTEREST: mark the part of the image where snacks can be.

The gripper fingers are always in the same place in the image (the camera moves
with the gripper), so we simply tell the detector to ignore everything outside
the table area.

Run (arm at the LOOK POSE):   python3 roi_select.py
  - Click the corners of the area to KEEP (4 or more points, going around it).
    Stay clear of the fingers.
  - s = save to roi.json,  u = undo last point,  r = restart,  q = quit
Then step4 / step5 automatically ignore detections whose centre is outside it.
"""
import json
import cv2
import numpy as np

CAMERA_INDEX = 0
points = []


def on_click(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        points.append([x, y])


cap = cv2.VideoCapture(CAMERA_INDEX)
if not cap.isOpened():
    print("Cannot open camera. Check CAMERA_INDEX.")
    exit()
cv2.namedWindow("roi")
cv2.setMouseCallback("roi", on_click)

while True:
    ok, frame = cap.read()
    if not ok:
        break
    if len(points) >= 2:
        pts = np.array(points, np.int32)
        overlay = frame.copy()
        if len(points) >= 3:
            cv2.fillPoly(overlay, [pts], (0, 255, 0))
            frame = cv2.addWeighted(overlay, 0.25, frame, 0.75, 0)
        cv2.polylines(frame, [pts], len(points) >= 3, (0, 255, 0), 2)
    for p in points:
        cv2.circle(frame, tuple(p), 4, (0, 0, 255), -1)
    cv2.putText(frame, f"points: {len(points)}  click=add  s=save  u=undo  r=restart  q=quit",
                (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
    cv2.imshow("roi", frame)
    key = cv2.waitKey(1) & 0xFF
    if key == ord('u') and points:
        points.pop()
    elif key == ord('r'):
        points.clear()
    elif key == ord('s'):
        if len(points) < 3:
            print("Need at least 3 points.")
            continue
        with open("roi.json", "w") as f:
            json.dump({"polygon": points}, f)
        print(f"Saved roi.json with {len(points)} points.")
        break
    elif key == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
