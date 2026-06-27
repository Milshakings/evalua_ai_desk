
# Guía de Desarrollo Local para EvaluaLite con OCR

Esta guía contiene todos los pasos, scripts y código necesarios para configurar tu entorno de desarrollo local, añadir la funcionalidad de Reconocimiento Óptico de Caracteres (OCR) y compilar la aplicación.

---

### **Paso 1: Preparar tu Entorno Local con PowerShell**

Abre **PowerShell** en tu máquina (búscalo en el menú de inicio). Navega a la carpeta donde guardas tus proyectos (ej. `C:\gitprojects\`).

```powershell
cd C:\gitprojects\
```

Copia el siguiente bloque de código completo, pégalo en PowerShell y presiona `Enter`. El script configurará automáticamente tu proyecto `evaluaaidesk`.

**Script de Configuración de PowerShell**

```powershell
# ==============================================================================
# SCRIPT DE CONFIGURACIÓN PARA EL PROYECTO EVALUALITE
# ==============================================================================
# Este script automatiza la configuración del entorno de desarrollo local.
# Se puede ejecutar de forma segura varias veces.

# --- 1. Definición de Variables ---
$ProjectName = "evaluaaidesk"
$VenvName = "venv"
Write-Host "Iniciando la configuración para el proyecto: $ProjectName"

# --- 2. Crear el Directorio del Proyecto (si no existe) ---
if (-not (Test-Path -Path $ProjectName)) {
    New-Item -ItemType Directory -Name $ProjectName
    Write-Host "Directorio del proyecto '$ProjectName' creado."
}
cd $ProjectName

# --- 3. Crear el Archivo requirements.txt con las bibliotecas CORRECTAS ---
# Incluye la URL especial para descargar la versión de PyTorch solo para CPU,
# lo que evita la descarga masiva de gigabytes de los controladores de GPU.
$requirements = @"
--extra-index-url https://download.pytorch.org/whl/cpu
certifi==2024.2.2
charset-normalizer==3.3.2
idna==3.7
Ollama==0.1.8
Pillow==10.3.0
PyInstaller==6.6.0
requests==2.31.0
urllib3==2.2.1
easyocr==1.7.1
"@
Set-Content -Path "requirements.txt" -Value $requirements
Write-Host "Archivo 'requirements.txt' creado/actualizado con éxito."

# --- 4. Crear el Entorno Virtual (si no existe) ---
if (-not (Test-Path -Path $VenvName)) {
    Write-Host "Creando entorno virtual '$VenvName'. Esto puede tardar un momento..."
    # Asumimos que python está en el PATH de Windows como 'python' o 'python3'
    try {
        python -m venv $VenvName
        Write-Host "Entorno virtual creado con éxito."
    } catch {
        Write-Error "Error al crear el entorno virtual. Asegúrate de que Python esté instalado y añadido a tu PATH."
        return
    }
}

# --- 5. Instalar las Dependencias ---
Write-Host "Instalando dependencias desde requirements.txt. Esto puede tardar varios minutos..."
Write-Host "(La descarga de PyTorch y EasyOCR es pesada, pero se hace solo una vez)."

# Ejecutamos el pip del entorno virtual directamente para evitar problemas de activación
$PipPath = ".\$VenvName\Scripts\pip.exe"
& $PipPath install -r requirements.txt

Write-Host "--------------------------------------------------------" -ForegroundColor Green
Write-Host "¡CONFIGURACIÓN COMPLETADA!" -ForegroundColor Green
Write-Host "--------------------------------------------------------"
Write-Host "Tu entorno de desarrollo local está listo."
Write-Host "1. Abre la carpeta '$ProjectName' en Visual Studio Code."
Write-Host "2. VS Code debería detectar y seleccionar automáticamente el intérprete de Python de la carpeta '$VenvName'."
Write-Host "3. Sigue las instrucciones del Paso 2 para añadir el código OCR a tu aplicación."
```

---

### **Paso 2: Añadir la Funcionalidad OCR (Prompts para tu Asistente de IA)**

Con tu entorno listo, abre la carpeta del proyecto `C:\gitprojects\evaluaaidesk` en **Visual Studio Code**. Usa los siguientes prompts con tu asistente de IA (Copilot, Gemini, etc.) para que escriba el código por ti.

#### **Prompt 1: Implementar el Procesador de Imágenes**

Copia y pega este prompt en el chat de tu asistente de IA:

> Hola, necesito añadir funcionalidad de OCR a mi aplicación. Por favor, actualiza el archivo `src/processors/image_processor.py` con el siguiente código. Crea las carpetas y el archivo si no existen. Este código utiliza `easyocr` para extraer texto de las imágenes y está optimizado para cargar el modelo de IA solo una vez.

```python
import easyocr
import threading

class ImageProcessor:
    """
    Procesa imágenes para extraer texto utilizando EasyOCR.
    Esta clase está diseñada como un singleton para evitar recargar el pesado modelo de OCR.
    """
    _instance = None
    _lock = threading.Lock()
    _reader = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super(ImageProcessor, cls).__new__(cls)
        return cls._instance

    def __init__(self, languages=['en', 'es']):
        if self._reader is None:
            print("Inicializando el modelo EasyOCR por primera vez. Esto puede tardar...")
            # Inicializa el lector con los idiomas deseados (inglés y español)
            # 'gpu=False' fuerza el uso de la CPU, asegurando la compatibilidad
            self._reader = easyocr.Reader(languages, gpu=False)
            print("Modelo EasyOCR cargado con éxito.")

    def extract_text(self, image_path: str) -> str:
        """
        Extrae todo el texto de un archivo de imagen.

        Args:
            image_path: La ruta al archivo de imagen (jpg, png, etc.).

        Returns:
            Una cadena de texto con todo el contenido extraído, con cada
            fragmento de texto detectado en una nueva línea.
        """
        if self._reader is None:
            return "Error: El lector de OCR no está inicializado."
        
        try:
            # El parámetro 'detail=0' devuelve solo el texto, no las coordenadas.
            # El parámetro 'paragraph=True' agrupa el texto en párrafos más coherentes.
            result = self._reader.readtext(image_path, detail=0, paragraph=True)
            return "\n".join(result)
        except Exception as e:
            print(f"Error durante la extracción de texto OCR: {e}")
            return f"No se pudo extraer texto de la imagen. Error: {e}"

# Instancia singleton para ser importada desde otros módulos
image_processor = ImageProcessor()
```

#### **Prompt 2: Conectar el OCR a la Interfaz Gráfica**

Ahora, dale esta segunda instrucción al asistente:

> ¡Genial! Ahora necesito que la interfaz gráfica use esa función. Por favor, modifica el archivo `src/gui/document_viewer.py` para que, al abrir un archivo de imagen, llame al procesador de OCR y muestre el texto extraído en el editor. Crea las carpetas y el archivo si no existen. Este es el código actualizado:

```python
import tkinter as tk
from tkinter import filedialog, ttk
from PIL import Image, ImageTk
import os
# Importamos la instancia singleton de nuestro procesador
from ..processors.image_processor import image_processor

class DocumentViewer(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.create_widgets()

    def create_widgets(self):
        self.text_editor = tk.Text(self, wrap="word", font=("Arial", 12))
        self.text_editor.pack(expand=True, fill="both")

    def open_document(self):
        file_path = filedialog.askopenfilename(
            filetypes=[
                ("Text Files", "*.txt"),
                ("Image Files", "*.png *.jpg *.jpeg *.bmp *.gif"),
                ("All files", "*.*")
            ]
        )
        if not file_path:
            return

        # Limpiar el editor antes de abrir un nuevo archivo
        self.text_editor.delete("1.0", tk.END)
        
        # Obtener la extensión del archivo para decidir qué hacer
        _, file_extension = os.path.splitext(file_path.lower())
        image_extensions = ['.png', '.jpg', '.jpeg', '.bmp', '.gif']

        if file_extension in image_extensions:
            # --- NUEVA LÓGICA OCR ---
            # Es una imagen, así que extraemos el texto
            self.parent.update_status(f"Extrayendo texto de la imagen: {os.path.basename(file_path)}...")
            self.parent.update() # Forzar la actualización de la GUI
            
            # Llamamos a nuestro procesador de imágenes
            extracted_text = image_processor.extract_text(file_path)
            
            self.text_editor.insert(tk.END, extracted_text)
            self.parent.update_status("Texto extraído con éxito.")
        
        elif file_extension == '.txt':
            # Es un archivo de texto, lo leemos como antes
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    self.text_editor.insert(tk.END, file.read())
                self.parent.update_status(f"Abierto: {os.path.basename(file_path)}")
            except Exception as e:
                self.parent.update_status(f"Error al abrir el archivo: {e}")
        else:
            self.parent.update_status(f"Error: Tipo de archivo '{file_extension}' no soportado.")


    def get_content(self) -> str:
        return self.text_editor.get("1.0", tk.END)

    def clear_content(self):
        self.text_editor.delete("1.0", tk.END)
```

---

### **Paso 3: Instrucciones Finales**

1.  **Requerimientos de API:** **EasyOCR** es una biblioteca 100% local. **No necesitas claves de API ni conexión a internet.** La primera vez que se ejecute, descargará los modelos de lenguaje (español e inglés) y los guardará en tu disco para usarlos sin conexión.

2.  **Probar la Aplicación:** Para ejecutar tu aplicación desde la terminal integrada de VSCode, usa el comando:
    ```powershell
    .\venv\Scripts\python.exe src/main.py
    ```
    Ve a `Archivo > Abrir` y selecciona una imagen. El texto extraído debería aparecer en el editor.

3.  **Construir el Instalador:** Cuando estés listo para empaquetar tu aplicación con la nueva función de OCR, ejecuta este comando en la terminal:
    ```powershell
    .\venv\Scripts\pyinstaller.exe --onefile --windowed --name EvaluaLite --distpath dist src/main.py
    ```
