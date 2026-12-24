import os
import sys
import tempfile
import tkinter as tk
import unittest
from unittest import mock

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT_DIR, "src"))

from templates import TEMPLATES  # noqa: E402
from ui_engine import UIEngine  # noqa: E402


class TestUIEngine(unittest.TestCase):

    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.ui_engine = UIEngine(self.root, os.path.join(ROOT_DIR, "config"))

        # No real dialogs during tests
        patcher = mock.patch("ui_engine.messagebox")
        self.messagebox = patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        for job in self.root.tk.splitlist(self.root.tk.call("after", "info")):
            self.root.after_cancel(job)  # the preview's refresh timer
        self.root.destroy()

    def new_frame(self, action=None):
        self.ui_engine._create_new_frame()
        frame = self.ui_engine.frame_order[-1]
        if action:
            self.ui_engine._handle_action_selection(action, frame)
        return frame

    def test_create_new_frame(self):
        frame = self.new_frame()
        self.assertEqual(self.ui_engine.scriptFrame.winfo_children(), [frame])
        self.assertEqual(frame.action.name, self.ui_engine.dropdown_options[0])

    def test_delete_frame_removes_only_the_selected_one(self):
        first, second = self.new_frame(), self.new_frame()
        self.ui_engine._select_frame(first)
        self.ui_engine.delete_frame()
        self.assertEqual(self.ui_engine.frame_order, [second])

        self.ui_engine.delete_frame()  # nothing is selected now
        self.assertEqual(self.ui_engine.frame_order, [second])

    def test_handle_action_selection_replaces_the_action(self):
        frame = self.new_frame("Ping")
        self.assertEqual(frame.action.name, "Ping")

        self.ui_engine._handle_action_selection("Delete Folder", frame)
        self.assertEqual(frame.action.name, "Delete Folder")

    def test_check_for_errors_without_actions(self):
        self.assertFalse(self.ui_engine.check_for_errors(create_call=True))
        self.messagebox.showwarning.assert_called_once()

    def test_check_for_errors_reports_the_invalid_action(self):
        self.new_frame("Ping")  # no host
        self.assertFalse(self.ui_engine.check_for_errors(create_call=True))
        self.assertIn("Ping", self.messagebox.showerror.call_args[0][1])

    def test_create_script_follows_frame_order(self):
        self.new_frame("Cancel Shutdown")
        second = self.new_frame("System Information")
        self.ui_engine._move_frame_up(second)

        with mock.patch.object(self.ui_engine.processing, "save_script", return_value="script.bat") as save:
            self.ui_engine._create_script()
        save.assert_called_once_with(["systeminfo", "shutdown /a", "pause"])

    def test_clear_all_asks_first(self):
        self.new_frame()
        self.ui_engine._select_frame(self.new_frame())

        self.messagebox.askokcancel.return_value = False
        self.ui_engine.clear_all()
        self.assertEqual(len(self.ui_engine.frame_order), 2)

        self.messagebox.askokcancel.return_value = True
        self.ui_engine.clear_all()
        self.assertEqual(self.ui_engine.frame_order, [])
        self.assertIsNone(self.ui_engine.selected_frame)
        self.assertEqual(self.ui_engine.preview_lines(), [])

    def test_select_frame(self):
        first, second = self.new_frame(), self.new_frame()
        self.ui_engine._select_frame(first)
        self.ui_engine._select_frame(second)

        self.assertEqual(self.ui_engine.selected_frame, second)
        self.assertEqual(str(first.cget("style")), "script_frame.TFrame")
        self.assertEqual(str(second.cget("style")), "selected_frame_highlight.TFrame")

    def test_preview_shows_commands_and_unfinished_actions(self):
        self.new_frame("Cancel Shutdown")
        ping = self.new_frame("Ping")
        self.assertEqual(self.ui_engine.preview_lines()[0], "shutdown /a")
        self.assertTrue(self.ui_engine.preview_lines()[1].startswith("REM Ping:"))

        ping.action.host.set("example.com")
        self.ui_engine._refresh_preview()
        self.assertIn("example.com", self.ui_engine.preview.get("1.0", "end"))

    def test_safe_mode_only_echoes_and_skips_warnings(self):
        frame = self.new_frame("Delete Folder")
        frame.action.destination_path.set("C:/x")
        frame.action.recursive.set(True)
        self.ui_engine.safe_mode.set(True)
        expected = ["@echo off", 'echo [DRY RUN] rmdir /s "C:\\x"', "pause"]
        self.assertEqual(self.ui_engine.preview_lines(), expected)

        with mock.patch.object(self.ui_engine.processing, "save_script", return_value="script.bat") as save:
            self.ui_engine._create_script()
        save.assert_called_once_with(expected)
        self.messagebox.askokcancel.assert_not_called()

    def test_dry_run_escapes_what_would_still_execute(self):
        lines = self.ui_engine.processing.dry_run(['del "a" & del b "%TEMP%"'])
        self.assertEqual(lines[1], 'echo [DRY RUN] del "a" ^& del b "%%TEMP%%"')

    def test_every_template_fills_in_its_actions(self):
        for name, actions in TEMPLATES.items():
            start = len(self.ui_engine.frame_order)
            self.ui_engine.add_template(name)
            frames = self.ui_engine.frame_order[start:]
            self.assertEqual([frame.action.name for frame in frames], [action for action, _ in actions])
            for frame, (_, values) in zip(frames, actions):
                for field, value in values.items():
                    self.assertEqual(getattr(frame.action, field).get(), value)

    def test_every_action_stays_in_the_menu(self):
        menu = self.new_frame().nametowidget(self.new_frame().winfo_children()[1]["menu"])
        labels = [menu.entrycget(i, "label") for i in range(menu.index("end") + 1)]
        self.assertEqual(labels, self.ui_engine.dropdown_options)

    def test_long_action_list_can_be_scrolled(self):
        self.root.deiconify()
        for _ in range(12):
            self.new_frame()
        self.root.update()
        canvas = self.ui_engine.canvas
        self.assertGreater(self.ui_engine.scriptFrame.winfo_height(), canvas.winfo_height())
        self.assertAlmostEqual(canvas.yview()[1], 1.0)  # the newest action is in view

        canvas.yview_moveto(0)
        self.ui_engine.scriptFrame.winfo_children()[0].event_generate("<Button-5>")
        self.assertGreater(canvas.yview()[0], 0)

    def test_saved_project_reopens_with_the_same_script(self):
        for name in self.ui_engine.dropdown_options:
            self.new_frame(name)
        self.ui_engine.add_template("Back Up a Folder")
        frame = self.new_frame("Delete Folder")
        frame.action.destination_path.set("C:/x")
        frame.action.recursive.set(True)
        frame.action.quiet_mode.set(True)
        expected = self.ui_engine.preview_lines()

        with tempfile.TemporaryDirectory() as folder, mock.patch("ui_engine.filedialog") as dialog:
            path = os.path.join(folder, "project.json")
            dialog.asksaveasfilename.return_value = dialog.askopenfilename.return_value = path
            self.ui_engine.save_project()
            self.ui_engine.open_project()

        self.assertEqual(self.ui_engine.preview_lines(), expected)

    def test_opening_a_wrong_file_keeps_the_current_actions(self):
        frame = self.new_frame()
        with tempfile.TemporaryDirectory() as folder, mock.patch("ui_engine.filedialog") as dialog:
            path = os.path.join(folder, "other.json")
            with open(path, "w") as file:
                file.write('{"a": 1}')
            dialog.askopenfilename.return_value = path
            self.ui_engine.open_project()

        self.messagebox.showerror.assert_called_once()
        self.assertEqual(self.ui_engine.frame_order, [frame])


if __name__ == "__main__":
    unittest.main()
