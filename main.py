import ttkbootstrap as ttk
from src.gui.main_window import MainWindow
from src.gui.welcome_screen import WelcomeScreen
from src.ai.ollama_manager import OllamaManager

class EvaluaLiteApp(ttk.Window):
    def __init__(self):
        super().__init__(themename="litera")
        self.title("EvaluaLite - EvaluaAI Offline")
        self.geometry("1100x700")

        self.ollama_manager = OllamaManager()
        
        self.welcome_screen = WelcomeScreen(self, self.start_app)
        self.main_window = None

    def start_app(self, demo_mode=False):
        self.welcome_screen.pack_forget() 
        self.main_window = MainWindow(self, ollama_manager=self.ollama_manager, demo_mode=demo_mode)
        self.main_window.pack(fill="both", expand=True)

if __name__ == "__main__":
    app = EvaluaLiteApp()
    app.mainloop()
