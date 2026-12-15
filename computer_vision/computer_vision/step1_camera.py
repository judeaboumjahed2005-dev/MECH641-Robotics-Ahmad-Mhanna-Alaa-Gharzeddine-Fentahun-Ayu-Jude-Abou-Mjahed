"""
LESSON 1 - STEP 1: Open the camera and look at pixel values.

Run:   python3 step1_camera.py
Quit:  press q in the video window

What you learn:
  - An image is a grid of pixels (a NumPy array).
  - Each pixel is 3 numbers: Blue, Green, Red (OpenCV uses BGR order, not RGB).
"""
import cv2   # OpenCV: the computer-vision library

# 0 = the first camera on your computer. If you see "Cannot open camera", try 1 or 2.
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Cannot open camera. Try changing 0 to 1 in VideoCapture(0).")
    exit()

while True:
    ok, frame = cap.read()          # grab one picture; frame is the image array
    if not ok:
        print("Could not read a frame.")
        break

    height, width = frame.shape[:2]  # e.g. 480 rows, 640 columns
    cx, cy = width // 2, height // 2  # the centre pixel

    # Read the 3 numbers of the centre pixel. Note: frame[row, column] = frame[y, x]
    b, g, r = frame[cy, cx]

    # Draw a small circle on the centre pixel and write its values on the image
    cv2.circle(frame, (cx, cy), 6, (255, 255, 255), 2)
    text = f"B={b} G={g} R={r}   size={width}x{height}"
    cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    cv2.imshow("camera", frame)      # show the picture in a window

    # waitKey(1) waits 1 ms for a key press. Needed for the window to refresh.
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
