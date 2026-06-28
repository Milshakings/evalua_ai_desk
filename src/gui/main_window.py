import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import filedialog, messagebox, scrolledtext
from pathlib import Path

from src.gui.settings_panel import SettingsPanel
from src.gui.chat_panel import ChatPanel
from src.gui.document_viewer import DocumentViewer
from src.gui.ocr_window import OCRScannerWindow
from src.services.file_service import FileManager
from src.generators.pdf_generator import PDFGenerator
from src.database.db_manager import DBManager
from src.database.models import Evaluacion
from src.utils.validator import Decreto170Validator
from src.services import fudei_copilot
from src.utils.logger import get_logger

logger = get_logger(__name__)

class MainWindow(ttk.Frame):
    """
    Main application window for EvaluaLite.
    Manages the overall layout and coordination between panels.
    """

    DEMO_PDF_PATH = "data/test.pdf"

    def __init__(self, master, ollama_manager, demo_mode=False):
        super().__init__(master, padding=10)
        self.master = master
        self.pack(fill=BOTH, expand=True)

        # Initialize services & managers
        self.db_manager = DBManager()
        self.file_manager = FileManager(self, db_manager=self.db_manager)
        self.validador = Decreto170Validator()
        self.ollama_manager = ollama_manager
        self.current_file = None
        self.current_guideline = None
        self.selected_model = None
        
        # Contexto de la última evaluación guardada, usado por el Modo Copiloto FUDEI.
        self.ultimo_estudiante = None
        self.ultimo_profesional = None
        self.ultima_evaluacion = None

        # Build UI
        self.create_menu()
        self.create_toolbar()
        self.create_main_layout()
        self.create_statusbar()

        self.setup_window()
        self.demo_mode = demo_mode
        logger.info("MainWindow initialized successfully")

        if demo_mode:
            self.setup_demo_mode()

    def setup_demo_mode(self):
        """Sets up the application in demo mode with a fake AI flow and demo PDF output."""
        self.current_file = "data/demo_document.txt"
        self.current_guideline = "Informe Psicopedagógico"
        self.set_selected_model("phi3-mini (demo)")

        self.doc_viewer.show_document(self.current_file)
        self.update_status("Modo Demo: Documento de demostración cargado")
        self.file_label.config(text="demo_document.txt")

        self.chat_panel.add_log_message("Modo Demo activado: se ha cargado un documento de demostración.", "system")
        self.chat_panel.add_log_message("Seleccione 'Generar Borrador' para ver una respuesta de IA simulada.", "assistant")
        self.chat_panel.add_log_message("💡 Tip: Abra el Escáner OCR para ver un ejemplo completo de procesamiento de imágenes.", "assistant")

        # Generate a fake demo PDF file called test.pdf for users to replace later
        self.create_demo_pdf_output(output_file=self.DEMO_PDF_PATH)

        # Auto-open OCR window with demo files pre-loaded
        self.master.after(500, self.open_ocr_window_with_demo)

        logger.info("Demo mode activated")

    def open_ocr_window_with_demo(self):
        """Opens the OCR window and auto-loads demo files (for demo mode)."""
        try:
            ocr_window = OCRScannerWindow(self)
            # Schedule the demo loading after the window is fully initialized
            ocr_window.after(300, ocr_window.load_demo_files)
            logger.info("OCR Scanner window opened with demo files")
        except Exception as e:
            logger.error(f"Error opening OCR window: {e}")

    def create_demo_pdf_output(self, output_file=None):
        """Creates a fake AI-generated PDF output file, used in demo mode."""
        if output_file is None:
            output_file = self.DEMO_PDF_PATH
        try:
            demo_text = self.doc_viewer.get_content() or ""
            fake_ai_summary = (
                "Este es un resumen generado por IA (demostración).\n"
                "Se analizaron las principales secciones del documento y se identificaron prioridades: \n"
                "- Estructura del plan educativo\n"
                "- Recomendaciones de intervención\n"
                "- Próximos pasos sugeridos\n"
                "\n"
                "Resultados ficticios y datos de ejemplo para mostrar el flujo completo de la aplicación."
            )

            pdf = PDFGenerator()
            metadata = {
                "Documento de entrada": Path(self.current_file).name if self.current_file else "demo_document.txt",
                "Pauta aplicada": self.current_guideline or "N/A",
                "Modelo IA": self.get_selected_model() or "N/A",
                "Modo": "Demo"
            }

            success = pdf.generate_document_pdf(
                output_path=output_file,
                title="Informe de Demostración Generado por IA",
                content=f"Contenido origen:\n{demo_text}\n\nAnálisis IA:\n{fake_ai_summary}",
                metadata=metadata,
                include_guidelines=True,
                guideline_name=self.current_guideline or "Demostración"
            )

            if success:
                self.chat_panel.add_log_message(f"PDF de demostración generado en: {output_file}", "system")
                self.update_status(f"PDF demo creado: {Path(output_file).name}")
            else:
                self.chat_panel.add_log_message("No se pudo generar el PDF de demostración.", "system")
                self.update_status("Error creando el PDF demo")

        except Exception as e:
            self.chat_panel.add_log_message(f"Error demo PDF: {e}", "system")
            self.update_status("Error creando el PDF demo")

    def setup_window(self):
        """Configure main window properties"""
        self.master.title("EvaluaLite - EvaluaAI Offline")
        self.master.geometry("1400x900")
        self.master.minsize(1000, 600)

        self.master.update_idletasks()
        width = self.master.winfo_width()
        height = self.master.winfo_height()
        x = (self.master.winfo_screenwidth() // 2) - (width // 2)
        y = (self.master.winfo_screenheight() // 2) - (height // 2)
        self.master.geometry(f'{width}x{height}+{x}+{y}')

    def create_menu(self):
        menubar = ttk.Menu(self.master)
        self.master.config(menu=menubar)
        # ... (Menu creation code omitted for brevity)

    def create_toolbar(self):
        toolbar = ttk.Frame(self, relief=FLAT, borderwidth=2)
        toolbar.pack(side=TOP, fill=X, pady=(0, 10))

        ttk.Button(toolbar, text="📁 Abrir", command=self.open_file, bootstyle=PRIMARY, width=10).pack(side=LEFT, padx=2)
        ttk.Button(toolbar, text="💾 Guardar", command=self.save_report, bootstyle=SUCCESS, width=10).pack(side=LEFT, padx=2)
        ttk.Button(toolbar, text="📸 Escáner OCR", command=self.open_ocr_window, bootstyle=INFO, width=12).pack(side=LEFT, padx=2)
        ttk.Separator(toolbar, orient=VERTICAL).pack(side=LEFT, fill=Y, padx=10)
        ttk.Button(toolbar, text="✨ Generar Borrador", command=self.generate_draft, bootstyle=INFO, width=15).pack(side=LEFT, padx=2)
        ttk.Button(toolbar, text="🔍 Validar", command=self.validate_document, bootstyle=WARNING, width=12).pack(side=LEFT, padx=2)
        ttk.Button(toolbar, text="📋 Copiloto FUDEI", command=self.open_fudei_copilot, bootstyle=SECONDARY, width=15).pack(side=LEFT, padx=2)
        ttk.Separator(toolbar, orient=VERTICAL).pack(side=LEFT, fill=Y, padx=10)

        ttk.Label(toolbar, text="📋 Pauta:").pack(side=LEFT, padx=(0, 5))
        self.guideline_combo = ttk.Combobox(toolbar, values=["Decreto 170 - PACI", "Informe Psicopedagógico", "Plan de Intervención"], state="readonly", width=25)
        self.guideline_combo.pack(side=LEFT, padx=2)
        self.guideline_combo.current(0)
        self.guideline_combo.bind('<<ComboboxSelected>>', self.on_guideline_changed)

        self.ollama_status = ttk.Label(toolbar, text="⚪ Ollama: Comprobando...", bootstyle=SECONDARY)
        self.ollama_status.pack(side=RIGHT, padx=10)

    def create_main_layout(self):
        main_pane = ttk.Panedwindow(self, orient=HORIZONTAL)
        main_pane.pack(fill=BOTH, expand=True)

        left_panel = ttk.Frame(main_pane, width=300)
        center_panel = ttk.Frame(main_pane)
        right_panel = ttk.Frame(main_pane)

        self.doc_viewer = DocumentViewer(right_panel, self)
        self.chat_panel = ChatPanel(center_panel, self, self.ollama_manager)
        self.settings_panel = SettingsPanel(left_panel, self, self.ollama_manager)

        self.settings_panel.pack(fill=BOTH, expand=True)
        self.chat_panel.pack(fill=BOTH, expand=True)
        self.doc_viewer.pack(fill=BOTH, expand=True)

        main_pane.add(left_panel, weight=1)
        main_pane.add(center_panel, weight=2)
        main_pane.add(right_panel, weight=2)

    def create_statusbar(self):
        statusbar = ttk.Frame(self, relief=SUNKEN, borderwidth=1)
        statusbar.pack(side=BOTTOM, fill=X, pady=(5, 0))
        self.status_label = ttk.Label(statusbar, text="Listo", anchor=W)
        self.status_label.pack(side=LEFT, fill=X, expand=True, padx=5)
        self.file_label = ttk.Label(statusbar, text="Ningún documento cargado", anchor=E)
        self.file_label.pack(side=RIGHT, padx=5)

    def open_file(self):
        try:
            file_path = self.file_manager.open_file()
            if file_path:
                self.current_file = file_path
                self.doc_viewer.show_document(file_path)
                self.update_status(f"Abierto: {Path(file_path).name}")
                self.file_label.config(text=Path(file_path).name)
                logger.info(f"Opened file: {file_path}")
        except Exception as e:
            logger.error(f"Error opening file: {e}")
            messagebox.showerror("Error", f"No se pudo abrir el archivo:\n{str(e)}")

    def open_ocr_window(self):
        """Abre la ventana de escaneo OCR."""
        try:
            OCRScannerWindow(self)
            logger.info("OCR Scanner window opened")
        except Exception as e:
            logger.error(f"Error opening OCR window: {e}")
            messagebox.showerror("Error", f"No se pudo abrir el Escáner OCR:\n{str(e)}")

    def save_report(self):
        """
        Delega el guardado real en FileManager, que persiste el informe en
        SQLite, ejecuta la validación Decreto 170 y ofrece exportar a PDF.

        Antes, este método era un `pass` vacío: el botón "💾 Guardar" no
        hacía nada, aunque FileManager.save_report() ya tenía una
        implementación funcional sin usar. Ver informe técnico, hallazgo
        crítico #1.
        """
        try:
            self.file_manager.save_report()
        except Exception as e:
            logger.error(f"Error al guardar el informe: {e}")
            messagebox.showerror("Error", f"No se pudo guardar el informe:\n{str(e)}")

    def generate_draft(self):
        if not self.current_guideline:
            messagebox.showwarning("Sin Pauta", "Por favor, seleccione una pauta primero.")
            return
        if not self.doc_viewer.get_content():
            messagebox.showwarning("Sin Documento", "Por favor, abra un documento con contenido de texto primero.")
            return

        doc_content = self.doc_viewer.get_content()

        if self.demo_mode:
            # Fake AI flow for demo, do not require real Ollama model
            fake_response = (
                "[Demo IA] Informe interpretativo generado automáticamente.\n"
                "- Contexto: Este documento simula un análisis de contenido extraído por OCR.\n"
                "- Observaciones: Fortalezas y riesgos han sido identificados.\n"
                "- Recomendación: Desarrollar un plan psicopedagógico integrado.\n"
                "\n"
                "Texto original:\n" + (doc_content[:1500] if doc_content else "(sin contenido)")
            )

            self.chat_panel.clear_chat()
            self.chat_panel.add_log_message("Modo Demo: generación de borrador simulada.", "system")
            self.chat_panel.add_log_message(fake_response, "assistant")
            self.update_status("Borrador de demo generado.")
            self.create_demo_pdf_output(output_file=self.DEMO_PDF_PATH)
            self.focus_chat()
            return

        if not self.selected_model:
            messagebox.showwarning("Ningún Modelo Seleccionado", "Por favor, seleccione un modelo de IA en el panel de Configuración primero.")
            return

        prompt = f"Basado en la pauta '{self.current_guideline}' y el contenido del documento proporcionado, genere un borrador de informe educativo completo.\n\nContenido del Documento:\n---\n{doc_content[:4000]}"

        self.update_status("Generando borrador...")
        logger.info("Draft generation initiated")
        self.chat_panel.start_draft_generation(prompt)
        self.focus_chat()

    def validate_document(self):
        """
        Ejecuta una validación rápida (sin guardar en BD) del contenido
        actual del informe contra las reglas del Decreto 170.

        Antes este método mostraba siempre un mensaje fijo de éxito
        ("¡Validación completa! (placeholder)") sin revisar nada. Ahora usa
        Decreto170Validator sobre el contenido del panel de chat. Para una
        validación completa que también considere al estudiante y al
        equipo evaluador registrados, usa "💾 Guardar", que ejecuta esta
        misma validación con el contexto completo antes de persistir.
        """
        contenido = self.chat_panel.get_chat_content().strip() if self.chat_panel else ""
        if not contenido:
            messagebox.showwarning("Sin contenido", "No hay informe generado para validar todavía.")
            return

        evaluacion_temporal = Evaluacion(
            estudiante_id=0,
            contenido=contenido,
            pauta_aplicada=self.current_guideline,
            modelo_ia_usado=self.get_selected_model(),
        )
        resultado = self.validador.validar(evaluacion_temporal)

        titulo = "Validación Decreto 170"
        if resultado.es_valido:
            messagebox.showinfo(titulo, resultado.resumen())
        else:
            messagebox.showwarning(titulo, resultado.resumen())

    def open_fudei_copilot(self):
        """
        Abre el Modo Copiloto FUDEI: genera, a partir de la última evaluación
        guardada, un texto pestaña-por-pestaña listo para copiar y pegar en
        el portal web del FUDEI (no existe API ministerial con la cual
        integrarse directamente), y permite exportarlo también como JSON
        para una futura automatización (Selenium/Playwright) o integración.
        """
        if not self.ultima_evaluacion or not self.ultimo_estudiante or not self.ultimo_profesional:
            messagebox.showwarning(
                "Sin datos guardados",
                "Primero usa '💾 Guardar' para registrar un informe; el Copiloto FUDEI "
                "se construye a partir de la última evaluación guardada."
            )
            return

        paquete = fudei_copilot.construir_paquete_fudei(
            estudiante=self.ultimo_estudiante,
            evaluacion=self.ultima_evaluacion,
            profesional_responsable=self.ultimo_profesional,
        )
        texto = fudei_copilot.generar_texto_portapapeles(paquete)

        ventana = ttk.Toplevel(self.master)
        ventana.title("Copiloto FUDEI - Vista previa")
        ventana.geometry("700x600")

        texto_widget = scrolledtext.ScrolledText(ventana, wrap="word")
        texto_widget.pack(fill=BOTH, expand=True, padx=10, pady=10)
        texto_widget.insert("1.0", texto)
        texto_widget.config(state="disabled")

        botones = ttk.Frame(ventana)
        botones.pack(fill=X, padx=10, pady=(0, 10))

        def _copiar():
            if fudei_copilot.copiar_al_portapapeles(texto):
                self.update_status("Texto del FUDEI copiado al portapapeles.")
                messagebox.showinfo("Copiado", "El texto fue copiado al portapapeles.", parent=ventana)
            else:
                messagebox.showerror("Error", "No se pudo copiar al portapapeles.", parent=ventana)

        def _exportar():
            ruta = filedialog.asksaveasfilename(
                title="Exportar paquete FUDEI como JSON",
                defaultextension=".json",
                initialfile=f"FUDEI_{self.ultimo_estudiante.nombre_completo.replace(' ', '_')}.json",
                filetypes=[("Archivo JSON", "*.json"), ("Todos los archivos", "*.*")],
                parent=ventana,
            )
            if not ruta:
                return
            if fudei_copilot.exportar_json(paquete, ruta):
                self.update_status(f"Paquete FUDEI exportado a: {ruta}")
                messagebox.showinfo("Exportado", f"Paquete FUDEI exportado a:\n{ruta}", parent=ventana)
            else:
                messagebox.showerror("Error", "No se pudo exportar el paquete FUDEI a JSON.", parent=ventana)

        ttk.Button(botones, text="📋 Copiar al portapapeles", command=_copiar, bootstyle=PRIMARY).pack(side=LEFT, padx=2)
        ttk.Button(botones, text="💾 Exportar JSON", command=_exportar, bootstyle=SECONDARY).pack(side=LEFT, padx=2)
        ttk.Button(botones, text="Cerrar", command=ventana.destroy).pack(side=RIGHT, padx=2)

    def update_status(self, message):
        self.status_label.config(text=message)
        self.master.update_idletasks()

    def update_ollama_status(self, connected=False):
        if connected:
            self.ollama_status.config(text="🟢 Ollama: Conectado", bootstyle=SUCCESS)
        else:
            self.ollama_status.config(text="🔴 Ollama: Desconectado", bootstyle=DANGER)

    def focus_chat(self):
        self.chat_panel.focus_input()

    def set_selected_model(self, model_name):
        self.selected_model = model_name
        logger.info(f"Active model set to: {model_name}")

    def get_selected_model(self):
        return self.selected_model

    def on_guideline_changed(self, event=None):
        selected = self.guideline_combo.get()
        self.current_guideline = selected
        self.update_status(f"Pauta cambiada: {selected}")
        logger.info(f"Guideline selected: {selected}")

    def on_closing(self):
        if messagebox.askokcancel("Salir", "¿Desea salir de EvaluaLite?"):
            logger.info("Application closing")
            self.master.destroy()
