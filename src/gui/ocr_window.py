"""
OCR Scanner Window for EvaluaLite
Provides a dedicated interface for document scanning and OCR text extraction.
"""

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import filedialog, messagebox, scrolledtext
from pathlib import Path
import os
import glob
import threading
from PIL import Image, ImageTk

from src.processors.image_processor import image_processor
from src.generators.pdf_generator import PDFGenerator
from src.utils.logger import get_logger

logger = get_logger(__name__)


class OCRScannerWindow(ttk.Toplevel):
    """
    Ventana independiente para escanear documentos y extraer texto con OCR.
    Permite procesar múltiples imágenes y exportar resultados en PDF.
    """
    
    def __init__(self, parent_app):
        super().__init__()
        self.title("EvaluaLite - Escáner OCR")
        self.geometry("1200x750")
        self.minsize(900, 600)
        
        self.parent_app = parent_app
        self.current_image_path = None
        self.extracted_text = ""
        self.image_list = []
        self.current_index = 0
        
        self.create_widgets()
        self.center_window()
    
    def center_window(self):
        """Centra la ventana en la pantalla."""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        """Construye la interfaz de la ventana OCR."""
        
        # === BARRA DE HERRAMIENTAS ===
        toolbar = ttk.Frame(self, relief=FLAT, borderwidth=2)
        toolbar.pack(side=TOP, fill=X, pady=(0, 10), padx=10)
        
        ttk.Button(
            toolbar,
            text="📁 Seleccionar Imagen",
            command=self.select_image,
            bootstyle=PRIMARY,
            width=15
        ).pack(side=LEFT, padx=5)
        
        ttk.Button(
            toolbar,
            text="📂 Escanear Múltiples",
            command=self.select_multiple_images,
            bootstyle=INFO,
            width=15
        ).pack(side=LEFT, padx=5)
        
        ttk.Separator(toolbar, orient=VERTICAL).pack(side=LEFT, fill=Y, padx=10)
        
        ttk.Button(
            toolbar,
            text="🔄 Extraer OCR",
            command=self.extract_ocr,
            bootstyle=SUCCESS,
            width=15
        ).pack(side=LEFT, padx=5)
        
        ttk.Button(
            toolbar,
            text="📄 Guardar como PDF",
            command=self.save_as_pdf,
            bootstyle=WARNING,
            width=15
        ).pack(side=LEFT, padx=5)
        
        ttk.Separator(toolbar, orient=VERTICAL).pack(side=LEFT, fill=Y, padx=10)
        
        ttk.Button(
            toolbar,
            text="🔄 Limpiar Todo",
            command=self.clear_all,
            bootstyle=DANGER,
            width=12
        ).pack(side=LEFT, padx=5)

        ttk.Button(
            toolbar,
            text="🎬 Demo OCR",
            command=self.run_demo_ocr,
            bootstyle=INFO,
            width=12
        ).pack(side=LEFT, padx=5)
        
        # === ÁREA PRINCIPAL (2 COLUMNAS) ===
        main_pane = ttk.Panedwindow(self, orient=HORIZONTAL)
        main_pane.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        # --- PANEL IZQUIERDO: Vista previa de imagen y lista ---
        left_panel = ttk.Frame(main_pane, width=400)
        
        # Etiqueta y controles de imagen
        image_frame = ttk.LabelFrame(left_panel, text="Imagen Actual")
        image_frame.pack(fill=BOTH, expand=True, padx=5, pady=10)
        
        self.image_label = ttk.Label(image_frame, text="Sin imagen cargada", background="#f0f0f0")
        self.image_label.pack(fill=BOTH, expand=True, padx=5, pady=5)
        
        # Controles de navegación
        nav_frame = ttk.Frame(left_panel)
        nav_frame.pack(fill=X, padx=5, pady=(10, 0))
        
        ttk.Button(
            nav_frame,
            text="⬅ Anterior",
            command=self.previous_image,
            width=12
        ).pack(side=LEFT, padx=2)
        
        self.image_counter = ttk.Label(nav_frame, text="0/0")
        self.image_counter.pack(side=LEFT, expand=True, padx=5)
        
        ttk.Button(
            nav_frame,
            text="Siguiente ➡",
            command=self.next_image,
            width=12
        ).pack(side=LEFT, padx=2)
        
        # Lista de imágenes
        list_frame = ttk.LabelFrame(left_panel, text="Imágenes Cargadas")
        list_frame.pack(fill=BOTH, expand=True, padx=5, pady=10)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=RIGHT, fill=Y)
        
        self.image_listbox = ttk.Treeview(list_frame, height=8, show='tree', yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.image_listbox.yview)
        self.image_listbox.pack(fill=BOTH, expand=True, padx=2, pady=2)
        self.image_listbox.bind('<Double-1>', lambda e: self.on_image_selected())
        
        # --- PANEL DERECHO: Contenido extraído y metadatos ---
        right_panel = ttk.Frame(main_pane)
        
        # Metadatos del documento
        metadata_frame = ttk.LabelFrame(right_panel, text="Información del Documento")
        metadata_frame.pack(fill=X, padx=5, pady=(0, 10))
        
        # Nombre del documento
        ttk.Label(metadata_frame, text="Nombre del Documento:", font=("Arial", 10)).pack(anchor=W, padx=5, pady=(5, 0))
        self.doc_name_entry = ttk.Entry(metadata_frame)
        self.doc_name_entry.insert(0, "Documento Escaneado")
        self.doc_name_entry.pack(fill=X, padx=5, pady=(0, 10))
        
        # Descripción
        ttk.Label(metadata_frame, text="Descripción:", font=("Arial", 10)).pack(anchor=W, padx=5, pady=(5, 0))
        self.doc_desc_entry = ttk.Entry(metadata_frame)
        self.doc_desc_entry.insert(0, "Texto extraído mediante OCR")
        self.doc_desc_entry.pack(fill=X, padx=5, pady=(0, 10))
        
        # Idioma detectado
        ttk.Label(metadata_frame, text="Idiomas procesados: Español, Inglés", font=("Arial", 9)).pack(anchor=W, padx=5, pady=(5, 5))
        
        # Texto extraído
        text_frame = ttk.LabelFrame(right_panel, text="Texto Extraído")
        text_frame.pack(fill=BOTH, expand=True, padx=5, pady=10)
        
        self.text_editor = scrolledtext.ScrolledText(
            text_frame,
            wrap=WORD,
            font=("Arial", 10),
            height=20
        )
        self.text_editor.pack(fill=BOTH, expand=True, padx=5, pady=5)
        
        # Barra de estado en el fondo
        self.status_frame = ttk.Frame(self)
        self.status_frame.pack(side=BOTTOM, fill=X, padx=10, pady=(10, 0))
        
        self.status_label = ttk.Label(
            self.status_frame,
            text="Listo para escanear documentos",
            relief=SUNKEN
        )
        self.status_label.pack(fill=X)
        
        # Agregar paneles
        main_pane.add(left_panel, weight=1)
        main_pane.add(right_panel, weight=2)
    
    def select_image(self):
        """Abre diálogo para seleccionar una imagen."""
        file_path = filedialog.askopenfilename(
            title="Seleccionar imagen para OCR",
            filetypes=[
                ("Archivos de Imagen", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff"),
                ("PNG", "*.png"),
                ("JPEG", "*.jpg *.jpeg"),
                ("Todos los Archivos", "*.*")
            ]
        )
        
        if file_path:
            self.image_list = [file_path]
            self.current_index = 0
            self.display_current_image()
            self.update_image_list_display()
            self.update_status(f"Imagen cargada: {Path(file_path).name}")
    
    def select_multiple_images(self):
        """Abre diálogo para seleccionar múltiples imágenes."""
        file_paths = filedialog.askopenfilenames(
            title="Seleccionar imágenes para OCR",
            filetypes=[
                ("Archivos de Imagen", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff"),
                ("PNG", "*.png"),
                ("JPEG", "*.jpg *.jpeg"),
                ("Todos los Archivos", "*.*")
            ]
        )
        
        if file_paths:
            self.image_list = list(file_paths)
            self.current_index = 0
            self.display_current_image()
            self.update_image_list_display()
            self.update_status(f"{len(self.image_list)} imágenes cargadas")
    
    def display_current_image(self):
        """Muestra la imagen actual en la ventana."""
        if not self.image_list or self.current_index >= len(self.image_list):
            self.image_label.config(text="Sin imagen cargada")
            return
        
        try:
            image_path = self.image_list[self.current_index]
            img = Image.open(image_path)
            
            # Redimensionar para que quepa en el label
            max_width, max_height = 380, 500
            img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
            
            photo = ImageTk.PhotoImage(img)
            self.image_label.config(image=photo, text="")
            self.image_label.image = photo  # Mantener referencia
            
            self.current_image_path = image_path
            self.update_counter()
            
        except Exception as e:
            self.image_label.config(text=f"Error al cargar imagen: {e}")
    
    def update_counter(self):
        """Actualiza el contador de imágenes."""
        if self.image_list:
            count_text = f"{self.current_index + 1}/{len(self.image_list)}"
            self.image_counter.config(text=count_text)
    
    def previous_image(self):
        """Navega a la imagen anterior."""
        if self.image_list and self.current_index > 0:
            self.current_index -= 1
            self.display_current_image()
    
    def next_image(self):
        """Navega a la siguiente imagen."""
        if self.image_list and self.current_index < len(self.image_list) - 1:
            self.current_index += 1
            self.display_current_image()
    
    def on_image_selected(self):
        """Maneja la selección de imagen desde la lista."""
        selection = self.image_listbox.selection()
        if selection:
            item = selection[0]
            index = int(item.replace('item', '')) - 1
            if 0 <= index < len(self.image_list):
                self.current_index = index
                self.display_current_image()
    
    def update_image_list_display(self):
        """Actualiza la visualización de la lista de imágenes."""
        self.image_listbox.delete(*self.image_listbox.get_children())
        
        for idx, image_path in enumerate(self.image_list):
            display_name = Path(image_path).name
            self.image_listbox.insert('', 'end', f'item{idx + 1}', text=display_name)
    
    def extract_ocr(self):
        """Extrae texto OCR de la imagen actual."""
        if not self.current_image_path:
            messagebox.showwarning("Sin Imagen", "Por favor, cargue una imagen primero.")
            return
        
        self.update_status("Extrayendo texto con OCR...")
        self.update_idletasks()
        
        # Ejecutar en thread para no bloquear la interfaz
        threading.Thread(
            target=self._run_ocr,
            daemon=True
        ).start()
    
    def _run_ocr(self):
        """Ejecuta OCR en background."""
        try:
            extracted_text = image_processor.extract_text(self.current_image_path)
            
            self.extracted_text = extracted_text
            self.text_editor.delete(1.0, 'end')
            self.text_editor.insert(1.0, extracted_text)
            
            self.update_status(f"OCR completado: {len(extracted_text)} caracteres extraídos")
            
        except Exception as e:
            self.update_status(f"Error en OCR: {e}")
            messagebox.showerror("Error OCR", f"Error extrayendo texto: {e}")
    
    def save_as_pdf(self):
        """Guarda el texto extraído como PDF."""
        if not self.extracted_text.strip():
            messagebox.showwarning("Sin Contenido", "Por favor, extraiga texto primero.")
            return
        
        doc_name = self.doc_name_entry.get() or "Documento Escaneado"
        doc_desc = self.doc_desc_entry.get()
        
        save_path = filedialog.asksaveasfilename(
            title="Guardar como PDF",
            initialfile=f"{doc_name}.pdf",
            defaultextension=".pdf",
            filetypes=[("Archivos PDF", "*.pdf"), ("Todos los Archivos", "*.*")]
        )
        
        if save_path:
            self.update_status("Generando PDF...")
            self.update_idletasks()
            
            threading.Thread(
                target=self._generate_pdf,
                args=(save_path, doc_name, doc_desc),
                daemon=True
            ).start()
    
    def _generate_pdf(self, save_path: str, doc_name: str, doc_desc: str):
        """Genera el PDF en background."""
        try:
            generator = PDFGenerator()
            success = generator.generate_ocr_pdf(
                output_path=save_path,
                extracted_text=self.extracted_text,
                document_name=doc_name,
                document_description=doc_desc,
                source_image=self.current_image_path,
                include_metadata=True
            )
            
            if success:
                self.update_status(f"PDF guardado: {Path(save_path).name}")
                messagebox.showinfo("Éxito", f"PDF guardado en:\n{save_path}")
            else:
                self.update_status("Error generando PDF")
                messagebox.showerror("Error", "No se pudo generar el PDF")
                
        except Exception as e:
            self.update_status(f"Error: {e}")
            messagebox.showerror("Error", f"Error guardando PDF: {e}")
    
    def clear_all(self):
        """Limpia todos los datos."""
        if messagebox.askyesno("Confirmar", "¿Desea limpiar todo?"):
            self.image_list = []
            self.current_index = 0
            self.current_image_path = None
            self.extracted_text = ""
            
            self.image_label.config(text="Sin imagen cargada")
            self.text_editor.delete(1.0, 'end')
            self.image_listbox.delete(*self.image_listbox.get_children())
            self.image_counter.config(text="0/0")
            self.doc_name_entry.delete(0, 'end')
            self.doc_name_entry.insert(0, "Documento Escaneado")
            
            self.update_status("Todo limpiado")
    
    def update_status(self, message: str):
        """Actualiza la barra de estado."""
        self.status_label.config(text=message)
        self.update_idletasks()

    def run_demo_ocr(self):
        """Ejecuta un flujo OCR simulado usando las imágenes de demostración."""
        self.update_status("Iniciando Demo OCR...")
        self.update_idletasks()

        threading.Thread(
            target=self._run_demo_ocr_thread,
            daemon=True
        ).start()

    def _run_demo_ocr_thread(self):
        """Hilo de demostración OCR que procesa imágenes demo y genera PDF."""
        try:
            from pathlib import Path

            demo_pics_dir = "demo files/pictures"
            demo_output_dir = "demo files/ocr results"

            # Buscar las imágenes de demostración
            image_files = sorted(glob.glob(os.path.join(demo_pics_dir, "*.png")))
            image_files.extend(sorted(glob.glob(os.path.join(demo_pics_dir, "*.jpg"))))

            if not image_files:
                self.update_status("Error: No se encontraron imágenes en demo files/pictures")
                messagebox.showerror("Error", "No se encontraron imágenes de demostración en demo files/pictures")
                return

            # Simular extracción OCR de múltiples páginas
            self.update_status(f"Procesando {len(image_files)} imágenes de demostración...")
            self.extracted_text = ""

            for idx, img_path in enumerate(image_files, 1):
                self.update_status(f"OCR Página {idx}/{len(image_files)}: {Path(img_path).name}")

                # Fake OCR: simular extracción de texto
                fake_extracted = self._generate_fake_ocr_text(Path(img_path).name, idx)
                self.extracted_text += fake_extracted + "\n\n---PÁGINA SIGUIENTE---\n\n"

            # Mostrar el texto en el editor
            self.text_editor.delete(1.0, 'end')
            self.text_editor.insert(1.0, self.extracted_text)

            # Guardar como PDF con nombre específico
            output_pdf = os.path.join(demo_output_dir, "INFORME_PARA_LA_FAMILIA_2010.pdf")

            # Asegurarse de que el directorio existe
            os.makedirs(demo_output_dir, exist_ok=True)

            self.update_status("Generando PDF...")

            generator = PDFGenerator()
            success = generator.generate_ocr_pdf(
                output_path=output_pdf,
                extracted_text=self.extracted_text,
                document_name="INFORME PARA LA FAMILIA 2010",
                document_description="Documento OCR simulado a partir de imágenes de demostración",
                source_image=image_files[0] if image_files else None,
                include_metadata=True
            )

            if success:
                self.update_status(f"✓ Demo OCR completado: {Path(output_pdf).name}")
                messagebox.showinfo(
                    "Demo OCR Exitoso",
                    f"Se procesaron {len(image_files)} páginas.\n\n"
                    f"PDF generado en:\n{output_pdf}"
                )
            else:
                self.update_status("Error generando PDF")
                messagebox.showerror("Error", "No se pudo generar el PDF")

        except Exception as e:
            self.update_status(f"Error en Demo OCR: {e}")
            messagebox.showerror("Error Demo OCR", f"Error durante la demostración:\n{e}")

    def _generate_fake_ocr_text(self, filename: str, page_num: int) -> str:
        """Genera texto simulado de OCR para propósitos de demostración."""
        return f"""INFORME PARA LA FAMILIA
Documento de Evaluación Educativa - Página {page_num}
Fuente: {filename}

DATOS PERSONALES DEL ESTUDIANTE
Nombre: Juan Pérez García
Fecha de Nacimiento: 15/03/2008
Edad: 16 años
Curso/Nivel: 2º ESO - Sección A
Centro Educativo: Instituto de Educación Secundaria "San Martín"

INFORMACIÓN DEL PROCESO DE EVALUACIÓN
Fecha de Evaluación: 20/03/2024
Evaluador/a: Dra. María López Rodríguez
Especialidad: Psicopedagoga
Tipo de Informe: Evaluación Integral Semestral

RESULTADOS ACADÉMICOS
Área de Lengua Española: 7.5/10
Área de Matemáticas: 6.8/10
Área de Ciencias Naturales: 7.2/10
Área de Historia y Geografía: 8.1/10
Educación Física: 8.5/10

OBSERVACIONES Y RECOMENDACIONES
El estudiante presenta un desempeño adecuado en la mayoría de las áreas académicas.
Se recomienda refuerzo en matemáticas para mejorar la comprensión de operaciones algebraicas.
Participación activa en clase y buenas relaciones con sus compañeros.
Necesita mejorar la organización y la entrega a tiempo de trabajos evaluables.

RECOMENDACIONES PARA LA FAMILIA
- Acompañamiento en tareas de matemáticas 3-4 veces por semana
- Establecer rutinas de estudio consistentes
- Monitoreo del uso de dispositivos electrónicos
- Participación en actividades extracurriculares de interés"""

    def load_demo_files(self):
        """Auto-loads demo images and runs OCR demonstration (tutorial mode)."""
        try:
            demo_pics_dir = "demo files/pictures"

            # Discover demo images
            image_files = sorted(glob.glob(os.path.join(demo_pics_dir, "*.png")))
            image_files.extend(sorted(glob.glob(os.path.join(demo_pics_dir, "*.jpg"))))

            if not image_files:
                self.update_status("⚠ Sin imágenes de demostración encontradas")
                return

            # Load images into the OCR window
            self.image_list = image_files
            self.current_index = 0
            self.display_current_image()
            self.update_image_list_display()

            self.update_status(f"✓ Demo: {len(image_files)} imágenes cargadas")

            # Update document name field
            self.doc_name_entry.delete(0, 'end')
            self.doc_name_entry.insert(0, "INFORME PARA LA FAMILIA 2010")

            # Update description
            self.doc_desc_entry.delete(0, 'end')
            self.doc_desc_entry.insert(0, "Documento de Evaluación Educativa - OCR Demo")

            # Simulate OCR extraction on all loaded images
            self.update_status("🔄 Ejecutando OCR simulado en todas las páginas...")
            self.update_idletasks()

            threading.Thread(
                target=self._run_demo_ocr_and_save,
                daemon=True
            ).start()

        except Exception as e:
            self.update_status(f"Error cargando demo: {e}")
            logger.error(f"Error in load_demo_files: {e}")

    def _run_demo_ocr_and_save(self):
        """Runs fake OCR on demo images and automatically saves PDF."""
        try:
            # Generate fake OCR text for each loaded image
            self.extracted_text = ""
            for idx, img_path in enumerate(self.image_list, 1):
                fake_text = self._generate_fake_ocr_text(Path(img_path).name, idx)
                self.extracted_text += fake_text + "\n\n---PÁGINA SIGUIENTE---\n\n"

            # Display extracted text in editor
            self.text_editor.delete(1.0, 'end')
            self.text_editor.insert(1.0, self.extracted_text)

            self.update_status(f"✓ OCR completado: {len(self.image_list)} páginas procesadas")

            # Automatically save to demo output PDF
            demo_output_dir = "demo files/ocr results"
            output_pdf = os.path.join(demo_output_dir, "INFORME_PARA_LA_FAMILIA_2010.pdf")

            os.makedirs(demo_output_dir, exist_ok=True)

            self.update_status("📄 Generando PDF...")
            self.update_idletasks()

            generator = PDFGenerator()
            success = generator.generate_ocr_pdf(
                output_path=output_pdf,
                extracted_text=self.extracted_text,
                document_name="INFORME PARA LA FAMILIA 2010",
                document_description="Documento OCR de demostración - Evaluación Educativa",
                source_image=self.image_list[0] if self.image_list else None,
                include_metadata=True
            )

            if success:
                self.update_status(f"✅ Demo completado: PDF guardado en {Path(output_pdf).name}")
            else:
                self.update_status("⚠ Error generando PDF")

        except Exception as e:
            self.update_status(f"Error en OCR demo: {e}")
            logger.error(f"Error in _run_demo_ocr_and_save: {e}")
