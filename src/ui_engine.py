# ui_engine.py
import os
import textwrap
import tkinter as tk
import tkinter.ttk as ttk
from configparser import ConfigParser
from tkinter import filedialog, messagebox, font

import sv_ttk
from tktooltip import ToolTip

import action_handler
import project
from processing import Processing
from templates import TEMPLATES


class UIEngine:
    def __init__(self, master, config_path):
        """
        Initializes the user interface engine.

        Args:
            master: The root window of the Tkinter application.
            config_path: The path to the configuration directory.
        """
        self.master = master
        self.master.title("ScriptSculptor")

        # Read configuration files
        config = ConfigParser()
        config.read(f'{config_path}\\configuration.ini')
        self.dropdown_options = config.get('options', 'dropdown_options').split(', ')

        # Setup processing and frame order
        self.processing = Processing(config_path)
        self.frame_order = []

        self.safe_mode = tk.BooleanVar(master)

        # The theme has to be set before the widgets are created
        sv_ttk.set_theme("dark")
        self._style()

        # Calculate window dimensions and position
        window_width = 1200
        window_height = 700
        screen_width = master.winfo_screenwidth()
        screen_height = master.winfo_screenheight()
        x_coordinate = (screen_width - window_width) // 2
        y_coordinate = (screen_height - window_height) // 2
        master.geometry(f"{window_width}x{window_height}+{x_coordinate}+{y_coordinate}")

        # Create UI elements
        self._create_top_buttons_frame()
        # Bottom widgets are packed first, so a long action list cannot push them out of the window
        self._create_create_script_buttons_frame()
        self._create_preview_frame()
        self._create_script_frame()

        # Initialize selected frame
        self.selected_frame = None
        self._refresh_preview()

    @staticmethod
    def create_tooltip(string, widget, **kwargs):
        x_offset = -300
        delay = kwargs.get('delay', 0.3)
        tab_length = 4
        tooltip = textwrap.dedent(string).expandtabs(tab_length).strip()
        ToolTip(widget, msg=tooltip, delay=delay, x_offset=x_offset)

    def _style(self):
        """
        Adds the few styles the app needs on top of the Sun Valley dark theme.
        """
        style = ttk.Style()
        # Actions keep the theme's background, so that the widgets inside them blend in
        style.configure("script_frame.TFrame", padding=4)
        style.configure("selected_frame_highlight.TFrame", padding=4)
        style.configure("Selected.TLabel", foreground="#57c8ff")

    def _create_top_buttons_frame(self):
        """
        Creates and configures the frame containing buttons for adding, deleting, and changing frame styles.
        """
        tooltip_delay = 0.7

        top_buttons_frame = ttk.Frame(self.master, borderwidth=0, name="top_buttons_frame")

        newFrameButton = ttk.Button(top_buttons_frame, text="New Action", command=self._create_new_frame)
        newFrameButton.pack(side=tk.LEFT, padx=5)
        tooltip = """
        Click this button to add a new action frame.
        Each frame represents a specific action to be executed.
        Customize the settings for each action in its respective frame.
        """
        self.create_tooltip(tooltip, newFrameButton, delay=tooltip_delay)

        deleteFrameButton = ttk.Button(top_buttons_frame, text="Delete Action", command=self.delete_frame)
        deleteFrameButton.pack(side=tk.LEFT, padx=5)
        tooltip = """
        Click this button to delete the currently selected action frame.
        """
        self.create_tooltip(tooltip, deleteFrameButton, delay=tooltip_delay)

        clear_button = ttk.Button(top_buttons_frame, text="Clear All", command=self.clear_all)
        clear_button.pack(side=tk.LEFT, padx=5)
        self.create_tooltip("Delete all actions.", clear_button, delay=tooltip_delay)

        template_button = ttk.Menubutton(top_buttons_frame, text="Templates")
        menu = tk.Menu(template_button, tearoff=False)
        for name in TEMPLATES:
            menu.add_command(label=name, command=lambda template=name: self.add_template(template))
        template_button["menu"] = menu
        template_button.pack(side=tk.LEFT, padx=5)

        for text, command in (("Open Project", self.open_project), ("Save Project", self.save_project)):
            ttk.Button(top_buttons_frame, text=text, command=command).pack(side=tk.LEFT, padx=5)

        top_buttons_frame.pack(anchor="nw", pady=5, padx=5)

    def _create_script_frame(self):
        """
        Creates and configures the frame where the script content is displayed.
        """

        container = ttk.Frame(self.master, name="script_container")
        container.pack(expand=True, fill="both", padx=5)

        # A ttk.Frame cannot scroll by itself, so it is placed inside a canvas that can
        background = ttk.Style().lookup(".", "background") or "#1c1c1c"
        self.canvas = tk.Canvas(container, highlightthickness=0, height=1, background=background)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill="y")
        self.canvas.pack(side=tk.LEFT, expand=True, fill="both")

        scriptFrame = ttk.Frame(self.canvas, name="script_frame")
        window = self.canvas.create_window(0, 0, window=scriptFrame, anchor="nw")
        scriptFrame.bind("<Configure>",
                         lambda event: self.canvas.configure(scrollregion=(0, 0, event.width, event.height)))
        self.canvas.bind("<Configure>", lambda event: self.canvas.itemconfigure(window, width=event.width))
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.master.bind_all(sequence, self._on_mouse_wheel)

        self.scriptFrame = scriptFrame

    def _on_mouse_wheel(self, event):
        # Scroll only when the pointer is over the action list and the list is taller than the window
        if not str(event.widget).startswith(str(self.canvas)):
            return
        if self.scriptFrame.winfo_height() <= self.canvas.winfo_height():
            return
        up = event.num == 4 or event.delta > 0
        self.canvas.yview_scroll(-1 if up else 1, "units")

    def _scroll_to_end(self):
        self.master.update_idletasks()
        self.canvas.yview_moveto(1)

    def _create_create_script_buttons_frame(self):
        """
        Creates and configures the frame containing buttons for checking errors and creating the script.
        """

        create_script_button_frame = ttk.Frame(self.master, borderwidth=0, name="create_button_frame")

        safe_mode_button = ttk.Checkbutton(create_script_button_frame, text="Safe Mode (dry run)",
                                           variable=self.safe_mode)
        safe_mode_button.pack(side=tk.LEFT, padx=5)
        self.create_tooltip("The script only prints its commands. Nothing is run, copied or deleted.",
                            safe_mode_button)

        check_script_button = ttk.Button(create_script_button_frame, text="Check For Errors",
                                         command=lambda: self.check_for_errors())
        check_script_button.pack(side=tk.LEFT, padx=5)

        copy_script_button = ttk.Button(create_script_button_frame, text="Copy Script to Clipboard",
                                        command=lambda: self._create_script(True, copy_script_button), width=22)

        copy_script_button.pack(side=tk.LEFT, padx=5)

        create_script_button = ttk.Button(create_script_button_frame, text="Create Script File",
                                          command=lambda: self._create_script())
        create_script_button.pack(side=tk.LEFT, padx=5)

        create_script_button_frame.pack(side=tk.BOTTOM, anchor="se")

    def _create_preview_frame(self):
        """
        Creates the read-only panel that shows the script as it is being built.
        """
        preview_frame = ttk.Frame(self.master, name="preview_frame")
        ttk.Label(preview_frame, text="Script preview").pack(anchor="nw")
        self.preview = tk.Text(preview_frame, height=7, wrap="none", font=("Consolas", 11), state="disabled",
                               bg="#2b2b2b", fg="#fafafa", relief="flat")
        vertical = ttk.Scrollbar(preview_frame, orient="vertical", command=self.preview.yview)
        horizontal = ttk.Scrollbar(preview_frame, orient="horizontal", command=self.preview.xview)
        self.preview.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        horizontal.pack(side=tk.BOTTOM, fill="x")
        vertical.pack(side=tk.RIGHT, fill="y")
        self.preview.pack(fill="x")
        preview_frame.pack(side=tk.BOTTOM, fill="x", padx=5)

    def preview_lines(self):
        """
        Returns the lines of the script. An action that is not filled in yet appears as a REM comment.
        """
        lines = []
        for action in (frame.action for frame in self.frame_order):
            try:
                error = action.check_for_errors()
                if error:
                    lines.append(f"REM {action.name}: {error}")
                else:
                    commands = self._commands_of(action)
                    lines.extend(self.processing.dry_run(commands)[1:] if self.safe_mode.get() else commands)
            except (tk.TclError, ValueError):  # e.g. a number field that is empty while being typed
                lines.append(f"REM {action.name}: invalid value")
        if self.safe_mode.get() and lines:
            lines.insert(0, "@echo off")
        if lines:
            lines.append("pause")  # keeps the window open so the output can be read
        return lines

    @staticmethod
    def _commands_of(action):
        result = action.get_command_string()
        return [result] if isinstance(result, str) else result

    def _refresh_preview(self):
        text = "\n".join(self.preview_lines())
        if text != self.preview.get("1.0", "end-1c"):
            position = self.preview.xview()[0], self.preview.yview()[0]
            self.preview.configure(state="normal")
            self.preview.delete("1.0", "end")
            self.preview.insert("1.0", text)
            self.preview.configure(state="disabled")
            self.preview.xview_moveto(position[0])  # keep what the user scrolled to in view
            self.preview.yview_moveto(position[1])
        # Polling keeps every field of every action covered without wiring each one up
        self.master.after(300, self._refresh_preview)

    def delete_frame(self):

        if self.selected_frame:
            self.frame_order.remove(self.selected_frame)
            self.selected_frame.destroy()
            self.selected_frame = None
        return

    def clear_all(self):
        """
        Removes every action, after asking the user.
        """
        if self.frame_order and messagebox.askokcancel("Clear All", "Delete all actions?"):
            self._remove_all_frames()

    def _remove_all_frames(self):
        for frame in self.frame_order:
            frame.destroy()
        self.frame_order.clear()
        self.selected_frame = None

    def add_template(self, name):
        """
        Appends the actions of a template to the script, with their fields filled in.
        """
        for action_name, values in TEMPLATES[name]:
            self._add_filled_frame(action_name, values)

    def _add_filled_frame(self, action_name, values):
        self._create_new_frame(action_name)
        action = self.frame_order[-1].action
        fields = project.fields_of(action)
        for field, value in values.items():
            if field in fields:
                fields[field].set(value)
        if hasattr(action, "s_checkbox_changed"):  # enables Quiet Mode when Recursive is set
            action.s_checkbox_changed()

    def save_project(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Project", "*.json")])
        if not path:
            return
        try:
            project.save(path, [frame.action for frame in self.frame_order])
        except OSError as e:
            messagebox.showerror("Save Project", str(e))

    def open_project(self):
        path = filedialog.askopenfilename(filetypes=[("Project", "*.json")])
        if not path:
            return
        try:
            actions = project.load(path, self.dropdown_options)
        except (OSError, ValueError) as e:
            messagebox.showerror("Open Project", str(e))
            return
        if self.frame_order and not messagebox.askokcancel("Open Project", "Replace the current actions?"):
            return

        self._remove_all_frames()
        for action_name, values in actions:
            self._add_filled_frame(action_name, values)

    def _create_new_frame(self, action_name=None):
        """
        Creates a new frame within the script frame and populates it with UI elements.

        This function generates a new ttk.Frame instance with a predefined style ("script_frame.TFrame"), sets border width,
        and adjusts relief based on the `self.processing.get_relief()` method.

        It then adds the following UI elements to the new frame:

        - Label: A label displaying "Action:".
        - OptionMenu: A dropdown menu populated with options from the `self.dropdown_options` list. It utilizes a `tk.StringVar`
          to store the selected option and calls `self.handle_action_selection` when the selection changes.
        - Navigation buttons: These buttons are added using the `self.add_nav_buttons` method (implementation not shown).

        Finally, the function binds a click event to the new frame, triggering the `self.select_frame` method with the frame as an argument.
        The new frame is packed with padding, fills horizontally, and is anchored to the north.

        Additionally, it calls `self.handle_action_selection` with the default option and appends the newly created frame to the `self.frame_order` list.
        """
        newFrame = ttk.Frame(self.scriptFrame, style="script_frame.TFrame", borderwidth=1, relief="solid")

        label = ttk.Label(newFrame, text="Action:")
        label.pack(side=tk.LEFT)

        selected_action = tk.StringVar(newFrame)
        action_name = action_name or self.dropdown_options[0]
        # The third argument is the initial choice; without it the first option is left out of the menu
        action_dropdown = ttk.OptionMenu(newFrame, selected_action, action_name, *self.dropdown_options,
                                         command=lambda selected_action_value: self._handle_action_selection(
                                             selected_action_value, newFrame))
        action_dropdown.pack(side=tk.LEFT, padx=5)

        self._add_nav_buttons(newFrame)

        newFrame.bind("<Button-1>", lambda event, frame=newFrame: self._select_frame(frame))

        # Pack and handle action selection
        newFrame.pack(pady=5, padx=5, fill="x", anchor='n')
        self._handle_action_selection(action_name, newFrame)
        self.frame_order.append(newFrame)
        self._scroll_to_end()

    def _add_nav_buttons(self, master_frame):
        """
        Creates a frame containing up and down arrow buttons for navigation within the master frame.
        """
        # Arrow buttons using ttk.Button with the specified style
        button_frame = ttk.Frame(master_frame, name="navigation_frame")
        move_up_button = ttk.Button(button_frame, text="↑",
                                    command=lambda frame=master_frame: self._move_frame_up(frame), width=1)
        move_up_button.pack(side=tk.TOP)
        move_down_button = ttk.Button(button_frame, text="↓",
                                      command=lambda frame=master_frame: self._move_frame_down(frame), width=1)
        move_down_button.pack(side=tk.TOP)
        button_frame.pack(side=tk.RIGHT)
        button_frame.widgetName = "nav_button_frame"

    def _move_frame_up(self, frame):
        # Check if the frame is already at the top
        if frame not in self.frame_order or self.frame_order.index(frame) == 0:
            return

        # Get the index of the frame in the order list
        current_index = self.frame_order.index(frame)

        # Swap the frame with the one above it in the order list
        self.frame_order[current_index], self.frame_order[current_index - 1] = (
            self.frame_order[current_index - 1], self.frame_order[current_index],)

        # Repack frames based on the updated order
        self._repack_frames()

    def _move_frame_down(self, frame):
        # Check if the frame is already at the bottom
        if frame not in self.frame_order or self.frame_order.index(frame) == len(self.frame_order) - 1:
            return

        # Get the index of the frame in the order list
        current_index = self.frame_order.index(frame)

        # Swap the frame with the one below it in the order list
        self.frame_order[current_index], self.frame_order[current_index + 1] = (
            self.frame_order[current_index + 1], self.frame_order[current_index],)

        # Repack frames based on the updated order
        self._repack_frames()

    def _repack_frames(self):
        # Unpack all frames
        for frame in self.frame_order:
            frame.pack_forget()

        # Pack frames in the updated order
        for frame in self.frame_order:
            frame.pack(pady=5, padx=5, fill="x", anchor='n')

    def _handle_action_selection(self, selected_action, master_frame):
        # Destroy previous UI components
        action_handler.clear_frame(master_frame)

        # Create an instance of the selected action class
        action = action_handler.create_action(selected_action, self.dropdown_options)
        action.ui_engine = self
        action.parent_frame = master_frame
        action.build_ui()
        master_frame.action = action

        self._bind_children_click(master_frame)

    def _change_style(self, parent=None):
        if parent is None:
            parent = self.master
            relief = self.processing.cycle_relief()
        else:
            relief = self.processing.get_relief()

        # Apply relief to the parent frame
        if isinstance(parent, ttk.Frame) or isinstance(parent, tk.Frame):
            parent.configure(relief=relief)

        # Recursively apply relief to children frames
        for child in parent.winfo_children():
            self._change_style(child)

        return

    def _bind_children_click(self, widget):
        # Method to bind the click event to all children of a widget
        for child in widget.winfo_children():
            child.bind("<Button-1>", lambda event, frame=widget: self._select_frame(frame))
            self._bind_children_click(child)

    def _create_script(self, copy=False, copy_button=None):
        if self.check_for_errors(True):
            try:
                commands = []
                for action in (frame.action for frame in self.frame_order):
                    # A dry run changes nothing, so there is nothing to confirm
                    if not self.safe_mode.get() and not action.check_for_warnings():
                        return

                    commands.extend(self._commands_of(action))
                if self.safe_mode.get():
                    commands = self.processing.dry_run(commands)
                commands.append("pause")
                if not copy:
                    script_path = self.processing.save_script(commands)
                    messagebox.showinfo("Create Script", f"Script successfully created at '{script_path}'")
                else:
                    self.processing.copy_to_clipboard(commands)
                    copy_button.config(text="Copied!", state="disabled", width=22)
                    self.master.after(3000, lambda: copy_button.config(text="Copy Script to Clipboard", state="normal"))

            except Exception as e:
                messagebox.showerror("Error", str(e))
        return

    def _select_frame(self, frame):
        # Method to select a frame and highlight it with a different colored border
        if frame == self.selected_frame or frame.widgetName == "nav_button_frame":
            return
        if frame.master != self.scriptFrame:
            self._select_frame(frame.master)
            return

        if self.selected_frame:
            self.selected_frame.configure(style="script_frame.TFrame")  # Reset the previously selected frame
            self.selected_frame.winfo_children()[0].configure(style="TLabel", text="Action:")

        self.selected_frame = frame
        frame.configure(style="selected_frame_highlight.TFrame")  # Highlight the selected frame
        frame.winfo_children()[0].configure(style="Selected.TLabel", text="▶ Action:")

    def check_for_errors(self, create_call=False):
        """
        Check for errors in the script and provide appropriate user feedback.

        Parameters:
        - create_call (bool): A boolean flag indicating whether the method is called during script creation.

        Returns:
        - bool: True if no errors are found, False otherwise.

        This method checks if there are any actions in the script. If none are found, a warning is displayed,
        and the method returns False.

        It then delegates the error checking to the `processing` module, collecting any errors encountered.
        If errors are found, an error message displaying the details of each error is shown, and the method returns False.

        If no errors are found, and the method is not called during script creation (`create_call` is False),
        a confirmation dialog is presented to the user, asking if they want to proceed with script creation.
        If the user chooses to proceed, the method calls the `_create_script` method.
        """
        # Check if there are scripts at all:
        values = self.scriptFrame.children.values()
        if not values:
            messagebox.showwarning("Error Check", "No actions found.")
            return False

        errors = self.processing.check_for_errors(values)
        if errors:
            error_message = "\n\n".join(errors)
            messagebox.showerror("Error Check", error_message)
            return False
        if not errors and not create_call:
            response = messagebox.askquestion("Error Check", "No errors were found. Do you want to create the script?")
            if response == "yes":
                self._create_script()
        return True
