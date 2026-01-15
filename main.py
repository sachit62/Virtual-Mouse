import cv2
import mediapipe as mp
import pyautogui
import time

# MediaPipe Tasks imports
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# Initialize webcam
cap = cv2.VideoCapture(0)

# Load hand model
base_options = python.BaseOptions(model_asset_path="hand_landmarker.task")
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.IMAGE,
    num_hands=1
)

hand_landmarker = vision.HandLandmarker.create_from_options(options)

screen_width, screen_height = pyautogui.size()

dragging = False
pinch_start_time = None

while True:
    success, frame = cap.read()
    if not success:
        continue

    frame = cv2.flip(frame, 1)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
    result = hand_landmarker.detect(mp_image)

    if result.hand_landmarks:
        hand = result.hand_landmarks[0]

        thumb = hand[4]
        index_tip = hand[8]
        middle_tip = hand[12]
        ring_tip = hand[16]
        ring_base = hand[13]
        index_base = hand[5]

        thumb_x, thumb_y = thumb.x * screen_width, thumb.y * screen_height
        index_x, index_y = index_tip.x * screen_width, index_tip.y * screen_height
        middle_x, middle_y = middle_tip.x * screen_width, middle_tip.y * screen_height
        ring_tip_x, ring_tip_y = ring_tip.x * screen_width, ring_tip.y * screen_height
        ring_base_x, ring_base_y = ring_base.x * screen_width, ring_base.y * screen_height
        index_base_x, index_base_y = index_base.x * screen_width, index_base.y * screen_height

        # Move mouse
        pyautogui.moveTo(index_x, index_y, duration=0.01)

        # Left Click
        if abs(thumb_x - index_x) < 40 and abs(thumb_y - index_y) < 40:
            pyautogui.click()
            pyautogui.sleep(0.7)

        # Right Click
        elif abs(thumb_x - middle_x) < 40 and abs(thumb_y - middle_y) < 40:
            pyautogui.rightClick()
            pyautogui.sleep(0.7)

        # Scroll Down
        elif abs(thumb_x - ring_base_x) < 40 and abs(thumb_y - ring_base_y) < 40:
            pyautogui.scroll(-400)
            pyautogui.sleep(0.5)

        # Scroll Up
        elif abs(thumb_x - ring_tip_x) < 40 and abs(thumb_y - ring_tip_y) < 40:
            pyautogui.scroll(400)
            pyautogui.sleep(0.5)

        # Drag
        pinch_distance = max(abs(thumb_x - index_base_x), abs(thumb_y - index_base_y))

        if pinch_distance < 30:
            if pinch_start_time is None:
                pinch_start_time = time.time()
            elif time.time() - pinch_start_time >= 2 and not dragging:
                pyautogui.mouseDown()
                dragging = True
        else:
            pinch_start_time = None
            if dragging:
                pyautogui.mouseUp()
                dragging = False

    cv2.imshow("Virtual Mouse", frame)

    if cv2.waitKey(1) & 0xFF == 27:  # ESC
        break

cap.release()
cv2.destroyAllWindows()
