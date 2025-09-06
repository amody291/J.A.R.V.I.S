import sys
import random
import math
import threading
import pyttsx3
import speech_recognition as sr
from openai import OpenAI
from PyQt6.QtWidgets import QApplication, QWidget, QPushButton, QVBoxLayout
from PyQt6.QtGui import QPainter, QColor, QFont, QPen
from PyQt6.QtCore import Qt, QTimer, pyqtSignal

# 🔹 Paste your OpenAI API key here
OPENAI_API_KEY = client = OpenAI(api_key=OPENAI_API_KEY)
engine = pyttsx3.init()

class JarvisHUD(QWidget):
    update_signal = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Jarvis HUD")
        self.showFullScreen()
        self.setStyleSheet("background-color: black;")

        # HUD state
        self.angle = 0
        self.cpu_usage = 0
        self.ram_usage = 0
        self.user_text = ""
        self.bot_text = ""
        self.listening = False

        # Timer for animations
        self.timer = QTimer()
        self.timer.timeout.connect(self.updateHUD)
        self.timer.start(50)

        # Connect signal for thread-safe updates
        self.update_signal.connect(self.updateConversation)

        # GUI Buttons
        self.createButtons()

    def createButtons(self):
        self.panel = QWidget(self)
        self.panel.setGeometry(20, 20, 150, 150)
        self.panel.setStyleSheet("background-color: rgba(0,0,0,150); border-radius:10px;")
        layout = QVBoxLayout()
        self.start_btn = QPushButton("Start Listening")
        self.start_btn.clicked.connect(self.startListening)
        layout.addWidget(self.start_btn)
        self.stop_btn = QPushButton("Stop Listening")
        self.stop_btn.clicked.connect(self.stopListening)
        layout.addWidget(self.stop_btn)
        self.close_btn = QPushButton("Close HUD")
        self.close_btn.clicked.connect(self.close)
        layout.addWidget(self.close_btn)
        self.panel.setLayout(layout)

    def startListening(self):
        if not self.listening:
            self.listening = True
            threading.Thread(target=self.listen_microphone, daemon=True).start()

    def stopListening(self):
        self.listening = False

    def updateHUD(self):
        self.cpu_usage = random.randint(10, 90)
        self.ram_usage = random.randint(10, 90)
        self.angle = (self.angle + 3) % 360
        self.repaint()

    def paintEvent(self, event):
        qp = QPainter(self)
        qp.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w // 2, h // 2

        # Grid
        qp.setPen(QPen(QColor(0, 150, 255, 50)))
        for x in range(0, w, 40):
            qp.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            qp.drawLine(0, y, w, y)

        # Holographic circles
        qp.setPen(QPen(QColor(0, 200, 255)))
        for r in range(100, 300, 50):
            qp.drawEllipse(cx - r, cy - r, 2*r, 2*r)

        # Radar line
        qp.setPen(QPen(QColor(0, 255, 150, 180), 3))
        length = 200
        rad_angle = math.radians(self.angle)
        ex = cx + length * math.cos(rad_angle)
        ey = cy + length * math.sin(rad_angle)
        qp.drawLine(cx, cy, int(ex), int(ey))

        # CPU/RAM bars
        qp.setFont(QFont("Consolas", 16))
        qp.setPen(Qt.GlobalColor.white)
        qp.drawText(50, 50, f"CPU Usage: {self.cpu_usage}%")
        qp.drawRect(200, 30, 200, 20)
        qp.fillRect(200, 30, 2*self.cpu_usage, 20, QColor(0, 200, 255))
        qp.drawText(50, 100, f"RAM Usage: {self.ram_usage}%")
        qp.drawRect(200, 80, 200, 20)
        qp.fillRect(200, 80, 2*self.ram_usage, 20, QColor(0, 255, 150))

        # Conversation text
        qp.setFont(QFont("Consolas", 20))
        qp.setPen(QColor(0, 200, 255))
        qp.drawText(50, h-100, f"You: {self.user_text}")
        qp.setPen(QColor(0, 255, 150))
        qp.drawText(50, h-60, f"Jarvis: {self.bot_text}")

    def updateConversation(self, user, bot):
        self.user_text = user
        self.bot_text = bot
        self.repaint()

    def listen_microphone(self):
        recognizer = sr.Recognizer()
        try:
            mic = sr.Microphone()
        except Exception as e:
            print("No microphone detected:", e)
            self.update_signal.emit("", "No microphone detected")
            return

        while self.listening:
            try:
                with mic as source:
                    recognizer.adjust_for_ambient_noise(source)
                    audio = recognizer.listen(source)
                user_input = recognizer.recognize_google(audio)
                threading.Thread(target=self.ask_openai, args=(user_input,), daemon=True).start()
            except Exception as e:
                print("Mic error:", e)

    def ask_openai(self, user_input):
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are Jarvis, a futuristic AI assistant."},
                    {"role": "user", "content": user_input}
                ]
            )
            bot_reply = response.choices[0].message.content.strip()
            self.update_signal.emit(user_input, bot_reply)
            engine.say(bot_reply)
            engine.runAndWait()
        except Exception as e:
            self.update_signal.emit(user_input, "Error contacting OpenAI.")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    jarvis = JarvisHUD()
    jarvis.show()
    sys.exit(app.exec())
