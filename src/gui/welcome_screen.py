import ttkbootstrap as ttk
from ttkbootstrap.constants import *

class WelcomeScreen(ttk.Frame):
    def __init__(self, master, start_app_callback):
        super().__init__(master, padding=20)
        self.pack(fill=BOTH, expand=True)
        self.start_app_callback = start_app_callback

        self.create_widgets()

    def create_widgets(self):
        title_label = ttk.Label(self, text="Bienvenido a EvaluaLite", font=("Helvetica", 24, "bold"), bootstyle=PRIMARY)
        title_label.pack(pady=(20, 10))

        subtitle_label = ttk.Label(self, text="Su asistente de IA para la evaluación educativa", font=("Helvetica", 14), bootstyle=SECONDARY)
        subtitle_label.pack(pady=(0, 30))

        button_frame = ttk.Frame(self)
        button_frame.pack(pady=20)

        normal_button = ttk.Button(button_frame, text="Iniciar Normalmente", command=lambda: self.start_app_callback(demo_mode=False), bootstyle=SUCCESS, width=25)
        normal_button.pack(side=LEFT, padx=10)

        demo_button = ttk.Button(button_frame, text="Activar Modo Demo", command=lambda: self.start_app_callback(demo_mode=True), bootstyle=INFO, width=25)
        demo_button.pack(side=LEFT, padx=10)
