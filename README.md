# Pixorter

A simple macOS app to organize photos and videos by creation date.

## What it does

Pixorter scans a folder for media files and organizes them into subfolders based on their creation date using the format `YYYYMMDD`.

**Before:**
```
Photos/
  IMG_001.jpg
  IMG_002.cr2
  video.mov
```

**After:**
```
Photos/
  20240115/
    IMG_001.jpg
  20240203/
    IMG_002.cr2
    video.mov
```

## Supported formats

- **Images:** JPG, JPEG, PNG, HEIC, HEIF, TIFF, GIF, BMP, WebP
- **RAW:** CR2, CR3, NEF, ARW, ORF, RW2, DNG, RAF, PEF, SRW, X3F
- **Video:** MOV, MP4, AVI, MKV, M4V, MTS, 3GP

## Installation

1. Download or clone this repository
2. Double-click `Pixorter.app` to run

Or run from terminal:
```bash
python3 pixorter.py
```

## Usage

1. Launch Pixorter
2. Select a folder containing your photos/videos
3. Confirm the organization
4. Done!

### Duplicate handling

When a file with the same name already exists in the destination folder, you'll be prompted to:
- **Skip** - Don't move this file
- **Keep Both** - Rename with _1, _2, etc.
- **Overwrite** - Replace the existing file

You can apply your choice to all remaining duplicates.

## Requirements

- macOS (uses native AppleScript dialogs)
- Python 3.9+

## License

MIT License - feel free to use, modify, and share.
