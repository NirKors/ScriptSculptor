import os
import sys
import tkinter as tk
import unittest
from unittest import mock

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT_DIR, "src"))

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
        save.assert_called_once_with(["systeminfo", "shutdown /a"])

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


if __name__ == "__main__":
    unittest.main()
