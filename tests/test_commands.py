import os
import sys
import tempfile
import tkinter as tk
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import action_handler  # noqa: E402


class CommandTestCase(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    @staticmethod
    def action(name, **values):
        action = getattr(action_handler, name)()
        for field, value in values.items():
            getattr(action, field).set(value)
        return action

    def command(self, name, **values):
        return self.action(name, **values).get_command_string()


class TestCommands(CommandTestCase):

    def test_ping_includes_host(self):
        self.assertEqual(self.command("Ping", host=" example.com "), "ping /n 4 /l 32 example.com")

    def test_ping_rejects_missing_or_unsafe_host(self):
        for host in ("", "a b", "example.com & del x"):
            self.assertIsNotNone(self.action("Ping", host=host).check_for_errors(), host)

    def test_delete_folder_quotes_path(self):
        self.assertEqual(self.command("DeleteFolder", destination_path="C:/My Docs", recursive=True),
                         'rmdir /s "C:\\My Docs"')

    def test_delete_files_includes_read_only_and_hidden(self):
        self.assertEqual(self.command("DeleteFiles", destination_path="C:/My Docs", prompt_confirmation=1,
                                      read_only=True, hidden=True),
                         'del /p /f /a "C:\\My Docs"')

    def test_delete_files_not_excludes_attributes(self):
        self.assertEqual(self.command("DeleteFiles", destination_path="C:/x", prompt_confirmation=2,
                                      not_flag=True, read_only=True, hidden=True),
                         'del /q /a:-r-h "C:\\x"')

    def test_copy_files_handles_several_files(self):
        self.assertEqual(self.command("CopyFiles", source_path="C:/a.txt|C:/My Docs/b.txt", destination_path="D:/x"),
                         ['copy /-Y "C:\\a.txt" "D:\\x"', 'copy /-Y "C:\\My Docs\\b.txt" "D:\\x"'])

    def test_copy_folder_uses_xcopy(self):
        self.assertEqual(self.command("CopyFolder", source_path="C:/a", destination_path="D:/x",
                                      suppress_overwrite=True, copy_subdirectories=True, copy_attributes=True),
                         'xcopy /I /Y /K /S "C:\\a" "D:\\x"')

    def test_open_files_uses_backslashes(self):
        commands = self.command("OpenFiles", source_path="C:/a.txt|C:/b.txt")
        self.assertEqual(commands, ['start "" "C:\\a.txt"', 'start "" "C:\\b.txt"'])

    def test_open_folder_keeps_whole_path(self):
        self.assertEqual(self.command("OpenFolder", source_path="C:/My Docs"), ['start "" "C:\\My Docs"'])

    def test_system_information_produces_command(self):
        action = self.action("SystemInformation")
        self.assertTrue(action.check_for_warnings())
        self.assertEqual(action.get_command_string(), "systeminfo")

    def test_create_folder_has_no_switch(self):
        self.assertEqual(self.command("CreateFolder", folder_path="C:/a/b", recursive=True), 'mkdir "C:\\a\\b"')


class TestSaveScript(unittest.TestCase):

    def test_returns_full_path_of_script(self):
        sys.modules.setdefault("xerox", types.ModuleType("xerox"))  # only needed for the clipboard
        from processing import Processing

        previous = os.getcwd()
        with tempfile.TemporaryDirectory() as folder:
            os.chdir(folder)
            try:
                path = Processing.save_script(None, ["systeminfo"])
                self.assertEqual(os.path.realpath(path), os.path.realpath(os.path.join(folder, "script.bat")))
                with open(path) as script:
                    self.assertEqual(script.read(), "systeminfo\n")
            finally:
                os.chdir(previous)


if __name__ == "__main__":
    unittest.main()
