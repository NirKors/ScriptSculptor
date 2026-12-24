import tkinter as tk
from tkinter import filedialog

from .copyfiles import CopyFiles


class CopyFolder(CopyFiles):

    def __init__(self):
        super().__init__()
        self.copy_subdirectories = tk.BooleanVar()
        self.copy_attributes = tk.BooleanVar()
        self.name = "Copy Folder"

    def build_ui(self):
        super().build_ui()
        self.source_button["text"] = "Select Folder"
        self.add_flag_options("Copy Subdirectories", self.copy_subdirectories)
        self.add_flag_options("Copy Attributes", self.copy_attributes)

    def select_source(self):
        file_path = filedialog.askdirectory()
        self.source_path.set(file_path)

    def get_command_string(self):
        command = "xcopy /I"  # /I: treat the destination as a folder

        if self.suppress_overwrite.get():
            command += " /Y"
        else:
            command += " /-Y"

        if self.copy_attributes.get():
            command += " /K"

        if self.copy_subdirectories.get():
            command += " /S"

        command += f" {self.windows_path(self.source_path.get())} {self.windows_path(self.destination_path.get())}"

        return command

    def create_tooltip(self):
        tooltip = """
        Initiates a folder copy operation:
        
        Paths:
        
            - Source: Choose the folder to copy using the "Select Folder" button.
            - Destination: Select the destination folder using the "Select Folder" button.
        
        Options:
        
            - Overwrite Without Asking: Replaces existing files with the same name without prompting.
            - Copy Subdirectories: Includes subfolders and their contents within the source folder.
            - Copy Attributes: Keeps file attributes, such as read-only.
        
        Warning!
        
            - Overwriting existing files without a prompt can lead to data loss. Use this option cautiously.
        """
        self.explanatory_tooltip(tooltip)
