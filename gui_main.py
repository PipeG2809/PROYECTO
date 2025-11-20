# gui_main.py
import sys
import requests
import json
from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt
import av_call
from datetime import datetime

SERVER = "http://127.0.0.1:8000"

def safe_parse_response(r):
    try:
        return r.json()
    except:
        text = r.text
        if text and text[0] in ("'", '"') and text[-1] in ("'", '"'):
            text = text[1:-1]
        try:
            return json.loads(text)
        except:
            return {"status": "error", "message": "respuesta no JSON", "raw": r.text}


class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Inicio de Sesión")
        self.setGeometry(300, 200, 360, 180)
        layout = QVBoxLayout()

        self.id_input = QLineEdit(); self.id_input.setPlaceholderText("ID")
        self.pass_input = QLineEdit(); self.pass_input.setPlaceholderText("Contraseña"); self.pass_input.setEchoMode(QLineEdit.Password)
        btn_login = QPushButton("Iniciar Sesión"); btn_register = QPushButton("Registrar Usuario")
        btn_login.clicked.connect(self.login_user); btn_register.clicked.connect(self.open_register)

        layout.addWidget(QLabel("ID:")); layout.addWidget(self.id_input)
        layout.addWidget(QLabel("Contraseña:")); layout.addWidget(self.pass_input)
        layout.addWidget(btn_login); layout.addWidget(btn_register)
        self.setLayout(layout)

    def login_user(self):
        uid = self.id_input.text().strip(); pwd = self.pass_input.text().strip()
        if not uid or not pwd:
            QMessageBox.warning(self, "Atención", "Ingrese ID y contraseña.")
            return

        data = {"id": uid, "password": pwd, "ip": "127.0.0.1"}
        try:
            r = requests.put(f"{SERVER}/login", data=data, timeout=5)
        except Exception as e:
            QMessageBox.critical(self, "Error conexión", f"No se pudo conectar:\n{e}")
            return

        resp = safe_parse_response(r)
        if resp.get("status") == "ok":
            role = str(resp.get("role", "")).lower()
            self.hide()
            if role in ("paciente", "patient"):
                self.window = PatientWindow(uid)
            elif role in ("medico", "doctor"):
                self.window = DoctorWindow(uid)
            else:
                QMessageBox.warning(self, "Rol desconocido", f"Rol recibido: {resp.get('role')}")
                self.show()
                return

            self.window.show()
        else:
            QMessageBox.warning(self, "Login falló", resp.get("message", "error"))

    def open_register(self):
        self.reg = RegisterWindow()
        self.reg.show()


class RegisterWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Registrar Usuario")
        self.setGeometry(300, 200, 360, 260)

        layout = QVBoxLayout()
        self.name_input = QLineEdit(); self.name_input.setPlaceholderText("Nombre completo")
        self.id_input = QLineEdit(); self.id_input.setPlaceholderText("ID")
        self.role_input = QComboBox(); self.role_input.addItems(["paciente","medico"])
        self.pass_input = QLineEdit(); self.pass_input.setPlaceholderText("Contraseña"); self.pass_input.setEchoMode(QLineEdit.Password)

        btn_register = QPushButton("Registrar")
        btn_register.clicked.connect(self.register_user)

        layout.addWidget(QLabel("Nombre:")); layout.addWidget(self.name_input)
        layout.addWidget(QLabel("ID:")); layout.addWidget(self.id_input)
        layout.addWidget(QLabel("Rol:")); layout.addWidget(self.role_input)
        layout.addWidget(QLabel("Contraseña:")); layout.addWidget(self.pass_input)
        layout.addWidget(btn_register)

        self.setLayout(layout)

    def register_user(self):
        name = self.name_input.text().strip()
        uid = self.id_input.text().strip()
        role = self.role_input.currentText()
        pwd = self.pass_input.text().strip()

        if not all([name, uid, role, pwd]):
            QMessageBox.warning(self, "Atención", "Completa todos los campos.")
            return

        data = {"name": name, "id": uid, "role": role, "password": pwd}
        try:
            r = requests.post(f"{SERVER}/register", data=data, timeout=5)
        except Exception as e:
            QMessageBox.critical(self, "Error conexión", f"No se pudo conectar:\n{e}")
            return

        resp = safe_parse_response(r)
        if resp.get("status") == "ok":
            QMessageBox.information(self, "OK", resp.get("message", "Registrado"))
            self.close()
        else:
            QMessageBox.warning(self, "Error", resp.get("message", "Error registro"))


class PatientWindow(QWidget):
    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id

        self.setWindowTitle(f"Paciente - {user_id}")
        self.setGeometry(240, 140, 600, 420)

        main_layout = QVBoxLayout()

        main_layout.addWidget(QLabel("Médicos disponibles:"))
        self.doctors_list = QListWidget()
        main_layout.addWidget(self.doctors_list)

        btns_layout = QHBoxLayout()
        btn_list = QPushButton("Listar Médicos")
        btn_list.clicked.connect(self.list_doctors)
        btn_logout = QPushButton("Cerrar sesión")
        btn_logout.clicked.connect(self.logout)

        btns_layout.addWidget(btn_list)
        btns_layout.addWidget(btn_logout)
        main_layout.addLayout(btns_layout)

        form_group = QGroupBox("Agendar Cita")
        form_layout = QFormLayout()

        self.doctor_id_input = QLineEdit()
        self.date_input = QLineEdit(); self.date_input.setPlaceholderText("YYYY-MM-DD")
        self.time_input = QLineEdit(); self.time_input.setPlaceholderText("HH:MM")

        form_layout.addRow("ID Doctor:", self.doctor_id_input)
        form_layout.addRow("Fecha:", self.date_input)
        form_layout.addRow("Hora:", self.time_input)

        btn_agendar = QPushButton("Agendar")
        btn_agendar.clicked.connect(self.schedule_appointment)
        form_layout.addRow(btn_agendar)

        form_group.setLayout(form_layout)
        main_layout.addWidget(form_group)

        btn_videocall = QPushButton("Conectar videollamada con doctor")
        btn_videocall.clicked.connect(self.open_videocall)
        main_layout.addWidget(btn_videocall)

        self.setLayout(main_layout)

    def list_doctors(self):
        try:
            r = requests.get(f"{SERVER}/listdoctors", params={"id": self.user_id}, timeout=5)
        except Exception as e:
            QMessageBox.critical(self, "Error conexión", f"No se pudo conectar:\n{e}")
            return

        resp = safe_parse_response(r)
        if resp.get("status") == "ok":
            doctors = resp.get("doctors", [])
            self.doctors_list.clear()
            if not doctors:
                self.doctors_list.addItem("No hay médicos registrados.")
                return

            for d in doctors:
                if isinstance(d, dict):
                    text = f"{d.get('id', '')} - {d.get('name', '')}"
                else:
                    text = str(d)
                self.doctors_list.addItem(text)
        else:
            QMessageBox.warning(self, "Error", resp.get("message", "No se pudo listar doctores"))

    def schedule_appointment(self):
        doctorid = self.doctor_id_input.text().strip()
        date = self.date_input.text().strip()
        time = self.time_input.text().strip()

        try:
            datetime.strptime(date, "%Y-%m-%d")
        except:
            QMessageBox.warning(self, "Error", "Fecha inválida. Formato: YYYY-MM-DD")
            return

        try:
            datetime.strptime(time, "%H:%M")
        except:
            QMessageBox.warning(self, "Error", "Hora inválida. Formato: HH:MM")
            return

        if not doctorid:
            QMessageBox.warning(self, "Error", "Ingresa ID del doctor")
            return

        data = {"id": self.user_id, "doctorid": doctorid, "date": date, "time": time}

        try:
            r = requests.post(f"{SERVER}/addappointment", data=data, timeout=5)
        except Exception as e:
            QMessageBox.critical(self, "Error conexión", f"No se pudo conectar:\n{e}")
            return

        resp = safe_parse_response(r)
        if resp.get("status") == "ok":
            QMessageBox.information(self, "OK", resp.get("message", "Cita agendada"))
            self.doctor_id_input.clear(); self.date_input.clear(); self.time_input.clear()
        else:
            QMessageBox.warning(self, "Error", resp.get("message", "No se pudo agendar"))

    def open_videocall(self):
        sel = self.doctors_list.currentItem()
        doctorid = self.doctor_id_input.text().strip()

        if sel:
            doctorid = sel.text().split(" - ")[0].strip()

        if not doctorid:
            QMessageBox.warning(self, "Error", "Selecciona o escribe ID del doctor")
            return

        # CORREGIDO: guardar referencia para que no se cierre
        self.video_call = av_call.open_video_window("Paciente", self.user_id)

    def logout(self):
        try:
            r = requests.put(f"{SERVER}/logout", data={"id": self.user_id}, timeout=5)
        except Exception as e:
            QMessageBox.critical(self, "Error conexión", f"No se pudo conectar:\n{e}")
            return

        resp = safe_parse_response(r)
        if resp.get("status") == "ok":
            QMessageBox.information(self, "OK", resp.get("message", "Sesión cerrada"))
            self.close()
            self.loginwin = LoginWindow()
            self.loginwin.show()
        else:
            QMessageBox.warning(self, "Error", resp.get("message", "No se pudo cerrar sesión"))


class DoctorWindow(QWidget):
    def __init__(self, doctor_id):
        super().__init__()
        self.doctor_id = doctor_id

        self.setWindowTitle(f"Médico - {doctor_id}")
        self.setGeometry(240, 140, 600, 420)

        main_layout = QVBoxLayout()
        main_layout.addWidget(QLabel(f"Bienvenido médico: {doctor_id}"))
        main_layout.addWidget(QLabel("Citas agendadas:"))

        self.appt_list = QListWidget()
        main_layout.addWidget(self.appt_list)

        btns = QHBoxLayout()
        btn_refresh = QPushButton("Listar Citas")
        btn_refresh.clicked.connect(self.list_appointments)

        btn_wait = QPushButton("Esperar paciente (videollamada)")
        btn_wait.clicked.connect(self.wait_for_patient)

        btn_logout = QPushButton("Cerrar sesión")
        btn_logout.clicked.connect(self.logout)

        btns.addWidget(btn_refresh)
        btns.addWidget(btn_wait)
        btns.addWidget(btn_logout)
        main_layout.addLayout(btns)

        self.setLayout(main_layout)
        self.list_appointments()

    def list_appointments(self):
        try:
            with open("appointments.txt", "r", encoding="utf-8") as f:
                lines = [l.strip() for l in f.readlines() if l.strip()]
        except FileNotFoundError:
            lines = []

        self.appt_list.clear()
        found = False

        for line in lines:
            parts = line.split("|")
            if len(parts) >= 4:
                pid, did, date, time = parts[:4]
                if did == self.doctor_id:
                    self.appt_list.addItem(f"Paciente {pid} - {date} {time}")
                    found = True

        if not found:
            self.appt_list.addItem("No hay citas programadas.")

    def wait_for_patient(self):
        # CORREGIDO: mantener referencia para que no se cierre
        self.video_call = av_call.open_video_window("Doctor", self.doctor_id)

    def logout(self):
        try:
            r = requests.put(f"{SERVER}/logout", data={"id": self.doctor_id}, timeout=5)
        except Exception as e:
            QMessageBox.critical(self, "Error conexión", f"No se pudo conectar:\n{e}")
            return

        resp = safe_parse_response(r)
        if resp.get("status") == "ok":
            QMessageBox.information(self, "OK", resp.get("message", "Sesión cerrada"))
            self.close()
            self.loginwin = LoginWindow()
            self.loginwin.show()
        else:
            QMessageBox.warning(self, "Error", resp.get("message", "No se pudo cerrar sesión"))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = LoginWindow()
    w.show()
    sys.exit(app.exec_())
