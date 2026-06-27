from pptx import Presentation

class PPTXProcessor:
    def __init__(self, file_path):
        self.file_path = file_path

    def extract_text(self):
        try:
            prs = Presentation(self.file_path)
            text = ""
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + "\n"
            return text
        except Exception as e:
            return f"Error extracting text from PPTX: {e}"
