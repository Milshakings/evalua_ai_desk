import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import PhotoImage
from PIL import Image, ImageTk
import os
from src.processors.document_processor import DocumentProcessorFactory
# Importamos la instancia singleton de nuestro procesador
from src.processors.image_processor import image_processor

class DocumentViewer(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master, padding=10)
        self.app = app
        self.text_widget = None
        self.image_label = None

    def show_document(self, file_path):
        # Clear previous content
        for widget in self.winfo_children():
            widget.destroy()

        self.text_widget = None
        self.image_label = None

        try:
            # Obtener la extensión del archivo para decidir qué hacer
            _, file_extension = os.path.splitext(file_path.lower())
            image_extensions = ['.png', '.jpg', '.jpeg', '.bmp', '.gif']

            if file_extension in image_extensions:
                # --- NUEVA LÓGICA OCR ---
                # Es una imagen, así que extraemos el texto
                if hasattr(self.app, 'update_status'):
                    self.app.update_status(f"Extrayendo texto de la imagen: {os.path.basename(file_path)}...")
                    self.app.update()  # Forzar la actualización de la GUI
                
                # Llamamos a nuestro procesador de imágenes
                extracted_text = image_processor.extract_text(file_path)
                
                self.display_text(extracted_text)
                if hasattr(self.app, 'update_status'):
                    self.app.update_status("Texto extraído con éxito.")
            else:
                # Usar el procesador de documentos para otros tipos de archivo
                factory = DocumentProcessorFactory(file_path)
                text_content = factory.extract_text()
                self.display_text(text_content)
        except Exception as e:
            self.display_text(f"Error: {e}")

    def display_text(self, text_content):
        self.text_widget = ttk.Text(self, wrap=WORD, state="normal")
        self.text_widget.insert(END, text_content)
        # self.text_widget.config(state="disabled") # Keep it editable for now
        self.text_widget.pack(fill=BOTH, expand=True)

    def show_image(self, file_path):
        try:
            img = Image.open(file_path)
            img.thumbnail((self.winfo_width(), self.winfo_height()))  # Resize for display
            photo = ImageTk.PhotoImage(img)

            self.image_label = ttk.Label(self, image=photo)
            self.image_label.image = photo  # Keep a reference
            self.image_label.pack(fill=BOTH, expand=True)
        except Exception as e:
            self.display_text(f"Error al mostrar la imagen: {e}")
            
    def clear(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.text_widget = None
        self.image_label = None
        # Re-create a blank text widget for new documents
        self.display_text("")

    def get_content(self):
        """Returns the content of the text widget."""
        if self.text_widget:
            return self.text_widget.get(1.0, END)
        return None
