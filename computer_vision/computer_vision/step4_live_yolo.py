"""
LESSON 2 - STEP 4: Run your trained YOLO model live on the Logitech camera.

Run:   python3 step4_live_yolo.py        (with best.pt in the same folder)
Keys:  q = quit,  p = print the current detections in the terminal

What it does for every frame (the "hybrid" approach):
  1. YOLO finds each snack: its class (kitkat, mars, twix, poppins), a confidence
     score, and a straight box around it.                          -> YELLOW box
  2. Inside each box, classical vision finds the exact outline of the snack and
     fits a rotated rectangle -> exact centre and ANGLE for the gripper. -> GREEN box
     (Same idea as lesson 1, but instead of a fixed colour range, it separates
     "snack" from "table" automatically, so it works for every snack.)
"""
import json
import cv2
import numpy as np
from ultralytics import YOLO

CAMERA_INDEX = 0        # <-- your Logitech's number
MODEL_PATH = "best.pt"  # <-- the model you downloaded from Colab
CONFIDENCE = 0.5        # ignore detections YOLO is less than 50% sure about
PAD = 8                 # grow each YOLO box by a few pixels so its edges are table, not snack


def refine_inside_box(frame, x1, y1, x2, y2):
    """Find the snack's exact centre and angle inside one YOLO box.

    Idea: the pixels along the edge of the (padded) box are mostly TABLE.
    So we measure the table colour there, and mark every pixel that looks
    clearly different from it as SNACK. Then: biggest blob -> rotated rectangle.
    Returns (centre_x, centre_y, angle_deg, corner_points) or None.
    """
    h_img, w_img = frame.shape[:2]
    # Grow the box a little, but stay inside the image
    x1, y1 = max(0, x1 - PAD), max(0, y1 - PAD)
    x2, y2 = min(w_img, x2 + PAD), min(h_img, y2 + PAD)
    roi = frame[y1:y2, x1:x2]               # roi = "region of interest" = the cropped box
    if roi.shape[0] < 10 or roi.shape[1] < 10:
        return None

    # LAB colour space: like HSV, it separates brightness (L) from colour (A, B),
    # and distances in LAB roughly match how different two colours LOOK to us.
    lab = cv2.cvtColor(roi, cv2.COLOR_BGR2LAB).astype(np.float32)

    # Table colour = median colour of the pixels on the box border
    border = np.concatenate([lab[0, :], lab[-1, :], lab[:, 0], lab[:, -1]])
    table_colour = np.median(border, axis=0)

    # How different is each pixel from the table colour?
    difference = np.linalg.norm(lab - table_colour, axis=2)
    difference = cv2.normalize(difference, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)

    # Otsu's method picks the threshold automatically: it finds the value that best
    # splits the pixels into two groups ("similar to table" vs "different").
    _, mask = cv2.threshold(difference, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # Same cleaning as lesson 1: close = fill holes (logo letters), open = remove specks
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    biggest = max(contours, key=cv2.contourArea)
    # Sanity check: the snack should fill a good part of its own box
    if cv2.contourArea(biggest) < 0.2 * roi.shape[0] * roi.shape[1]:
        return None

    rect = cv2.minAreaRect(biggest)
    (cx, cy), (w, h), angle = rect
    if w < h:                 # make the angle describe the LONG side (as in lesson 1)
        angle += 90
    angle %= 180

    corners = cv2.boxPoints(rect) + np.array([x1, y1])   # shift back to full-image pixels
    return cx + x1, cy + y1, angle, np.int32(corners)


model = YOLO(MODEL_PATH)
print("Classes the model knows:", model.names)

# Region of interest (made with roi_select.py): ignore detections outside it,
# e.g. the gripper fingers at the image edges. If roi.json doesn't exist, use the whole image.
try:
    with open("roi.json") as f:
        ROI = np.array(json.load(f)["polygon"], np.int32)
    print("Using region of interest from roi.json")
except FileNotFoundError:
    ROI = None
    print("No roi.json - using the whole image")

cap = cv2.VideoCapture(CAMERA_INDEX)
if not cap.isOpened():
    print("Cannot open camera. Check CAMERA_INDEX.")
    exit()

while True:
    ok, frame = cap.read()
    if not ok:
        break

    # Run YOLO on this frame. [0] = results for the first (only) image.
    result = model.predict(frame, conf=CONFIDENCE, imgsz=640, verbose=False)[0]

    detections = []   # list of (name, confidence, x, y, angle) for this frame
    counts = {}       # e.g. {"kitkat": 1, "twix": 2}

    for box in result.boxes:
        name = model.names[int(box.cls)]
        conf = float(box.conf)
        x1, y1, x2, y2 = map(int, box.xyxy[0])      # straight box corners in pixels
        # Skip detections whose centre is outside the region of interest
        if ROI is not None and cv2.pointPolygonTest(ROI, ((x1 + x2) / 2, (y1 + y2) / 2), False) < 0:
            continue
        counts[name] = counts.get(name, 0) + 1

        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 255), 1)   # yellow = YOLO box

        refined = refine_inside_box(frame, x1, y1, x2, y2)
        if refined is not None:
            cx, cy, angle, corners = refined
            cv2.drawContours(frame, [corners], 0, (0, 255, 0), 2)     # green = exact outline
            label = f"{name} {conf:.2f} ang={angle:.0f}"
        else:
            # Fallback: use the YOLO box centre, no reliable angle
            cx, cy, angle = (x1 + x2) / 2, (y1 + y2) / 2, None
            label = f"{name} {conf:.2f} (no angle)"

        cv2.circle(frame, (int(cx), int(cy)), 5, (0, 0, 255), -1)       # red = grasp point
        cv2.putText(frame, label, (x1, max(15, y1 - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        detections.append((name, conf, cx, cy, angle))

    if ROI is not None:
        cv2.polylines(frame, [ROI], True, (255, 0, 255), 1)   # magenta = region of interest

    # Summary line at the top, e.g. "kitkat:1  twix:2"
    summary = "  ".join(f"{k}:{v}" for k, v in sorted(counts.items())) or "nothing detected"
    cv2.putText(frame, summary, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    cv2.imshow("YOLO snacks", frame)
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    if key == ord('p'):
        for name, conf, cx, cy, angle in detections:
            angle_txt = f"{angle:.0f} deg" if angle is not None else "unknown"
            print(f"{name:8s} conf={conf:.2f}  x={cx:.0f}  y={cy:.0f}  angle={angle_txt}")
        print("-" * 50)

cap.release()
cv2.destroyAllWindows()
