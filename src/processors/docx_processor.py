import docx

class DOCXProcessor:
    def __init__(self, file_path):
        self.file_path = file_path

    def extract_text(self):
        try:
            doc = docx.Document(self.file_path)
            text = ""
            for para in doc.paragraphs:
                text += para.text + "\n"
            return text
        except Exception as e:
            return f"Error extracting text from DOCX: {e}"
