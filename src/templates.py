"""
Ready-made scripts. Each template is a list of (action name, {field: value}) pairs.
Paths are left empty so that the user picks their own.
"""

TEMPLATES = {
    "Back Up a Folder": [
        ("Create Folder", {"recursive": True}),
        ("Copy Folder", {"copy_subdirectories": True, "copy_attributes": True}),
    ],
    "Clean Temporary Files": [
        ("Delete Files", {"destination_path": "%TEMP%", "prompt_confirmation": 2, "recursive": True}),
    ],
    "Check the Network": [
        ("Ping", {"host": "8.8.8.8"}),
        ("System Information", {}),
    ],
}
