"""
LESSON 2 - STEP 3: Collect photos for training YOLO.

Run:   python3 step3_capture_photos.py
Keys:  SPACE = save a photo,  q = quit

Photos are saved in a folder called "dataset_raw" next to this script.

Tips for a GOOD dataset (this matters more than anything else):
  - Camera looking DOWN at the table, like on the robot.
  - Move the snacks between every photo: new positions AND new rotations.
  - Mix them: 1 snack, 2 snacks, all snacks, some touching each other.
  - Change the light a bit (lamp on/off, curtain open/closed).
  - Include a few photos with NO snacks (empty table) - teaches "nothing here".
"""
import os
import time
import cv2

CAMERA_INDEX = 2            # <-- your Logitech's number
SAVE_FOLDER = "dataset_raw"

os.makedirs(SAVE_FOLDER, exist_ok=True)   # create the folder if it doesn't exist

cap = cv2.VideoCapture(CAMERA_INDEX)
if not cap.isOpened():
    print("Cannot open camera. Check CAMERA_INDEX.")
    exit()

# Count photos already in the folder, so we continue numbering after a restart
count = len([f for f in os.listdir(SAVE_FOLDER) if f.endswith(".jpg")])
flash_until = 0   # used to flash a "SAVED" message for a moment

while True:
    ok, frame = cap.read()
    if not ok:
        break

    # Show a copy with text on it, but SAVE the clean frame (no text in training photos!)
    display = frame.copy()
    cv2.putText(display, f"photos: {count}   SPACE = save   q = quit",
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    if time.time() < flash_until:
        cv2.putText(display, "SAVED", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)

    cv2.imshow("capture", display)
    key = cv2.waitKey(1) & 0xFF

    if key == ord(' '):
        filename = os.path.join(SAVE_FOLDER, f"img_{count:04d}.jpg")   # img_0000.jpg, img_0001.jpg ...
        cv2.imwrite(filename, frame)
        os.sync()   # force Linux to write the photo to the disk NOW (survives a crash)
        print(f"saved {filename}")
        count += 1
        flash_until = time.time() + 0.4
    elif key == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
print(f"Done. {count} photos in '{SAVE_FOLDER}'.")
