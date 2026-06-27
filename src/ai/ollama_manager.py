import ollama
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Generator, Callable, Optional

# Configure a logger for this module
logger = logging.getLogger(__name__)

# --- Data Classes for Type Hinting ---

@dataclass
class OllamaModel:
    """A simple data class to hold information about an Ollama model."""
    name: str
    size: int
    size_gb: float = field(init=False)

    def __post_init__(self):
        """Calculate size in GB after initialization."""
        self.size_gb = self.size / (1024**3)

# --- Helper Function for Creating Chat Messages ---

def create_chat_message(role: str, content: str, images: Optional[List[str]] = None) -> Dict:
    """
    Factory function to create a consistently structured chat message.
    """
    message = {
        'role': role,
        'content': content,
    }
    if images:
        message['images'] = images
    return message

# --- Core Ollama Service Manager ---

class OllamaManager:
    """
    A wrapper class to manage interactions with the Ollama service.
    """

    REQUIRED_MODELS = ["mistral:7b", "phi3:mini"]

    def __init__(self, host: str = "http://localhost:11434"):
        """
        Initializes the OllamaManager.
        """
        self.client = ollama.Client(host=host)
        self.host = host

    def is_available(self) -> bool:
        """
        Checks if the Ollama service is running and accessible.
        """
        try:
            self.client.list()
            logger.info("Ollama service is available.")
            return True
        except Exception as e:
            logger.error(f"Ollama service not available at {self.host}. Error: {e}")
            return False

    def list_models(self) -> List[OllamaModel]:
        """
        Retrieves a list of all models available in the local Ollama registry.
        This version handles object-based responses from the ollama-python library.
        """
        try:
            response = self.client.list()
            models_data = response.get('models', [])
            
            valid_models = []
            for model_info in models_data:
                # Handle the new object-based format (e.g., ollama-python >= 0.2.0)
                # It has attributes like .model and .size
                if hasattr(model_info, 'model') and hasattr(model_info, 'size'):
                    valid_models.append(OllamaModel(name=model_info.model, size=model_info.size))
                # Fallback for the old dictionary-based format for backward compatibility
                elif isinstance(model_info, dict) and 'name' in model_info and 'size' in model_info:
                     valid_models.append(OllamaModel(name=model_info['name'], size=model_info['size']))
                else:
                    logger.warning(f"Skipping malformed model entry: {model_info!r}")
            
            return valid_models
        except Exception as e:
            logger.error(f"Failed to list Ollama models: {e}")
            return []

    def ensure_models_ready(self, progress_callback: Optional[Callable] = None) -> bool:
        """
        Checks for the presence of required models and downloads them if missing.
        """
        try:
            installed_models = {model.name for model in self.list_models()}
            for model_name in self.REQUIRED_MODELS:
                if model_name not in installed_models:
                    logger.info(f"Model '{model_name}' not found. Pulling from registry...")
                    self._pull_model(model_name, progress_callback)
                else:
                    logger.info(f"Model '{model_name}' is already installed.")
            return True
        except Exception as e:
            logger.error(f"Failed to ensure models are ready: {e}")
            return False

    def _pull_model(self, model_name: str, progress_callback: Optional[Callable] = None):
        """Helper method to pull a model and handle streaming progress."""
        total = 0
        completed = 0
        status = ""

        for progress in self.client.pull(model_name, stream=True):
            status = progress.get("status", status)
            if 'total' in progress and 'completed' in progress:
                total = progress['total']
                completed = progress['completed']
            
            if total > 0 and progress_callback:
                percent = (completed / total) * 100
                progress_callback(status, percent)
        
        logger.info(f"Finished pulling model '{model_name}'.")

    def generate(self, model_name: str, prompt: str, max_tokens: int = 2048) -> Optional[str]:
        """
        Performs a simple, non-streaming text generation.
        """
        try:
            options = ollama.Options(num_predict=max_tokens)
            response = self.client.generate(model=model_name, prompt=prompt, options=options)
            return response.get('response')
        except Exception as e:
            logger.error(f"Generation failed for model '{model_name}': {e}")
            return None

    def chat(self, model_name: str, messages: List[Dict], temperature: float = 0.8) -> Optional[str]:
        """
        Performs a non-streaming chat completion.
        """
        try:
            options = ollama.Options(temperature=temperature)
            response = self.client.chat(model=model_name, messages=messages, options=options)
            return response['message']['content']
        except Exception as e:
            logger.error(f"Chat completion failed for model '{model_name}': {e}")
            return None

    def chat_stream(self, model_name: str, messages: List[Dict], max_tokens: int = 2048) -> Generator[str, None, None]:
        """
        Performs a streaming chat completion, yielding response chunks as they arrive.
        """
        try:
            options = ollama.Options(num_predict=max_tokens)
            stream = self.client.chat(
                model=model_name, 
                messages=messages, 
                stream=True, 
                options=options
            )
            for chunk in stream:
                if chunk['message']['content']:
                    yield chunk['message']['content']
        except Exception as e:
            logger.error(f"Streaming chat failed for model '{model_name}': {e}")
            return

    def get_system_info(self) -> Dict:
        """
        Gathers and returns a dictionary of system and model information.
        """
        is_up = self.is_available()
        models_list = []
        if is_up:
            models_list = [
                {
                    'name': m.name,
                    'size': m.size,
                    'size_gb': f"{m.size_gb:.2f}"
                }
                for m in self.list_models()
            ]

        return {
            "available": is_up,
            "host": self.host,
            "models": models_list,
        }
