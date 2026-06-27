import ttkbootstrap as ttk
from ttkbootstrap.constants import *

class ChatInterface(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=10)
        self.add_widgets()

    def add_widgets(self):
        # --- Title ---
        title_label = ttk.Label(self, text="Chat & Analysis", font=("Helvetica", 16, "bold"))
        title_label.pack(fill=X, pady=(0, 10))

        # --- History ---
        self.history_text = ttk.Text(self, wrap=WORD, state=DISABLED, height=15)
        self.history_text.pack(fill=BOTH, expand=True, pady=5)

        # --- Prompt Entry ---
        prompt_frame = ttk.Frame(self)
        prompt_frame.pack(fill=X, pady=5)

        self.prompt_entry = ttk.Entry(prompt_frame)
        self.prompt_entry.pack(side=LEFT, fill=X, expand=True, ipady=5)

        self.send_button = ttk.Button(prompt_frame, text="Send")
        self.send_button.pack(side=RIGHT, padx=(5, 0))

    def add_message(self, sender, message):
        self.history_text.config(state=NORMAL)
        self.history_text.insert(END, f"{sender}: {message}\n\n")
        self.history_text.config(state=DISABLED)
        self.history_text.see(END)

    def get_prompt(self):
        return self.prompt_entry.get()

    def clear_prompt(self):
        self.prompt_entry.delete(0, END)
