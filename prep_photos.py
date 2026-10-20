"""
prep_photos.py

Prepares a folder of phone-camera photos (e.g. question bank pages) for
faster, more accurate reading by an AI coding agent (Antigravity, etc.)

What it does to each image:
  1. Fixes rotation based on EXIF orientation (phones often save sideways)
  2. Resizes so the longest side is at most 2200px (keeps text legible,
     cuts down file size a lot)
  3. Converts to grayscale (removes irrelevant color data, sharper text)
  4. Boosts contrast slightly (helps text edges stand out)
  5. Strips EXIF/metadata and re-saves as an optimized JPEG

Usage:
    python3 prep_photos.py /path/to/photos/folder

Output goes into a "resized" subfolder inside the folder you give it,
original files are left untouched.
"""

import os
import sys
from PIL import Image, ImageOps, ImageEnhance

MAX_DIMENSION = 2200      # long-edge cap in pixels
JPEG_QUALITY = 85         # 0-100, 85 is a good text-legibility/size tradeoff
CONTRAST_FACTOR = 1.3     # >1 increases contrast

VALID_EXTENSIONS = (".jpg", ".jpeg", ".png")

# Used automatically when you run the script with no path argument.
# Change this if your photos folder ever moves.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FOLDER = os.path.join(SCRIPT_DIR, "images_raw")


def process_image(src_path, dst_path):
    img = Image.open(src_path)
    img = ImageOps.exif_transpose(img)          # fix phone rotation
    img.thumbnail((MAX_DIMENSION, MAX_DIMENSION))
    img = img.convert("L")                      # grayscale
    img = ImageEnhance.Contrast(img).enhance(CONTRAST_FACTOR)
    img.save(dst_path, "JPEG", quality=JPEG_QUALITY, optimize=True)


def main():
    if len(sys.argv) == 2:
        src_folder = sys.argv[1]
    elif len(sys.argv) == 1:
        src_folder = DEFAULT_FOLDER
        print(f"No path given, using default folder: {src_folder}\n")
    else:
        print("Usage: python3 prep_photos.py [optional/path/to/photos/folder]")
        sys.exit(1)
    if not os.path.isdir(src_folder):
        print(f"Error: '{src_folder}' is not a folder.")
        sys.exit(1)

    # Get valid photo files and their modified times
    valid_files = []
    for fname in os.listdir(src_folder):
        if fname.lower().endswith(VALID_EXTENSIONS):
            src_path = os.path.join(src_folder, fname)
            try:
                mtime = os.path.getmtime(src_path)
            except Exception:
                mtime = 0
            valid_files.append((fname, src_path, mtime))

    if not valid_files:
        print("No .jpg/.jpeg/.png files found in that folder.")
        sys.exit(0)

    # Sort files chronologically by modification time
    valid_files.sort(key=lambda x: x[2])

    # Find the next available final_photos_N folder inside answers_writing (SCRIPT_DIR)
    idx = 1
    while True:
        dst_folder = os.path.join(SCRIPT_DIR, f"final_photos_{idx}")
        if not os.path.exists(dst_folder):
            break
        idx += 1

    os.makedirs(dst_folder, exist_ok=True)
    print(f"Creating new output directory: {dst_folder}\n")

    total_before = 0
    total_after = 0
    num_files = len(valid_files)
    padding = max(2, len(str(num_files)))

    for i, (fname, src_path, _) in enumerate(valid_files, 1):
        # Format the new filename (always .jpg)
        new_fname = f"{str(i).zfill(padding)}.jpg"
        dst_path = os.path.join(dst_folder, new_fname)

        try:
            before_size = os.path.getsize(src_path)
            process_image(src_path, dst_path)
            after_size = os.path.getsize(dst_path)

            total_before += before_size
            total_after += after_size

            print(f"{fname} -> {new_fname}: {before_size/1024:.0f} KB -> {after_size/1024:.0f} KB")
        except Exception as e:
            print(f"Skipped {fname} (error: {e})")

    if total_before > 0:
        reduction = (1 - total_after / total_before) * 100
        print(f"\nProcessed {num_files} file(s).")
        print(f"Total size: {total_before/1024/1024:.2f} MB -> {total_after/1024/1024:.2f} MB "
              f"({reduction:.1f}% smaller)")
        print(f"Output folder: {dst_folder}")


if __name__ == "__main__":
    main()
