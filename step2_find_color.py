"""
LESSON 1 - STEP 2: Find an object by its colour, then get its centre and angle.

Run:   python3 step2_find_color.py
Keys:  q = quit,  p = print the current slider values (save them for each snack!)

The pipeline (this is the core idea of classical vision):
  1. Convert BGR -> HSV          (separate "which colour" from "how bright")
  2. Threshold                   (keep only pixels inside a colour range -> black/white mask)
  3. Clean the mask              (remove small noise specks)
  4. Find contours               (outlines of the white blobs)
  5. Take the biggest blob       (assume it is our snack)
  6. Fit a rotated rectangle     (gives centre x, y and angle -> what the robot needs)
"""
import cv2
import numpy as np

CAMERA_INDEX = 2   # <-- your Logitech's number (0 is usually the laptop camera)
cap = cv2.VideoCapture(CAMERA_INDEX)
if not cap.isOpened():
    print("Cannot open camera.")
    exit()

# ---- Sliders so you can tune the colour range live ------------------------
# In OpenCV's HSV: Hue 0-179 (the colour), Saturation 0-255 (how vivid),
# Value 0-255 (how bright).
def nothing(_):
    pass

cv2.namedWindow("sliders")
cv2.createTrackbar("H min", "sliders", 0, 179, nothing)
cv2.createTrackbar("H max", "sliders", 179, 179, nothing)
cv2.createTrackbar("S min", "sliders", 80, 255, nothing)   # ignore greyish pixels
cv2.createTrackbar("S max", "sliders", 255, 255, nothing)
cv2.createTrackbar("V min", "sliders", 50, 255, nothing)   # ignore very dark pixels
cv2.createTrackbar("V max", "sliders", 255, 255, nothing)  # lower this to find DARK things (black)

MIN_AREA = 800  # blobs smaller than this many pixels are treated as noise

# ---- Saved settings for each snack: press 1 or 2 to load them -------------
# Format: (H min, H max, S min, S max, V min, V max)
# Edit these numbers if you retune a snack.
PRESETS = {
    ord('1'): ("KitKat", (0, 14, 150, 255, 50, 255)),
    ord('2'): ("Mars",   (0, 179, 0, 255, 0, 60)),
}
SLIDER_NAMES = ["H min", "H max", "S min", "S max", "V min", "V max"]
current_name = "custom"   # shown on screen so you know which preset is active

# ---- Click on the camera image to print that pixel's HSV values -----------
# This lets you MEASURE a snack's colour instead of guessing slider values.
latest_hsv = None   # will hold the most recent HSV image

def on_click(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN and latest_hsv is not None:
        h, s, v = latest_hsv[y, x]
        print(f"clicked (x={x}, y={y})  ->  H={h}  S={s}  V={v}")

cv2.namedWindow("camera")
cv2.setMouseCallback("camera", on_click)

while True:
    ok, frame = cap.read()
    if not ok:
        break

    # 1. BGR -> HSV
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    latest_hsv = hsv   # remember it so on_click can read it

    # 2. Threshold: pixels inside [lower, upper] become white (255), others black (0)
    h_min = cv2.getTrackbarPos("H min", "sliders")
    h_max = cv2.getTrackbarPos("H max", "sliders")
    s_min = cv2.getTrackbarPos("S min", "sliders")
    s_max = cv2.getTrackbarPos("S max", "sliders")
    v_min = cv2.getTrackbarPos("V min", "sliders")
    v_max = cv2.getTrackbarPos("V max", "sliders")
    lower = np.array([h_min, s_min, v_min])
    upper = np.array([h_max, s_max, v_max])
    mask = cv2.inRange(hsv, lower, upper)

    # 3. Clean: "open" removes small white specks, "close" fills small holes
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    # 4. Contours = list of outlines of each white blob
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if contours:
        # 5. Biggest blob
        biggest = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(biggest)

        if area > MIN_AREA:
            # 6. Rotated rectangle: ((centre_x, centre_y), (w, h), angle)
            rect = cv2.minAreaRect(biggest)
            (cx, cy), (w, h), angle = rect

            # OpenCV's angle refers to one side of the box. We want the angle of
            # the LONG side, from 0 to 180 degrees, so it's the same for any bar.
            if w < h:
                angle = angle + 90
            angle = angle % 180

            # Draw the rectangle and centre on the picture
            corners = np.int32(cv2.boxPoints(rect))
            cv2.drawContours(frame, [corners], 0, (0, 255, 0), 2)
            cv2.circle(frame, (int(cx), int(cy)), 5, (0, 0, 255), -1)
            label = f"{current_name}: x={cx:.0f} y={cy:.0f} angle={angle:.0f} area={area:.0f}"
            cv2.putText(frame, label, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    cv2.imshow("camera", frame)
    cv2.imshow("mask", mask)   # white = pixels that matched your colour range

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    if key in PRESETS:
        # Move every slider to the saved values for this snack
        current_name, values = PRESETS[key]
        for name, value in zip(SLIDER_NAMES, values):
            cv2.setTrackbarPos(name, "sliders", value)
        print(f"loaded preset: {current_name}")
    if key == ord('p'):
        print(f"lower = [{h_min}, {s_min}, {v_min}]   upper = [{h_max}, {s_max}, {v_max}]")

cap.release()
cv2.destroyAllWindows()
