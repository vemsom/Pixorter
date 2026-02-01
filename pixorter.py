#!/usr/bin/env python3
"""Pixorter - Organize photos by creation date (macOS native dialogs)"""

from __future__ import annotations

import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

IMAGE_EXTENSIONS = {
    # Common formats
    '.jpg', '.jpeg', '.png', '.heic', '.heif', '.tiff', '.tif', '.gif', '.bmp', '.webp',
    # RAW formats
    '.raw', '.cr2', '.cr3', '.nef', '.arw', '.orf', '.rw2', '.dng', '.raf', '.pef', '.srw', '.x3f',
    # Video
    '.mov', '.mp4', '.avi', '.mkv', '.m4v', '.mts', '.3gp',
}


def escape_applescript_string(text: str) -> str:
    """Escape special characters for AppleScript strings."""
    return text.replace('\\', '\\\\').replace('"', '\\"')


def run_applescript(script: str) -> tuple[str, int]:
    """Run AppleScript and return the result."""
    result = subprocess.run(
        ['osascript', '-e', script],
        capture_output=True,
        text=True
    )
    return result.stdout.strip(), result.returncode


def show_alert(title: str, message: str) -> None:
    """Show a macOS alert dialog."""
    safe_title = escape_applescript_string(title)
    safe_message = escape_applescript_string(message)
    script = f'display dialog "{safe_message}" with title "{safe_title}" buttons {{"OK"}} default button "OK"'
    run_applescript(script)


def show_confirm(title: str, message: str) -> bool:
    """Show a confirmation dialog. Returns True if Organize clicked."""
    safe_title = escape_applescript_string(title)
    safe_message = escape_applescript_string(message)
    script = f'display dialog "{safe_message}" with title "{safe_title}" buttons {{"Cancel", "Organize"}} default button "Organize"'
    _, code = run_applescript(script)
    return code == 0


def choose_folder() -> str | None:
    """Show native folder picker. Returns path or None."""
    script = 'POSIX path of (choose folder with prompt "Select folder containing photos")'
    result, code = run_applescript(script)
    if code != 0:
        return None
    return result


def get_creation_date(filepath: Path) -> datetime | None:
    """Get the creation date of a file."""
    try:
        stat = os.stat(filepath)
        if hasattr(stat, 'st_birthtime'):
            return datetime.fromtimestamp(stat.st_birthtime)
        else:
            return datetime.fromtimestamp(stat.st_mtime)
    except OSError:
        return None


def find_photos(folder: str) -> list[dict]:
    """Find all photos in a folder."""
    photos = []
    try:
        for filepath in Path(folder).iterdir():
            if filepath.is_file() and filepath.suffix.lower() in IMAGE_EXTENSIONS:
                date = get_creation_date(filepath)
                photos.append({
                    'path': filepath,
                    'name': filepath.name,
                    'date': date,
                    'destination': date.strftime('%Y%m%d') if date else None
                })
    except PermissionError:
        show_alert("Pixorter", "Permission denied. Cannot access this folder.")
        return []
    except OSError as e:
        show_alert("Pixorter", f"Error reading folder: {e}")
        return []

    return sorted(photos, key=lambda x: x['date'] or datetime.min)


def ask_duplicate_action(filename: str, remaining: int) -> tuple[str, bool]:
    """Ask user what to do with a duplicate file.

    Returns (action, apply_to_all) where action is 'keep', 'skip', 'overwrite', or 'cancel'.
    """
    safe_name = escape_applescript_string(filename)

    # First ask what to do
    script = f'''
    display dialog "A file named \\"{safe_name}\\" already exists.\\n({remaining} duplicates remaining)" with title "Duplicate File" buttons {{"Skip", "Keep Both", "Overwrite"}} default button "Keep Both"
    '''
    result, code = run_applescript(script)
    if code != 0:
        return "cancel", False

    if "Keep Both" in result:
        action = "keep"
    elif "Skip" in result:
        action = "skip"
    elif "Overwrite" in result:
        action = "overwrite"
    else:
        return "cancel", False

    # If more duplicates remain, ask if they want to apply to all
    if remaining > 1:
        script = f'display dialog "Apply \\"{action.title()}\\" to all remaining duplicates?" with title "Apply to All?" buttons {{"No", "Yes"}} default button "No"'
        result, code = run_applescript(script)
        apply_to_all = code == 0 and "Yes" in result
        return action, apply_to_all

    return action, False


def get_unique_filename(dest_folder: Path, filename: str) -> Path:
    """Get a unique filename by appending _1, _2, etc."""
    dest_file = dest_folder / filename
    stem = dest_file.stem
    suffix = dest_file.suffix
    counter = 1

    while dest_file.exists():
        dest_file = dest_folder / f"{stem}_{counter}{suffix}"
        counter += 1

    return dest_file


def main() -> None:
    # Choose folder
    folder = choose_folder()
    if not folder:
        return

    # Validate folder exists
    if not Path(folder).is_dir():
        show_alert("Pixorter", "Selected path is not a valid folder.")
        return

    # Find photos
    photos = find_photos(folder)

    if not photos:
        show_alert("Pixorter", "No photos found in this folder.")
        return

    # Show confirmation
    organizable = [p for p in photos if p['destination']]
    skipped = len(photos) - len(organizable)

    if skipped > 0:
        message = f"Found {len(photos)} photos.\n{len(organizable)} will be organized into date folders.\n{skipped} will be skipped (no date)."
    else:
        message = f"Found {len(photos)} photos.\nOrganize into date folders?"

    if not show_confirm("Pixorter", message):
        return

    # Organize photos
    moved = 0
    skipped_files = 0
    errors = 0
    error_messages = []
    duplicate_action_for_all = None  # Remember user's choice if they want to apply to all

    # Pre-calculate which files will be duplicates
    duplicates_remaining = 0
    for photo in photos:
        if photo['destination']:
            dest_file = Path(folder) / photo['destination'] / photo['name']
            if dest_file.exists():
                duplicates_remaining += 1

    for photo in photos:
        if not photo['destination']:
            continue

        dest_folder = Path(folder) / photo['destination']
        dest_file = dest_folder / photo['name']

        try:
            dest_folder.mkdir(exist_ok=True)

            # Handle duplicates
            if dest_file.exists():
                if duplicate_action_for_all:
                    action = duplicate_action_for_all
                else:
                    action, apply_to_all = ask_duplicate_action(photo['name'], duplicates_remaining)
                    if apply_to_all:
                        duplicate_action_for_all = action

                duplicates_remaining -= 1

                if action == "cancel":
                    break
                elif action == "skip":
                    skipped_files += 1
                    continue
                elif action == "keep":
                    dest_file = get_unique_filename(dest_folder, photo['name'])
                # "overwrite" falls through and overwrites

            shutil.move(str(photo['path']), str(dest_file))
            moved += 1
        except PermissionError:
            errors += 1
            error_messages.append(f"{photo['name']}: Permission denied")
        except OSError as e:
            errors += 1
            error_messages.append(f"{photo['name']}: {e}")

    # Show result
    msg = f"Organized {moved} photos into date folders."
    if skipped_files:
        msg += f"\n{skipped_files} duplicates skipped."
    if errors:
        msg += f"\n{errors} errors occurred."
        # Show first few errors
        if error_messages:
            msg += "\n\nErrors:\n" + "\n".join(error_messages[:5])
            if len(error_messages) > 5:
                msg += f"\n... and {len(error_messages) - 5} more"

    show_alert("Pixorter", msg)


if __name__ == "__main__":
    main()
