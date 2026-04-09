import cv2
import mediapipe as mp
import pyautogui
import time
import numpy as np
import keyboard

pyautogui.FAILSAFE = False

# MediaPipe Tasks
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# Webcam
cap = cv2.VideoCapture(0)

# Model
base_options = python.BaseOptions(model_asset_path="hand_landmarker.task")
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1
)
hand_landmarker = vision.HandLandmarker.create_from_options(options)

# Screen
screen_width, screen_height = pyautogui.size()

# Smooth movement
prev_x, prev_y = 0, 0
smoothening = 5

# Click control
last_click_time = 0
click_delay = 0.4
clicking = False

# Drag control
dragging = False
pinch_start_time = None
drag_delay = 0.3

# Volume control
last_volume_time = 0
volume_delay = 0.2

# FPS
prev_time = 0

# Hand connections (for drawing)
connections = [
    (0,1),(1,2),(2,3),(3,4),
    (0,5),(5,6),(6,7),(7,8),
    (5,9),(9,10),(10,11),(11,12),
    (9,13),(13,14),(14,15),(15,16),
    (13,17),(17,18),(18,19),(19,20),
    (0,17)
]

# Finger detection
def fingers_up(hand):
    fingers = []
    fingers.append(1 if hand[4].x > hand[3].x else 0)
    tips = [8, 12, 16, 20]
    for tip in tips:
        fingers.append(1 if hand[tip].y < hand[tip - 2].y else 0)
    return fingers


while True:
    success, frame = cap.read()
    if not success:
        continue

    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape

    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

    timestamp = int(time.time() * 1000)
    result = hand_landmarker.detect_for_video(mp_image, timestamp)

    gesture_text = "None"

    if result.hand_landmarks:
        for hand in result.hand_landmarks:

            # ================= DRAW HAND =================
            for connection in connections:
                x1 = int(hand[connection[0]].x * w)
                y1 = int(hand[connection[0]].y * h)
                x2 = int(hand[connection[1]].x * w)
                y2 = int(hand[connection[1]].y * h)
                cv2.line(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)

            for lm in hand:
                x = int(lm.x * w)
                y = int(lm.y * h)
                cv2.circle(frame, (x, y), 5, (0, 255, 0), -1)

            # ================= LOGIC =================
            fingers = fingers_up(hand)

            thumb = hand[4]
            index_tip = hand[8]
            middle_tip = hand[12]

            index_x = index_tip.x * screen_width
            index_y = index_tip.y * screen_height

            thumb_x, thumb_y = thumb.x * screen_width, thumb.y * screen_height
            middle_x, middle_y = middle_tip.x * screen_width, middle_tip.y * screen_height

            # Smooth cursor
            curr_x = prev_x + (index_x - prev_x) / smoothening
            curr_y = prev_y + (index_y - prev_y) / smoothening

            pyautogui.moveTo(curr_x, curr_y, _pause=False)
            prev_x, prev_y = curr_x, curr_y

            current_time = time.time()

            # Distances
            dist_thumb_index = np.hypot(thumb_x - index_x, thumb_y - index_y)
            dist_thumb_middle = np.hypot(thumb_x - middle_x, thumb_y - middle_y)

            # ===== VOLUME =====
            if fingers == [1,1,0,0,0]:
                if current_time - last_volume_time > volume_delay:
                    if dist_thumb_index > 120:
                        keyboard.press_and_release("volume up")
                        gesture_text = "Volume Up"
                        last_volume_time = current_time
                    elif dist_thumb_index < 50:
                        keyboard.press_and_release("volume down")
                        gesture_text = "Volume Down"
                        last_volume_time = current_time

            # ===== DRAG =====
            elif dist_thumb_index < 25:
                if pinch_start_time is None:
                    pinch_start_time = current_time
                elif current_time - pinch_start_time > drag_delay:
                    if not dragging:
                        pyautogui.mouseDown()
                        dragging = True
                        gesture_text = "Dragging"

            else:
                pinch_start_time = None
                if dragging:
                    pyautogui.mouseUp()
                    dragging = False
                    gesture_text = "Drop"

                # ===== LEFT CLICK =====
                if fingers == [0,1,0,0,0] and dist_thumb_index < 30:
                    if not clicking and current_time - last_click_time > click_delay:
                        pyautogui.click()
                        clicking = True
                        last_click_time = current_time
                        gesture_text = "Left Click"
                else:
                    clicking = False

                # ===== RIGHT CLICK =====
                if fingers == [0,1,1,0,0] and dist_thumb_middle < 30:
                    if current_time - last_click_time > click_delay:
                        pyautogui.rightClick()
                        last_click_time = current_time
                        gesture_text = "Right Click"

                # ===== SCROLL =====
                if fingers == [0,1,1,0,0]:
                    gesture_text = "Scroll"
                    if index_tip.y < hand[6].y:
                        pyautogui.scroll(300)
                    else:
                        pyautogui.scroll(-300)

    # FPS
    curr_time = time.time()
    fps = 1 / (curr_time - prev_time) if prev_time != 0 else 0
    prev_time = curr_time

    cv2.putText(frame, f'FPS: {int(fps)}', (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    cv2.putText(frame, f'Mode: {gesture_text}', (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)

    cv2.imshow("AI Virtual Mouse PRO", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()