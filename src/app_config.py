import os

# Get the absolute path of the project's root directory
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Define the path for the database file within the project structure
DATABASE_FILE = os.path.join(ROOT_DIR, 'data', 'evalualite.db')

# --- Ollama Configuration ---
# Define the base URL for the Ollama API server
OLLAMA_API_URL = "http://localhost:11434"

# --- Application Configuration ---
# Default theme for the application's user interface
DEFAULT_THEME = "litera"

