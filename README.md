# AI Virtual Mouse PRO 🖐️🖱️

A computer vision-based virtual mouse system that allows you to control your PC using hand gestures via webcam.

---

## 🚀 Features

### 🖱️ Cursor Movement

* Move your **index finger** to control mouse cursor.

### 👌 Left Click

* Gesture: **Thumb + Index finger touch**
* Action: Left mouse click

### ✌️ Right Click

* Gesture: **Thumb + Middle finger touch**
* Action: Right mouse click

### ✊ Drag & Drop

* Gesture: **Closed fist**
* Action: Drag (mouse hold)
* Release hand → Drop

### 👍 Volume Control

* 👍 Thumb Up → Volume Increase
* 👎 Thumb Down → Volume Decrease

---

## 🧠 Tech Stack

* Python
* OpenCV
* MediaPipe (Hand Landmarker)
* PyAutoGUI
* NumPy
* Keyboard

---

## 📦 Installation

```bash
pip install opencv-python mediapipe pyautogui numpy keyboard
```

---

## 📁 Required File

Download MediaPipe model:

```
hand_landmarker.task
```

Place it in the same directory as your Python file.

---

## ▶️ Run the Project

```bash
python main.py
```

---

## ⚙️ Controls

| Gesture           | Action      |
| ----------------- | ----------- |
| Index Finger Move | Cursor      |
| 👌                | Left Click  |
| Thumb + Middle    | Right Click |
| ✊                 | Drag        |
| ✋                 | Drop        |
| 👍                | Volume Up   |
| 👎                | Volume Down |

---

## ⚠️ Notes

* Works best in good lighting
* Keep hand clearly visible to camera
* Avoid cluttered background
* Webcam required

---

## 🔥 Future Improvements

* Gesture customization
* Multi-hand support
* Gesture-based keyboard
* AI gesture learning

---

## 👨‍💻 Author

Sachit Kapoor

---

Enjoy controlling your PC with just your hand! 🚀
