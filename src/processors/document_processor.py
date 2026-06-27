import os
from src.processors.pdf_processor import PDFProcessor
from src.processors.docx_processor import DOCXProcessor
from src.processors.pptx_processor import PPTXProcessor
from src.processors.image_processor import ImageProcessor

class DocumentProcessorFactory:
    def __init__(self, file_path):
        self.file_path = file_path
        self.file_extension = os.path.splitext(file_path)[1].lower()

    def get_processor(self):
        if self.file_extension == ".pdf":
            return PDFProcessor(self.file_path)
        elif self.file_extension == ".docx":
            return DOCXProcessor(self.file_path)
        elif self.file_extension == ".pptx":
            return PPTXProcessor(self.file_path)
        elif self.file_extension in [".png", ".jpg", ".jpeg"]:
             return ImageProcessor(self.file_path)
        else:
            raise ValueError(f"Unsupported file type: {self.file_extension}")

    def extract_text(self):
        processor = self.get_processor()
        return processor.extract_text()

    def get_base64_encoding(self):
        if self.file_extension not in [".png", ".jpg", ".jpeg"]:
            raise ValueError("Base64 encoding is only supported for images.")
        processor = self.get_processor()
        return processor.get_base64_encoding()
