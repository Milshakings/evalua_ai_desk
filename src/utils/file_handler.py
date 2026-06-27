import tkinter as tk
from tkinter import filedialog

class FileHandler:
    def __init__(self):
        # Keep a root window hidden
        self.root = tk.Tk()
        self.root.withdraw()

    def open_file_dialog(self):
        """Opens a file dialog to select a document or image."""
        file_path = filedialog.askopenfilename(
            title="Select a document or image",
            filetypes=[
                ("All Supported", "*.pdf *.docx *.pptx *.png *.jpg *.jpeg"),
                ("PDF Documents", "*.pdf"),
                ("Word Documents", "*.docx"),
                ("PowerPoint Presentations", "*.pptx"),
                ("Image Files", "*.png *.jpg *.jpeg"),
                ("All files", "*.*"),
            ]
        )
        return file_path

    def save_file_dialog(self):
        """Opens a file dialog to save a report."""
        file_path = filedialog.asksaveasfilename(
            title="Save Report As",
            defaultextension=".txt",
            filetypes=[
                ("Text Files", "*.txt"),
                ("All files", "*.*"),
            ]
        )
        return file_path
