import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import messagebox
import threading

class SettingsPanel(ttk.Frame):
    def __init__(self, master, app, ollama_manager):
        super().__init__(master, padding=20)
        self.app = app
        self.ollama_manager = ollama_manager
        self.selected_model = ttk.StringVar()

        self.create_widgets()
        self.app.after(1000, self.initialize_connection) # Check connection shortly after startup

    def create_widgets(self):
        # --- Main Settings Notebook ---
        notebook = ttk.Notebook(self)
        notebook.pack(fill=BOTH, expand=True)

        # --- AI/Ollama Settings Tab ---
        ollama_tab = ttk.Frame(notebook, padding=15)
        notebook.add(ollama_tab, text="🤖 Configuración IA")

        # --- General Settings Tab ---
        general_tab = ttk.Frame(notebook, padding=15)
        notebook.add(general_tab, text="⚙️ General")

        # --- Widgets for Ollama Tab ---
        status_frame = ttk.Labelframe(ollama_tab, text="Estado de Conexión", padding=10)
        status_frame.pack(fill=X, pady=(0, 20))

        self.status_indicator = ttk.Label(status_frame, text="Comprobando...", bootstyle=SECONDARY)
        self.status_indicator.pack(side=LEFT, padx=(0, 10))

        refresh_btn = ttk.Button(status_frame, text="🔄 Refrescar", command=self.initialize_connection, bootstyle=(OUTLINE, SECONDARY), width=10)
        refresh_btn.pack(side=RIGHT)

        model_frame = ttk.Labelframe(ollama_tab, text="Gestión de Modelos", padding=10)
        model_frame.pack(fill=X, expand=True)

        ttk.Label(model_frame, text="Modelo Activo:").pack(fill=X, pady=(0, 5))
        self.model_selector = ttk.Combobox(model_frame, state="readonly", textvariable=self.selected_model)
        self.model_selector.pack(fill=X, pady=(0, 15))
        self.model_selector.bind("<<ComboboxSelected>>", self.on_model_selected)

        pull_frame = ttk.Frame(model_frame)
        pull_frame.pack(fill=X)
        self.pull_entry = ttk.Entry(pull_frame)
        self.pull_entry.pack(side=LEFT, fill=X, expand=True, padx=(0, 5))
        self.pull_button = ttk.Button(pull_frame, text="Descargar Modelo", command=self.pull_model)
        self.pull_button.pack(side=LEFT)

        self.progress = ttk.Progressbar(model_frame, mode='determinate')
        self.progress.pack(fill=X, pady=(10, 0))

    def initialize_connection(self):
        self.app.update_status("Comprobando conexión con Ollama...")
        # Run in a separate thread to avoid blocking the GUI
        threading.Thread(target=self.check_and_load_models, daemon=True).start()

    def check_and_load_models(self):
        is_available = self.ollama_manager.is_available()
        self.app.update_ollama_status(connected=is_available)
        self.app.update_idletasks() # Ensure GUI updates from thread

        if is_available:
            self.status_indicator.config(text="Conectado", bootstyle=SUCCESS)
            self.app.update_status("Ollama conectado. Cargando modelos...")
            try:
                models = self.ollama_manager.list_models()
                model_names = [m.name for m in models]
                
                if not model_names:
                     self.app.update_status("Ollama está en ejecución pero no se encontraron modelos.")
                     self.model_selector['values'] = ["No se encontraron modelos"]
                     self.model_selector.set("No se encontraron modelos")
                     return

                self.model_selector['values'] = model_names
                
                # Set default model if none is selected
                if not self.selected_model.get() and model_names:
                    self.selected_model.set(model_names[0])
                    self.on_model_selected() # Notify app
                
                self.app.update_status("Modelos cargados con éxito.")

            except Exception as e:
                self.app.update_status(f"Error al cargar modelos: {e}")
                self.status_indicator.config(text="Error", bootstyle=WARNING)
                messagebox.showerror("Error al Cargar Modelos", f"No se pudieron listar los modelos de Ollama: {e}")
        else:
            self.status_indicator.config(text="Desconectado", bootstyle=DANGER)
            self.app.update_status("Ollama no encontrado. Por favor, asegúrese de que esté en ejecución.")
            self.model_selector['values'] = ["Conéctese a Ollama primero"]
            self.model_selector.set("Conéctese a Ollama primero")

    def pull_model(self):
        model_name = self.pull_entry.get().strip()
        if not model_name:
            messagebox.showwarning("Entrada Requerida", "Por favor, ingrese un nombre de modelo para descargar (por ejemplo, 'phi3:mini').")
            return

        self.progress["value"] = 0
        self.pull_button.config(state=DISABLED)
        self.app.update_status(f"Descargando modelo: {model_name}...")
        
        # Run download in a thread
        threading.Thread(
            target=self.run_pull_process,
            args=(model_name,),
            daemon=True
        ).start()

    def run_pull_process(self, model_name):
        try:
            for status, percent in self.ollama_manager.pull_model_stream(model_name):
                self.app.update_status(f"{status} - {int(percent)}%")
                self.progress["value"] = percent
                self.app.update_idletasks()
            
            self.app.update_status("Modelo descargado. Actualizando lista...")
            self.check_and_load_models() # Reload models after download

        except Exception as e:
            self.app.update_status("Error al descargar el modelo.")
            messagebox.showerror("Error de Descarga", f"No se pudo descargar el modelo '{model_name}':\n{e}")
        finally:
            self.pull_button.config(state=NORMAL)
            self.progress["value"] = 0
            self.pull_entry.delete(0, END)

    def on_model_selected(self, event=None):
        model = self.selected_model.get()
        self.app.set_selected_model(model)
        self.app.update_status(f"Modelo establecido en: {model}")

    def get_selected_model(self):
        return self.selected_model.get()
