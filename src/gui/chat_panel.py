"""
Panel de chat / generacion de borradores con IA (Ollama).

Refactor de estabilidad (ver audit_report.md, Issue #3 "Blocking Operations
on Main UI Thread" y hallazgos del informe tecnico):

El codigo anterior llamaba a `self.log_text.insert(...)` y
`self.app.update_idletasks()` directamente desde el hilo secundario que
consume el stream de Ollama. Tkinter NO es thread-safe: sus widgets solo
deben ser tocados desde el hilo principal de la GUI. Hacerlo desde otro hilo
puede producir corrupcion de estado interno, errores intermitentes o
congelamientos dificiles de reproducir.

Patron aplicado aqui: el hilo secundario (`_worker_generacion`) NUNCA toca
widgets. Solo coloca eventos en una `queue.Queue` thread-safe. El hilo
principal de Tkinter consume esa cola periodicamente mediante
`self.after(...)`, que es el mecanismo estandar y soportado para programar
trabajo en el hilo principal desde Tkinter.
"""

import queue
import threading
from dataclasses import dataclass
from typing import Optional

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from src.ai.ollama_manager import create_chat_message
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Intervalo (ms) con el que el hilo principal revisa la cola de la UI.
# Lo suficientemente corto para sentirse "en vivo" sin saturar el event loop.
_POLL_INTERVAL_MS = 40


@dataclass
class _EventoStream:
    """Evento interno colocado en la cola por el hilo de generacion."""
    tipo: str            # "chunk" | "fin" | "error"
    payload: str = ""


class ChatPanel(ttk.Frame):
    def __init__(self, master, app, ollama_manager):
        super().__init__(master, padding=10)
        self.app = app
        self.ollama_manager = ollama_manager
        self.conversation_history = []

        # Cola thread-safe: el hilo de IA escribe, el hilo principal de Tk lee.
        self._cola_ui: "queue.Queue[_EventoStream]" = queue.Queue()
        self._generando = False
        self._poll_job_id: Optional[str] = None

        self.create_widgets()

    def create_widgets(self):
        self.log_text = ttk.Text(self, wrap=WORD, state="disabled", height=20, font=("Helvetica", 10))
        self.log_text.pack(fill=BOTH, expand=True)

        prompt_frame = ttk.Frame(self)
        prompt_frame.pack(fill=X, pady=(10, 0))

        self.prompt_entry = ttk.Entry(prompt_frame)
        self.prompt_entry.pack(side=LEFT, fill=X, expand=True)
        self.prompt_entry.bind("<Return>", self.send_prompt)

        self.send_button = ttk.Button(
            prompt_frame,
            text="Enviar",
            command=self.send_prompt,
            bootstyle=PRIMARY
        )
        self.send_button.pack(side=LEFT, padx=(5, 0))

    # ------------------------------------------------------------------ #
    # API publica (usada por MainWindow y por esta misma clase)
    # ------------------------------------------------------------------ #

    def add_log_message(self, message, role="system"):
        """Inserta un mensaje en el log. SOLO debe llamarse desde el hilo principal."""
        self.log_text.config(state="normal")
        self.log_text.insert(END, f"{role.capitalize()}: {message}\n\n")
        self.log_text.config(state="disabled")
        self.log_text.see(END)

    def send_prompt(self, event=None):
        if self._generando:
            return  # Evita disparar una segunda generacion mientras una esta en curso.
        prompt = self.prompt_entry.get().strip()
        if not prompt:
            return

        self.clear_chat()
        self.add_log_message(prompt, "user")
        self.prompt_entry.delete(0, END)
        self.run_generation(prompt)

    def start_draft_generation(self, prompt):
        if self._generando:
            return
        self.clear_chat()
        self.add_log_message("Generando nuevo borrador basado en el contexto del documento...", "system")
        self.add_log_message(prompt, "user")
        self.run_generation(prompt)

    def run_generation(self, prompt):
        selected_model = self.app.get_selected_model()
        if not selected_model:
            self.app.update_status("Error: No se ha seleccionado ningun modelo.")
            self.add_log_message("Por favor, seleccione primero un modelo en el panel de Configuracion.")
            return

        self.app.update_status(f"Generando respuesta con {selected_model}...")
        self.conversation_history = [create_chat_message("user", prompt)]

        self._generando = True
        self.send_button.config(state="disabled")

        threading.Thread(
            target=self._worker_generacion,
            args=(selected_model,),
            daemon=True
        ).start()

        # Inicia el "polling" de la cola en el hilo principal.
        self._poll_job_id = self.after(_POLL_INTERVAL_MS, self._procesar_cola_ui)

    def focus_input(self):
        self.prompt_entry.focus_set()

    def clear_chat(self):
        self.conversation_history = []
        self.log_text.config(state="normal")
        self.log_text.delete(1.0, END)
        self.log_text.config(state="disabled")

    def get_chat_content(self):
        return self.log_text.get(1.0, END)

    def destroy(self):
        """Cancela cualquier polling pendiente antes de destruir el widget."""
        if self._poll_job_id is not None:
            try:
                self.after_cancel(self._poll_job_id)
            except Exception:
                pass
        super().destroy()

    # ------------------------------------------------------------------ #
    # Hilo secundario: SOLO produce eventos, nunca toca la GUI directamente
    # ------------------------------------------------------------------ #

    def _worker_generacion(self, model_name: str):
        """
        Se ejecuta en un hilo de background. Consume el stream de Ollama y
        coloca cada fragmento en `self._cola_ui`. No debe llamar a ningun
        metodo de Tkinter (ni `insert`, ni `update_idletasks`, ni `after`)
        directamente: solo `queue.Queue.put`, que si es thread-safe.
        """
        try:
            response_stream = self.ollama_manager.chat_stream(
                model_name=model_name,
                messages=self.conversation_history
            )
            for chunk in response_stream:
                if chunk:
                    self._cola_ui.put(_EventoStream(tipo="chunk", payload=chunk))
            self._cola_ui.put(_EventoStream(tipo="fin"))
        except Exception as e:
            logger.error(f"Error durante la generacion en background: {e}")
            self._cola_ui.put(_EventoStream(tipo="error", payload=str(e)))

    # ------------------------------------------------------------------ #
    # Hilo principal: consume la cola y es el UNICO que toca la GUI
    # ------------------------------------------------------------------ #

    def _procesar_cola_ui(self):
        """
        Se ejecuta periodicamente en el hilo principal via `self.after(...)`.
        Drena todos los eventos disponibles en la cola sin bloquear, y
        reprograma su propia siguiente ejecucion mientras la generacion
        siga en curso.
        """
        primer_chunk = not getattr(self, "_respuesta_iniciada", False)
        full_response_parts = []

        try:
            while True:
                evento = self._cola_ui.get_nowait()

                if evento.tipo == "chunk":
                    if primer_chunk:
                        self.log_text.config(state="normal")
                        self.log_text.insert(END, "Asistente: ")
                        self._respuesta_iniciada = True
                        primer_chunk = False
                    self.log_text.insert(END, evento.payload)
                    self.log_text.see(END)
                    full_response_parts.append(evento.payload)

                elif evento.tipo == "fin":
                    self.log_text.insert(END, "\n\n")
                    self.log_text.config(state="disabled")
                    assistant_message = create_chat_message(
                        "assistant", "".join(full_response_parts) if full_response_parts else ""
                    )
                    self.conversation_history.append(assistant_message)
                    self.app.update_status("Listo")
                    self._finalizar_generacion()
                    return  # No reprogramar: la generacion terminó.

                elif evento.tipo == "error":
                    self.log_text.config(state="normal")
                    self.add_log_message(f"Error durante la generacion: {evento.payload}")
                    self.app.update_status("Error al generar la respuesta.")
                    self._finalizar_generacion()
                    return

        except queue.Empty:
            pass  # No hay mas eventos por ahora; se reintenta en el siguiente ciclo.

        # Si llegamos aqui, la generacion sigue en curso: reprogramar.
        self._poll_job_id = self.after(_POLL_INTERVAL_MS, self._procesar_cola_ui)

    def _finalizar_generacion(self):
        self._generando = False
        self._respuesta_iniciada = False
        self._poll_job_id = None
        try:
            self.send_button.config(state="normal")
        except Exception:
            pass  # El widget pudo haber sido destruido si la ventana ya se cerró.
