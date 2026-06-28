"""
Gestor de archivos y persistencia de informes (FileManager) para EvaluaLite.

Corrige el hallazgo central senalado en el informe tecnico: el boton
"Guardar" de MainWindow llamaba a un metodo propio que era un `pass` vacio,
mientras esta clase ya contenia una implementacion funcional que nunca se
invocaba. Ahora MainWindow.save_report() delega directamente en
`FileManager.save_report()` (ver gui/main_window.py), y esta implementacion
fue ampliada para:

  1. Persistir el contenido del informe en SQLite (vía DBManager), asociado
     a un Estudiante y a un Usuario (profesional responsable).
  2. Ejecutar la validacion normativa (Decreto170Validator) y mostrar el
     resultado antes de continuar.
  3. Ofrecer exportar el informe a PDF usando PDFGenerator, registrando la
     ruta exportada en la evaluacion guardada.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox

from src.database.db_manager import DBManager, DatabaseError
from src.database.models import Estudiante, Usuario, Evaluacion, RolUsuario
from src.generators.pdf_generator import PDFGenerator
from src.utils.logger import get_logger
from src.utils.validator import Decreto170Validator

logger = get_logger(__name__)


class _DialogoDatosInforme(tk.Toplevel):
    """
    Dialogo modal que recoge los datos minimos necesarios para guardar un
    informe de forma conforme al Decreto 170: identificacion del
    estudiante, diagnostico, y el/la profesional responsable.

    Se pre-rellena con los datos del ultimo estudiante/profesional usados
    en la sesion (`valores_previos`), para no pedir lo mismo en cada
    guardado durante una misma jornada de trabajo.
    """

    def __init__(self, master, valores_previos: dict | None = None):
        super().__init__(master)
        self.title("Datos del Informe")
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()

        self.resultado: dict | None = None
        valores_previos = valores_previos or {}

        contenedor = tk.Frame(self, padx=15, pady=15)
        contenedor.pack(fill="both", expand=True)

        def _fila(label_text, fila):
            tk.Label(contenedor, text=label_text, anchor="w").grid(
                row=fila, column=0, sticky="w", pady=4
            )
            entry = tk.Entry(contenedor, width=38)
            entry.grid(row=fila, column=1, pady=4, padx=(10, 0))
            return entry

        tk.Label(contenedor, text="Datos del Estudiante", font=("Helvetica", 10, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )
        self.entry_nombre_estudiante = _fila("Nombre completo *:", 1)
        self.entry_run = _fila("RUN:", 2)
        self.entry_diagnostico = _fila("Diagnóstico principal:", 3)

        tk.Label(contenedor, text="Profesional Responsable", font=("Helvetica", 10, "bold")).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(12, 8)
        )
        self.entry_nombre_profesional = _fila("Nombre completo *:", 5)

        tk.Label(contenedor, text="Rol/Profesión *:", anchor="w").grid(row=6, column=0, sticky="w", pady=4)
        self.combo_rol = tk.StringVar(value=RolUsuario.EDUCADOR_DIFERENCIAL.value)
        opciones_rol = tk.OptionMenu(contenedor, self.combo_rol, *[r.value for r in RolUsuario])
        opciones_rol.grid(row=6, column=1, sticky="w", padx=(10, 0))

        tk.Label(contenedor, text="Seguimiento", font=("Helvetica", 10, "bold")).grid(
            row=7, column=0, columnspan=2, sticky="w", pady=(12, 8)
        )
        self.entry_fecha_consentimiento = _fila("Fecha consentimiento familia (YYYY-MM-DD):", 8)
        self.entry_fecha_revaluacion = _fila("Fecha próxima revaluación (YYYY-MM-DD):", 9)

        # Pre-rellenar con valores previos de la sesion, si existen.
        self.entry_nombre_estudiante.insert(0, valores_previos.get("nombre_estudiante", ""))
        self.entry_run.insert(0, valores_previos.get("run", ""))
        self.entry_diagnostico.insert(0, valores_previos.get("diagnostico", ""))
        self.entry_nombre_profesional.insert(0, valores_previos.get("nombre_profesional", ""))
        if valores_previos.get("rol_profesional"):
            self.combo_rol.set(valores_previos["rol_profesional"])

        botones = tk.Frame(contenedor)
        botones.grid(row=10, column=0, columnspan=2, pady=(15, 0), sticky="e")
        tk.Button(botones, text="Cancelar", command=self._cancelar).pack(side="right", padx=(8, 0))
        tk.Button(botones, text="Guardar", command=self._confirmar, default="active").pack(side="right")

        self.bind("<Return>", lambda e: self._confirmar())
        self.bind("<Escape>", lambda e: self._cancelar())
        self.entry_nombre_estudiante.focus_set()

    def _confirmar(self):
        nombre_estudiante = self.entry_nombre_estudiante.get().strip()
        nombre_profesional = self.entry_nombre_profesional.get().strip()

        if not nombre_estudiante:
            messagebox.showwarning("Datos incompletos", "El nombre del estudiante es obligatorio.", parent=self)
            return
        if not nombre_profesional:
            messagebox.showwarning("Datos incompletos", "El nombre del profesional responsable es obligatorio.", parent=self)
            return

        self.resultado = {
            "nombre_estudiante": nombre_estudiante,
            "run": self.entry_run.get().strip() or None,
            "diagnostico": self.entry_diagnostico.get().strip() or None,
            "nombre_profesional": nombre_profesional,
            "rol_profesional": self.combo_rol.get(),
            "fecha_consentimiento": self.entry_fecha_consentimiento.get().strip() or None,
            "fecha_revaluacion": self.entry_fecha_revaluacion.get().strip() or None,
        }
        self.destroy()

    def _cancelar(self):
        self.resultado = None
        self.destroy()


class FileManager:
    """
    Orquesta apertura de documentos y guardado/exportacion de informes.

    `app` es la instancia de MainWindow: se usa para leer el contenido del
    chat, el modelo de IA seleccionado, la pauta aplicada, y para mostrar
    estado/mensajes en la barra de estado.
    """

    def __init__(self, app, db_manager: DBManager | None = None):
        self.app = app
        self.current_file_path = None
        self.db_manager = db_manager or DBManager()
        self.pdf_generator = PDFGenerator()
        self.validador = Decreto170Validator()
        # Recuerda los ultimos datos usados, para no volver a pedirlos en cada guardado.
        self._valores_previos: dict = {}

    # ------------------------------------------------------------------ #
    # Apertura de archivos (sin cambios funcionales respecto al original)
    # ------------------------------------------------------------------ #

    def open_file(self):
        """Opens a file dialog to select a document or image."""
        file_path = filedialog.askopenfilename(
            title="Seleccionar un documento o imagen",
            filetypes=[
                ("Todos los soportados", "*.pdf *.docx *.pptx *.png *.jpg *.jpeg"),
                ("Documentos PDF", "*.pdf"),
                ("Documentos Word", "*.docx"),
                ("Presentaciones PowerPoint", "*.pptx"),
                ("Imágenes", "*.png *.jpg *.jpeg"),
                ("Todos los archivos", "*.*"),
            ]
        )
        if file_path:
            self.current_file_path = file_path
        return file_path

    # ------------------------------------------------------------------ #
    # Guardado real del informe: BD + validacion + (opcional) PDF
    # ------------------------------------------------------------------ #

    def save_report(self):
        """
        Flujo real de guardado de un informe:

        1. Lee el contenido actual del panel de chat.
        2. Pide (o reutiliza) los datos del estudiante y del profesional
           responsable.
        3. Persiste una Evaluacion en SQLite.
        4. Ejecuta la validacion Decreto 170 y muestra el resultado.
        5. Ofrece exportar el resultado a PDF usando PDFGenerator.
        """
        contenido = ""
        if hasattr(self.app, "chat_panel") and self.app.chat_panel is not None:
            contenido = self.app.chat_panel.get_chat_content().strip()

        if not contenido:
            messagebox.showwarning(
                "Nada para guardar",
                "No hay contenido en el panel de chat/borrador para guardar todavía."
            )
            return

        dialogo = _DialogoDatosInforme(self.app, valores_previos=self._valores_previos)
        self.app.wait_window(dialogo)
        datos = dialogo.resultado
        if not datos:
            self.app.update_status("Guardado cancelado.")
            return

        self._valores_previos = datos  # Recordar para el proximo guardado de esta sesion.

        try:
            estudiante = self.db_manager.obtener_o_crear_estudiante(
                nombre_completo=datos["nombre_estudiante"], run=datos["run"]
            )
            if datos["diagnostico"] and estudiante.diagnostico_principal != datos["diagnostico"]:
                estudiante.diagnostico_principal = datos["diagnostico"]
                self.db_manager.actualizar_estudiante(estudiante)

            profesional = self.db_manager.obtener_o_crear_usuario(
                nombre_completo=datos["nombre_profesional"],
                rol=datos["rol_profesional"],
            )

            evaluacion = Evaluacion(
                estudiante_id=estudiante.id,
                contenido=contenido,
                pauta_aplicada=getattr(self.app, "current_guideline", None),
                modelo_ia_usado=self.app.get_selected_model() if hasattr(self.app, "get_selected_model") else None,
                usuario_id=profesional.id,
                fecha_consentimiento_familia=datos["fecha_consentimiento"],
                fecha_proxima_revaluacion=datos["fecha_revaluacion"],
                equipo_evaluador=[profesional.rol],
            )
            evaluacion.id = self.db_manager.crear_evaluacion(evaluacion)

        except DatabaseError as e:
            logger.error(f"Error al guardar la evaluacion en la base de datos: {e}")
            messagebox.showerror("Error de base de datos", f"No se pudo guardar el informe:\n{e}")
            self.app.update_status("Error al guardar el informe.")
            return

        self.app.update_status(f"Informe guardado en la base de datos (id={evaluacion.id}).")

        # Se guarda el contexto para que otras funciones (p.ej. Modo Copiloto FUDEI)
        # puedan reutilizar la última evaluación sin volver a consultarla.
        self.app.ultimo_estudiante = estudiante
        self.app.ultimo_profesional = profesional
        self.app.ultima_evaluacion = evaluacion

        resultado_validacion = self.validador.validar(evaluacion, estudiante, [profesional])
        if resultado_validacion.es_valido:
            self.db_manager.actualizar_estado_evaluacion(evaluacion.id, "validada")
            messagebox.showinfo("Validación Decreto 170", resultado_validacion.resumen())
        else:
            self.db_manager.actualizar_estado_evaluacion(evaluacion.id, "con_observaciones")
            messagebox.showwarning("Validación Decreto 170", resultado_validacion.resumen())

        if messagebox.askyesno("Exportar a PDF", "¿Deseas exportar este informe a PDF ahora?"):
            self._exportar_a_pdf(evaluacion, estudiante)

    def _exportar_a_pdf(self, evaluacion: Evaluacion, estudiante: Estudiante):
        nombre_sugerido = f"Informe_{estudiante.nombre_completo.replace(' ', '_')}.pdf"
        ruta_pdf = filedialog.asksaveasfilename(
            title="Guardar informe como PDF",
            defaultextension=".pdf",
            initialfile=nombre_sugerido,
            filetypes=[("Documentos PDF", "*.pdf"), ("Todos los archivos", "*.*")],
        )
        if not ruta_pdf:
            return

        exito = self.pdf_generator.generate_document_pdf(
            output_path=ruta_pdf,
            title=f"Informe de Evaluación - {estudiante.nombre_completo}",
            content=evaluacion.contenido,
            metadata={
                "Estudiante": estudiante.nombre_completo,
                "RUN": estudiante.run or "No registrado",
                "Diagnóstico": estudiante.diagnostico_principal or "No registrado",
                "Fecha de evaluación": evaluacion.fecha_evaluacion,
                "Modelo de IA utilizado": evaluacion.modelo_ia_usado or "No registrado",
            },
            include_guidelines=bool(evaluacion.pauta_aplicada),
            guideline_name=evaluacion.pauta_aplicada or "",
        )

        if exito:
            self.db_manager.actualizar_ruta_pdf(evaluacion.id, ruta_pdf)
            self.app.update_status(f"PDF exportado: {ruta_pdf}")
            messagebox.showinfo("Exportación exitosa", f"El informe se exportó correctamente a:\n{ruta_pdf}")
        else:
            self.app.update_status("Error al exportar el PDF.")
            messagebox.showerror("Error de exportación", "No se pudo generar el archivo PDF. Revisa el registro de errores.")
