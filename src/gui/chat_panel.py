import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import threading

from src.ai.ollama_manager import create_chat_message

class ChatPanel(ttk.Frame):
    def __init__(self, master, app, ollama_manager):
        super().__init__(master, padding=10)
        self.app = app
        self.ollama_manager = ollama_manager
        self.conversation_history = []

        self.create_widgets()

    def create_widgets(self):
        self.log_text = ttk.Text(self, wrap=WORD, state="disabled", height=20, font=("Helvetica", 10))
        self.log_text.pack(fill=BOTH, expand=True)

        prompt_frame = ttk.Frame(self)
        prompt_frame.pack(fill=X, pady=(10, 0))

        self.prompt_entry = ttk.Entry(prompt_frame)
        self.prompt_entry.pack(side=LEFT, fill=X, expand=True)
        self.prompt_entry.bind("<Return>", self.send_prompt)

        send_button = ttk.Button(
            prompt_frame,
            text="Enviar",
            command=self.send_prompt,
            bootstyle=PRIMARY
        )
        send_button.pack(side=LEFT, padx=(5, 0))

    def add_log_message(self, message, role="system"):
        self.log_text.config(state="normal")
        self.log_text.insert(END, f"{role.capitalize()}: {message}\n\n")
        self.log_text.config(state="disabled")
        self.log_text.see(END)

    def send_prompt(self, event=None):
        prompt = self.prompt_entry.get().strip()
        if not prompt:
            return

        self.clear_chat()
        self.add_log_message(prompt, "user")
        self.prompt_entry.delete(0, END)
        self.run_generation(prompt)
        
    def start_draft_generation(self, prompt):
        self.clear_chat()
        self.add_log_message("Generando nuevo borrador basado en el contexto del documento...", "system")
        self.add_log_message(prompt, "user")
        self.run_generation(prompt)

    def run_generation(self, prompt):
        selected_model = self.app.get_selected_model()
        if not selected_model:
            self.app.update_status("Error: No se ha seleccionado ningún modelo.")
            self.add_log_message("Por favor, seleccione primero un modelo en el panel de Configuración.")
            return

        self.app.update_status(f"Generando respuesta con {selected_model}...")

        # Reset history for single-shot generation, or manage it for conversation
        self.conversation_history = [create_chat_message("user", prompt)]

        threading.Thread(
            target=self.get_ai_response,
            args=(selected_model,),
            daemon=True
        ).start()

    def get_ai_response(self, model_name):
        try:
            response_stream = self.ollama_manager.chat_stream(
                model_name=model_name,
                messages=self.conversation_history
            )
            
            full_response = []
            self.log_text.config(state="normal")
            self.log_text.insert(END, "Asistente: ")

            for chunk in response_stream:
                self.log_text.insert(END, chunk)
                self.log_text.see(END)
                self.app.update_idletasks()
                full_response.append(chunk)

            self.log_text.insert(END, "\n\n")
            self.log_text.config(state="disabled")

            assistant_message = create_chat_message("assistant", "".join(full_response))
            self.conversation_history.append(assistant_message)

            self.app.update_status("Listo")

        except Exception as e:
            error_message = f"Error durante la generación: {e}"
            self.add_log_message(error_message)
            self.app.update_status("Error al generar la respuesta.")

    def focus_input(self):
        self.prompt_entry.focus_set()
        
    def clear_chat(self):
        self.conversation_history = []
        self.log_text.config(state="normal")
        self.log_text.delete(1.0, END)
        self.log_text.config(state="disabled")
        
    def get_chat_content(self):
        return self.log_text.get(1.0, END)
