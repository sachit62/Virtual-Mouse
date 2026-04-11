import cv2
import mediapipe as mp
import pyautogui
import time
import numpy as np
import keyboard
import sys
import ctypes

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0
screen_width, screen_height = pyautogui.size()

# ================= FAST CURSOR (Windows: avoid pyautogui per-frame cost) =================
if sys.platform == "win32":
    _set_cursor_pos = ctypes.windll.user32.SetCursorPos

    def move_pointer(x: float, y: float) -> None:
        xi = int(max(0, min(round(x), screen_width - 1)))
        yi = int(max(0, min(round(y), screen_height - 1)))
        _set_cursor_pos(xi, yi)
else:
    def move_pointer(x: float, y: float) -> None:
        pyautogui.moveTo(x, y, _pause=False)

# ================= MEDIAPIPE SETUP =================
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
if not cap.isOpened():
    cap = cv2.VideoCapture(0)
# Freshest frame (reduces “sliding behind” feel from buffered camera frames)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

# Smaller input = much faster hand tracking; landmarks stay normalized [0,1]
INFERENCE_MAX_WIDTH = 480

base_options = python.BaseOptions(model_asset_path="hand_landmarker.task")
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1
)
hand_landmarker = vision.HandLandmarker.create_from_options(options)

# ================= SMOOTHING =================
prev_x, prev_y = 0, 0
# Lower = snappier pointer (was 5; felt laggy behind the hand)
smoothening = 3

# ================= TIMERS =================
last_click_time = 0
click_delay = 0.4

last_volume_time = 0
volume_delay = 0.3

dragging = False
pinch_active_prev = False
pinch_start_time = None
# Pinch longer than this = drag; shorter release = left click (tap)
DRAG_HOLD_S = 0.22
MIN_TAP_S = 0.05
PINCH_MAX_DIST = 0.055

# ================= HAND DRAW CONNECTIONS =================
connections = [
    (0,1),(1,2),(2,3),(3,4),
    (0,5),(5,6),(6,7),(7,8),
    (5,9),(9,10),(10,11),(11,12),
    (9,13),(13,14),(14,15),(15,16),
    (13,17),(17,18),(18,19),(19,20),
    (0,17)
]

# ================= DISTANCE FUNCTION =================
def distance(p1, p2):
    return np.hypot(p1.x - p2.x, p1.y - p2.y)

# ================= MAIN LOOP =================
prev_time = 0

while True:
    success, frame = cap.read()
    if not success:
        continue

    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape

    scale = INFERENCE_MAX_WIDTH / w
    if scale < 1.0:
        inf_w = INFERENCE_MAX_WIDTH
        inf_h = max(1, int(round(h * scale)))
        inf_bgr = cv2.resize(frame, (inf_w, inf_h), interpolation=cv2.INTER_AREA)
    else:
        inf_bgr = frame

    rgb_small = cv2.cvtColor(inf_bgr, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_small)

    timestamp_ms = int(time.monotonic() * 1000)
    result = hand_landmarker.detect_for_video(mp_image, timestamp_ms)

    gesture_text = "None"

    if result.hand_landmarks:
        for hand in result.hand_landmarks:

            # ================= DRAW HAND =================
            for connection in connections:
                x1 = int(hand[connection[0]].x * w)
                y1 = int(hand[connection[0]].y * h)
                x2 = int(hand[connection[1]].x * w)
                y2 = int(hand[connection[1]].y * h)
                cv2.line(frame, (x1, y1), (x2, y2), (255, 0, 0), 1)

            for lm in hand:
                x = int(lm.x * w)
                y = int(lm.y * h)
                cv2.circle(frame, (x, y), 4, (0, 255, 0), -1)

            # ================= LANDMARKS =================
            thumb_tip = hand[4]
            index_tip = hand[8]
            middle_tip = hand[12]

            # ================= CURSOR MOVE =================
            index_x = index_tip.x * screen_width
            index_y = index_tip.y * screen_height

            curr_x = prev_x + (index_x - prev_x) / smoothening
            curr_y = prev_y + (index_y - prev_y) / smoothening

            move_pointer(curr_x, curr_y)
            prev_x, prev_y = curr_x, curr_y

            current_time = time.time()

            # ================= DISTANCES =================
            d_thumb_index = distance(thumb_tip, index_tip)
            d_thumb_middle = distance(thumb_tip, middle_tip)

            pinch = d_thumb_index < PINCH_MAX_DIST
            # Thumb–middle pinch while index is farther (avoid stealing left-pinch drag/click)
            right_pinch = (
                d_thumb_middle < 0.045
                and d_thumb_index > 0.06
                and current_time - last_click_time > click_delay
            )

            if right_pinch:
                pyautogui.rightClick()
                gesture_text = "Right Click"
                last_click_time = current_time
            elif pinch:
                if not pinch_active_prev:
                    pinch_start_time = current_time
                held = current_time - pinch_start_time
                if held >= DRAG_HOLD_S and not dragging:
                    pyautogui.mouseDown()
                    dragging = True
                    gesture_text = "Dragging"
                elif dragging:
                    gesture_text = "Dragging"
                else:
                    gesture_text = "Hold to drag"
            else:
                if pinch_active_prev and pinch_start_time is not None:
                    held = current_time - pinch_start_time
                    if dragging:
                        pyautogui.mouseUp()
                        dragging = False
                        gesture_text = "Drop"
                    elif not dragging and held >= MIN_TAP_S and held < DRAG_HOLD_S:
                        if current_time - last_click_time > click_delay:
                            pyautogui.click()
                            gesture_text = "Left Click"
                            last_click_time = current_time
                pinch_start_time = None

            pinch_active_prev = pinch

            # ================= VOLUME =================
            # Thumb Up
            if thumb_tip.y < hand[3].y and thumb_tip.y < index_tip.y:
                if current_time - last_volume_time > volume_delay:
                    keyboard.press_and_release("volume up")
                    gesture_text = "Volume Up 👍"
                    last_volume_time = current_time

            # Thumb Down
            elif thumb_tip.y > hand[3].y and thumb_tip.y > index_tip.y:
                if current_time - last_volume_time > volume_delay:
                    keyboard.press_and_release("volume down")
                    gesture_text = "Volume Down 👎"
                    last_volume_time = current_time

    else:
        if dragging:
            pyautogui.mouseUp()
            dragging = False
        pinch_active_prev = False
        pinch_start_time = None

    # ================= FPS =================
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