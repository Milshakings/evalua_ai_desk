**EvaluaAI Desk – Tecnologías utilizadas y explicación**

### Tecnologías principales

**Lenguaje y framework base**  
- **Python 3**: Lenguaje de programación principal de toda la aplicación.  
- **Tkinter + ttkbootstrap**: Framework para crear la interfaz gráfica de escritorio con un diseño moderno y atractivo.

**Interfaz de usuario**  
- **ttkbootstrap** (versión 1.10.1 o superior): Motor de temas avanzado para Tkinter que ofrece componentes visuales actuales y estilos profesionales.

**Inteligencia Artificial y modelos de lenguaje**  
- **Ollama** (versión 0.1.0 o superior): Motor de inferencia de modelos de lenguaje grandes (LLM) que funciona completamente local en http://localhost:11434.  
  Permite análisis y generación de contenido con IA sin depender de servicios en la nube.

**Procesamiento de documentos**  
- **PyPDF** (versión 3.0.0 o superior): Lectura y manipulación de archivos PDF.  
- **python-docx** (versión 0.8.11 o superior): Procesamiento de documentos Microsoft Word (.docx).  
- **python-pptx** (versión 0.6.21 o superior): Procesamiento de presentaciones Microsoft PowerPoint (.pptx).  
- **ReportLab** (versión 4.0.0 o superior): Creación y generación de archivos PDF personalizados y profesionales.

**Procesamiento de imágenes y reconocimiento óptico de caracteres (OCR)**  
- **EasyOCR** (versión 1.7.1 o superior): Herramienta de OCR para extraer texto de imágenes y documentos escaneados.  
  Soporta múltiples idiomas (incluye español e inglés de forma predeterminada) y funciona en CPU sin necesidad de GPU.  
- **Pillow** (versión 10.0.0 o superior): Biblioteca para manipulación y procesamiento de imágenes.

**Almacenamiento de datos**  
- **SQLite**: Base de datos ligera local (archivo principal: evalualite.db).  
- **JSON**: Formato utilizado para configuraciones y serialización de datos.

**Gestión de base de datos**  
- **ORM personalizado**: Implementado en los archivos db_manager.py y models.py para operaciones con la base de datos.  
- Almacenamiento alternativo basado en archivos JSON.

**Herramientas de desarrollo y construcción**  
- **PowerShell**: Scripts de instalación y automatización en Windows (setup.ps1, Start-Menu.ps1).  
- **Bash**: Script de instalación multiplataforma (setup.sh).  
- **InnoSetup**: Herramienta para crear instaladores ejecutables en Windows (setup.iss).

**Estructura del proyecto**  
Arquitectura en capas bien definida:  
- Capa GUI: `src/gui/` → Componentes de la interfaz de usuario.  
- Capa IA: `src/ai/` → Gestión de modelos y Ollama.  
- Capa base de datos: `src/database/` → Persistencia de datos.  
- Capa de procesamiento: `src/processors/` → Manejo de documentos e imágenes.  
- Capa de servicios: `src/services/` → Integraciones y clientes externos.  
- Capa de configuración: `src/config/` → Ajustes y directrices.

### Características clave habilitadas por este conjunto tecnológico

- Procesamiento de IA completamente offline mediante Ollama.  
- Soporte para múltiples formatos: PDF, DOCX, PPTX e imágenes.  
- Extracción de texto desde documentos escaneados o fotos mediante OCR.  
- Aplicación de escritorio con interfaz gráfica multiplataforma.  
- Arquitectura local-first: todo el procesamiento ocurre en el equipo del usuario, sin conexión a internet.  
- Generación dinámica de reportes en PDF con formato profesional.

### Sistemas operativos compatibles

- Windows: mediante scripts PowerShell e instalador InnoSetup.  
- Linux y macOS: mediante script Bash.

### Descripción general de la aplicación

**EvaluaAI Desk** es una aplicación de escritorio que procesa, analiza y evalúa documentos de forma completamente local y privada, utilizando inteligencia artificial ejecutada en el propio computador del usuario (sin conexión a internet ni servicios en la nube).

**Objetivo principal**  
Ayudar a extraer información, analizar contenido con IA y generar reportes o evaluaciones, especialmente útil en ámbitos educativos, de certificación, revisión documental o análisis de aprendizaje.

**Funcionamiento por capas**

1. **Interfaz gráfica**  
   Ventana moderna con botones, menús, áreas de texto y selector de archivos (gracias a Tkinter + ttkbootstrap).

2. **Carga y lectura de archivos**  
   - PDF → PyPDF  
   - Word (.docx) → python-docx  
   - PowerPoint (.pptx) → python-pptx  
   - Imágenes o escaneos → EasyOCR + Pillow (extrae texto incluso de fotos o PDFs escaneados).

3. **Análisis con inteligencia artificial**  
   Ollama ejecuta modelos de lenguaje localmente (Llama 3, Mistral, Gemma, Phi-3, etc.).  
   Funciones típicas:  
   - Resumir documentos  
   - Extraer ideas principales  
   - Responder preguntas específicas  
   - Evaluar calidad (coherencia, gramática, nivel)  
   - Clasificar contenido  
   - Generar retroalimentación automática

4. **Generación de reportes**  
   Crea PDFs profesionales con ReportLab, incluyendo resultados, puntuaciones, resúmenes y comentarios de la IA.

5. **Almacenamiento local**  
   Guarda historial, configuraciones y resultados en SQLite (evalualite.db) y/o JSON. Nada se envía fuera del equipo.

**Flujo de uso típico**  
1. Abrir la aplicación.  
2. Seleccionar documento (PDF, Word, PPTX, imagen…).  
3. Extraer texto (incluyendo OCR si es necesario).  
4. Realizar consultas o evaluaciones con la IA.  
5. Generar reporte PDF con los resultados.  
6. Todo queda almacenado localmente.

**Resumen en una frase**  
EvaluaAI Desk es un analizador y evaluador inteligente de documentos offline que integra extracción de texto (con OCR), comprensión mediante IA local (Ollama) y creación de reportes PDF, todo desde una interfaz gráfica moderna y 100 % privada.  

Ideal para profesores, evaluadores, capacitadores, correctores o cualquier persona que necesite procesar y analizar documentos de texto de manera automática sin depender de la nube.
