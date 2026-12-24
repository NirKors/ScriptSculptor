# ScriptSculptor

A desktop app for building Windows batch scripts without writing the commands by hand. Add actions, fill in their fields, watch the script update in a live preview, put them in order, then save the result as `script.bat` or copy it to the clipboard.

This is a solo project, written in Python with Tkinter. It is for Windows only.

![ScriptSculptor building a folder backup and a network check](docs/screenshot.png)

*Screenshot taken on Linux. The fonts and window frame differ on Windows.*

## Example

The "Back Up a Folder" template, with `C:/Users/me/Photos` as the source and `C:/Backups/Photos` as the destination, produces:

```bat
mkdir "C:\Backups\Photos"
xcopy /I /-Y /K /S "C:\Users\me\Photos" "C:\Backups\Photos"
pause
```

Every script ends with `pause`, so the window stays open until you press a key and you can read the output.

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

**Projects** can be saved and reopened later, so a script can be changed without starting over.

**Safe mode** produces a script that only prints its commands, so you can check what it would do before running it for real.

## Design choices

- **One class per action.** Each action builds its own fields, checks them and writes its own command.
- **Warnings before risk.** Forced shutdowns, overwrites and recursive or quiet deletes ask for confirmation.
- **Safe mode.** A script can be rehearsed before it is allowed to change anything.
- **Quoted paths.** Paths with spaces reach the command in one piece.

## Limitations

- Windows only.
- Safe mode shows the commands, not the files they would affect.
- There are no conditions or loops, and existing `.bat` files cannot be imported.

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

## License

Released under the [MIT License](LICENSE).
