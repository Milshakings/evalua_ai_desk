import ollama

class OllamaClient:
    def __init__(self, host="http://localhost:11434"):
        self.client = ollama.Client(host=host)

    def list_models(self):
        return self.client.list()

    def pull_model(self, model_name):
        try:
            self.client.pull(model_name)
            return f"Successfully pulled model: {model_name}"
        except Exception as e:
            return f"Error pulling model {model_name}: {e}"

    def generate_response(self, model, prompt):
        try:
            response = self.client.chat(
                model=model,
                messages=[{'role': 'user', 'content': prompt}]
            )
            return response['message']['content']
        except Exception as e:
            return f"Error communicating with Ollama: {e}"
