import easyocr
import threading
from typing import Tuple, List, Dict

class ImageProcessor:
    """
    Procesa imágenes para extraer texto utilizando EasyOCR.
    Esta clase está diseñada como un singleton para evitar recargar el pesado modelo de OCR.
    Usa español como idioma principal por defecto.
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

    def __init__(self, languages=['es', 'en'], use_gpu: bool = False):
        """
        Inicializa el procesador de imágenes con EasyOCR.
        
        Args:
            languages: Lista de idiomas (español por defecto primero)
            use_gpu: Usar GPU si está disponible (default: False para CPU)
        """
        if self._reader is None:
            print("Inicializando el modelo EasyOCR por primera vez. Esto puede tardar...")
            # Inicializa el lector con los idiomas deseados (español primary, inglés fallback)
            # 'gpu=False' fuerza el uso de la CPU, asegurando la compatibilidad
            self._reader = easyocr.Reader(languages, gpu=use_gpu)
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

    def extract_text_with_details(self, image_path: str) -> Tuple[str, List[Dict]]:
        """
        Extrae texto con detalles de posición y confianza.
        
        Args:
            image_path: La ruta al archivo de imagen.
            
        Returns:
            Tupla con (texto completo, lista de detalles de detección)
        """
        if self._reader is None:
            return "Error: OCR no inicializado.", []
        
        try:
            result = self._reader.readtext(image_path, detail=1)
            # result[i] = [[x1,y1],[x2,y2],[x3,y3],[x4,y4]], "text", confidence
            text_lines = [item[1] for item in result]
            full_text = "\n".join(text_lines)
            
            details = [
                {
                    "text": item[1],
                    "confidence": item[2],
                    "bbox": item[0]
                }
                for item in result
            ]
            
            return full_text, details
        except Exception as e:
            print(f"Error durante la extracción de texto OCR: {e}")
            return f"No se pudo extraer texto de la imagen. Error: {e}", []

# Instancia singleton para ser importada desde otros módulos
image_processor = ImageProcessor()
