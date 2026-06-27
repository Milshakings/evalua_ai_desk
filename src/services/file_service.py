import ttkbootstrap as ttk
from tkinter import filedialog, messagebox
from pathlib import Path

class FileManager:
    def __init__(self, app):
        self.app = app

    def open_file(self):
        """
        Opens a file dialog for the user to select a file.
        Returns the path to the selected file, or None if canceled.
        """
        file_path = filedialog.askopenfilename(
            title="Open Document",
            filetypes=[
                ("Word Documents", "*.docx"),
                ("PDF Documents", "*.pdf"),
                ("PowerPoint Presentations", "*.pptx"),
                ("Text Files", "*.txt"),
                ("Image Files", "*.png *.jpg *.jpeg"),
                ("All Files", "*.*"),
            ]
        )
        return file_path if file_path else None

    def save_report(self):
        """Saves the content of the chat panel to a text file."""
        current_file = self.app.current_file
        if not current_file:
            messagebox.showwarning("No File", "Please open a document first to create a related report.")
            return

        try:
            report_content = self.app.chat_panel.get_chat_content()
        except Exception as e:
            messagebox.showerror("Error", f"Could not get chat content: {e}")
            return
            
        if not report_content.strip():
            messagebox.showwarning("Empty Report", "There is no content in the chat to save.")
            return

        save_path = filedialog.asksaveasfilename(
            title="Save Report As",
            initialfile=f"Report for {Path(current_file).stem}.txt",
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
        )

        if save_path:
            try:
                with open(save_path, 'w', encoding='utf-8') as f:
                    f.write(f"Report for: {current_file}\n")
                    f.write("="*30 + "\n")
                    f.write(report_content)
                messagebox.showinfo("Report Saved", f"Report saved to: {save_path}")
                self.app.update_status(f"Report saved to {save_path}")
            except Exception as e:
                messagebox.showerror("Save Error", f"Failed to save report: {e}")
