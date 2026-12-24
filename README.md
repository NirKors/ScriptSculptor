# ScriptSculptor

A desktop app for building Windows batch scripts without writing the commands by hand. Add actions, fill in their fields, watch the script update in a live preview, put them in order, then save the result as `script.bat` or copy it to the clipboard.

This is a solo project, written in Python with Tkinter. It is for Windows only.

## Actions

| Action | Generated command |
|---|---|
| Copy Files | `copy` |
| Copy Folder | `xcopy` |
| Create Folder | `mkdir` |
| Delete Files | `del` |
| Delete Folder | `rmdir` |
| Open Files / Open Folder | `start` |
| Ping | `ping` |
| Shutdown / Cancel Shutdown | `shutdown` |
| System Information | `systeminfo` |

The app checks for missing or invalid fields, and asks for confirmation before adding risky options such as a forced shutdown or a recursive delete.

**Templates** add ready-made steps: back up a folder, clean temporary files, or check the network.

**Safe mode** produces a script that only prints its commands, so you can check what it would do before running it for real.

## Running it

Requires Python 3.9 or later.

```
git clone https://github.com/NirKors/ScriptSculptor
cd ScriptSculptor
pip install -r requirements.txt
python src/main.py
```

`script.bat` is saved in the folder you run the app from. Read a generated script before running it, as deleted files cannot be recovered.

## Tests

```
python -m unittest discover tests
```

## Feedback

Bug reports and feature requests are welcome in the [issues](https://github.com/NirKors/ScriptSculptor/issues).
