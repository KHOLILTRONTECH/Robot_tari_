import cv2
import mediapipe as mp
import math
import serial
import time

# =====================
# SERIAL ESP32
# =====================
ser = serial.Serial("COM4", 115200, timeout=1)
time.sleep(2)

# =====================
# CAMERA
# =====================
cap = cv2.VideoCapture(0)

system_active = False

# =====================
# MEDIAPIPE
# =====================
mp_pose = mp.solutions.pose
pose = mp_pose.Pose()
mp_draw = mp.solutions.drawing_utils

# Tombol
btn_x1, btn_y1 = 480, 20
btn_x2, btn_y2 = 620, 80

last_data = ""


def mouse_click(event, x, y, flags, param):
    global system_active

    if event == cv2.EVENT_LBUTTONDOWN:
        if btn_x1 <= x <= btn_x2 and btn_y1 <= y <= btn_y2:
            system_active = not system_active


def get_angle(a, b, c):
    ang = math.degrees(
        math.atan2(c[1] - b[1], c[0] - b[0]) -
        math.atan2(a[1] - b[1], a[0] - b[0])
    )

    ang = abs(ang)

    if ang > 180:
        ang = 360 - ang

    return ang


cv2.namedWindow("Robot Tari CV")
cv2.setMouseCallback("Robot Tari CV", mouse_click)

while True:
    ret, frame = cap.read()

    if not ret:
        break

    frame = cv2.resize(frame, (640, 480))
    frame = cv2.flip(frame, 1)

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = pose.process(rgb)

    left_on = 0
    right_on = 0
    knee_on = 0
    head = "C"
    head_text = "CENTER"

    if system_active and result.pose_landmarks:

        lm = result.pose_landmarks.landmark
        h, w, _ = frame.shape

        mp_draw.draw_landmarks(
            frame,
            result.pose_landmarks,
            mp_pose.POSE_CONNECTIONS
        )

        # Titik tubuh
        L_sh = (int(lm[11].x * w), int(lm[11].y * h))
        L_el = (int(lm[13].x * w), int(lm[13].y * h))
        L_wr = (int(lm[15].x * w), int(lm[15].y * h))

        R_sh = (int(lm[12].x * w), int(lm[12].y * h))
        R_el = (int(lm[14].x * w), int(lm[14].y * h))
        R_wr = (int(lm[16].x * w), int(lm[16].y * h))

        L_hp = (int(lm[23].x * w), int(lm[23].y * h))
        L_kn = (int(lm[25].x * w), int(lm[25].y * h))
        L_an = (int(lm[27].x * w), int(lm[27].y * h))

        # Sudut
        ang_left = get_angle(L_sh, L_el, L_wr)
        ang_right = get_angle(R_sh, R_el, R_wr)
        ang_knee = get_angle(L_hp, L_kn, L_an)

        if ang_left < 120:
            left_on = 1

        if ang_right < 120:
            right_on = 1

        if ang_knee < 140:
            knee_on = 1

        # indikator bulatan
        c1 = (0, 255, 0) if left_on else (0, 0, 255)
        c2 = (0, 255, 0) if right_on else (0, 0, 255)
        c3 = (0, 255, 0) if knee_on else (0, 0, 255)

        cv2.circle(frame, L_el, 15, c1, -1)
        cv2.circle(frame, R_el, 15, c2, -1)
        cv2.circle(frame, L_kn, 15, c3, -1)

        # kepala
        nose_x = int(lm[0].x * w)
        nose_y = int(lm[0].y * h)
        center_x = (L_sh[0] + R_sh[0]) // 2

        threshold = 40

        if nose_x < center_x - threshold:
            head = "L"
            head_text = "LEFT"
        elif nose_x > center_x + threshold:
            head = "R"
            head_text = "RIGHT"
        else:
            head = "C"
            head_text = "CENTER"

        # indikator kepala: hijau kalau kiri/kanan, merah kalau center
        if head == "C":
            head_color = (0, 0, 255)
        else:
            head_color = (0, 255, 0)

        # bulatan di hidung
        cv2.circle(frame, (nose_x, nose_y), 15, head_color, -1)

        # garis batas kiri-kanan kepala
        cv2.line(frame, (center_x - threshold, 0), (center_x - threshold, h), (255, 255, 0), 2)
        cv2.line(frame, (center_x + threshold, 0), (center_x + threshold, h), (255, 255, 0), 2)

        cv2.putText(frame, f"HEAD: {head_text}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

    # =====================
    # KIRIM SERIAL
    # =====================
    if system_active:
        data = f"{left_on},{right_on},{knee_on},{head}\n"

        if data != last_data:
            ser.write(data.encode())
            print(data.strip())
            last_data = data

    # Tombol
    if system_active:
        color = (0, 0, 255)
        text = "STOP"
    else:
        color = (0, 255, 0)
        text = "START"

    cv2.rectangle(frame, (btn_x1, btn_y1), (btn_x2, btn_y2), color, -1)
    cv2.putText(frame, text, (510, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                (255, 255, 255), 2)

    cv2.imshow("Robot Tari CV", frame)

    if cv2.waitKey(1) == 27:
        break

cap.release()
ser.close()
cv2.destroyAllWindows()
