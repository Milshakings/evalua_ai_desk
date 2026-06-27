
from PIL import Image
import os

def crear_icono_ico(ruta_imagen_entrada, ruta_icono_salida, tamaños=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]):
    """
    Convierte una imagen a un archivo .ico con múltiples tamaños.
    """
    try:
        # Asegurarse de que el directorio de salida exista
        os.makedirs(os.path.dirname(ruta_icono_salida), exist_ok=True)
        
        img = Image.open(ruta_imagen_entrada)

        # Guardar como .ico con todos los tamaños especificados
        img.save(ruta_icono_salida, format='ICO', sizes=tamaños)
        print(f"¡Icono creado exitosamente en {ruta_icono_salida}!")

    except FileNotFoundError:
        print(f"Error: El archivo de imagen \'{ruta_imagen_entrada}\' no fue encontrado.")
    except Exception as e:
        print(f"Ocurrió un error: {e}")

# Rutas de entrada y salida
imagen_fuente = 'src/images/android-icon-192x192.png'
icono_destino = 'src/assets/icon.ico'

# Crear el icono
crear_icono_ico(imagen_fuente, icono_destino)
