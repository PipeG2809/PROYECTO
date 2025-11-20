# av_call.py
from PyQt5.QtWidgets import QWidget, QLabel, QVBoxLayout
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QImage, QPixmap
import cv2

USE_CAMERA = True  # Cambia a True si quieres usar la cámara real

class VideoWindow(QWidget):
    def __init__(self, role, user_id):
        super().__init__()
        self.role = role
        self.user_id = user_id
        self.setWindowTitle(f"Videollamada - {role} ({user_id})")
        self.setGeometry(300, 200, 640, 480)

        layout = QVBoxLayout()
        self.info_label = QLabel(f"{role} ID: {user_id}")
        self.info_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.info_label)

        self.video_label = QLabel()
        self.video_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.video_label)
        self.setLayout(layout)

        self.cap = cv2.VideoCapture(0) if USE_CAMERA else None
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(30)

        self.show()

    def update_frame(self):
        if USE_CAMERA and self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, ch = frame.shape
                img = QImage(frame.data, w, h, ch * w, QImage.Format_RGB888)
            else:
                img = QImage(640, 360, QImage.Format_RGB888)
                img.fill(Qt.gray)
        else:
            # Simulación
            img = QImage(640, 360, QImage.Format_RGB888)
            img.fill(Qt.blue)

        pix = QPixmap.fromImage(img)
        self.video_label.setPixmap(pix)

    def closeEvent(self, event):
        if self.cap and self.cap.isOpened():
            self.cap.release()
        event.accept()


def open_video_window(role, user_id):
    win = VideoWindow(role, user_id)
    return win   # <- IMPORTANTE: devolvemos la ventana
