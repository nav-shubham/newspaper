import os
import re
import sys
import shutil
from datetime import datetime

# Set stdout to UTF-8 for Windows console support
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from pathlib import Path

# Define directories
SOURCE_DIR = str(Path.home() / "Downloads" / "Telegram Desktop")
script_dir = os.path.dirname(os.path.abspath(__file__))
DEST_DIR = os.path.join(script_dir, "Downloaded_Newspapers", "English_Papers")

# Mapping for month numbers to names
MONTH_NAMES = {
    1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'May', 6: 'Jun',
    7: 'Jul', 8: 'Aug', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dec'
}

# Mapping for month abbreviation to proper case
MONTH_ABBR = {
    'jan': 'Jan', 'feb': 'Feb', 'mar': 'Mar', 'apr': 'Apr',
    'may': 'May', 'jun': 'Jun', 'jul': 'Jul', 'aug': 'Aug',
    'sep': 'Sep', 'oct': 'Oct', 'nov': 'Nov', 'dec': 'Dec'
}

def parse_date(date_str, fmt):
    try:
        return datetime.strptime(date_str, fmt)
    except ValueError:
        return None

def process_files():
    if not os.path.exists(SOURCE_DIR):
        print(f"Error: Source directory '{SOURCE_DIR}' does not exist.")
        return

    os.makedirs(DEST_DIR, exist_ok=True)
    print(f"Scanning source: {SOURCE_DIR}")
    print(f"Destination folder: {DEST_DIR}\n")

    files = os.listdir(SOURCE_DIR)
    
    # Rules to match each paper and extract date
    rules = [
        {
            'name': 'Economic Times',
            'pattern': re.compile(r'The Economic Times_([A-Za-z]+)_(\d{4})(\d{2})(\d{2})\.pdf', re.IGNORECASE),
            'handler': lambda m: (int(m.group(4)), int(m.group(3)), int(m.group(2))), # (day, month, year)
            'target_name': lambda m: f"Economic_Times_{m.group(1).title()}"
        },
        {
            'name': 'Mint',
            'pattern': re.compile(r'Mint_LiveMint\s+([A-Za-z]+)_(\d{4})(\d{2})(\d{2})\.pdf', re.IGNORECASE),
            'handler': lambda m: (int(m.group(4)), int(m.group(3)), int(m.group(2))),
            'target_name': lambda m: f"Mint_{m.group(1).title()}"
        },
        {
            'name': 'Business Standard Full',
            'pattern': re.compile(r'Business\s+Standard\s+English_([A-Za-z]+)_(\d{4})(\d{2})(\d{2})\.pdf', re.IGNORECASE),
            'handler': lambda m: (int(m.group(4)), int(m.group(3)), int(m.group(2))),
            'target_name': lambda m: f"Business_Standard_{m.group(1).title()}"
        },
        {
            'name': 'Business Standard Short',
            'pattern': re.compile(r'BS\s+English-([A-Za-z]+)\s+(\d{1,2})-(\d{1,2})\.pdf', re.IGNORECASE),
            'handler': lambda m: (int(m.group(2)), int(m.group(3)), datetime.now().year),
            'target_name': lambda m: f"Business_Standard_{m.group(1).title()}"
        },
        {
            'name': 'Indian Express',
            'pattern': re.compile(r'IE\s*●\s*([A-Za-z]+)\s*●\s*(\d{1,2})[‹<.\-/](\d{1,2})[‹<.\-/](\d{4}).*\.pdf', re.IGNORECASE),
            'handler': lambda m: (int(m.group(2)), int(m.group(3)), int(m.group(4))),
            'target_name': lambda m: f"Indian_Express_{m.group(1).title()}"
        },
        {
            'name': 'Times of India',
            'pattern': re.compile(r'Times\s+of\s+India_([A-Za-z]+)_(\d{4})(\d{2})(\d{2})\.pdf', re.IGNORECASE),
            'handler': lambda m: (int(m.group(4)), int(m.group(3)), int(m.group(2))),
            'target_name': lambda m: f"Times_of_India_{m.group(1).title()}"
        },
        {
            'name': 'All Editorial',
            'pattern': re.compile(r'All English Editorials (\d{1,2})--(\d{1,2})\.pdf', re.IGNORECASE),
            # Month group is 2, Day group is 1. We assume current year.
            'handler': lambda m: (int(m.group(1)), int(m.group(2)), datetime.now().year),
            'target_name': lambda m: 'All_English_Editorials'
        },
        {
            'name': 'Hindu Analysis',
            'pattern': re.compile(r'The Hindu Analysis (\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})\.pdf', re.IGNORECASE),
            'handler': lambda m: (
                int(m.group(1)), 
                list(MONTH_ABBR.keys()).index(m.group(2).lower()) + 1, 
                int(m.group(3))
            ),
            'target_name': lambda m: 'The_Hindu_Analysis'
        }
    ]

    matched_count = 0
    moved_count = 0

    for filename in files:
        filepath = os.path.join(SOURCE_DIR, filename)
        if not os.path.isfile(filepath):
            continue

        for rule in rules:
            match = rule['pattern'].match(filename)
            if match:
                matched_count += 1
                try:
                    day, month, year = rule['handler'](match)
                    month_str = MONTH_NAMES.get(month, f"{month:02d}")
                    formatted_date = f"{day:02d}-{month_str}-{year}"
                    
                    target_base = rule['target_name'](match) if callable(rule['target_name']) else rule['target_name']
                    new_filename = f"{target_base}_{formatted_date}.pdf"
                    
                    # Create paper specific folder inside Downloaded_Newspapers
                    paper_dir = os.path.join(os.path.dirname(DEST_DIR), target_base)
                    os.makedirs(paper_dir, exist_ok=True)
                    dest_filepath = os.path.join(paper_dir, new_filename)
                    
                    print(f"Found: {filename}")
                    print(f"  -> Renaming to: {new_filename}")
                    
                    # Copy file (using shutil.copy2 to preserve metadata)
                    shutil.copy2(filepath, dest_filepath)
                    print(f"  -> Copied to: {dest_filepath}")
                    
                    # Delete the original from Telegram Desktop
                    os.remove(filepath)
                    print(f"  -> Removed original file from source.")
                    
                    moved_count += 1
                except Exception as e:
                    print(f"  Error processing {filename}: {e}")
                print()
                break # Move to next file
                
    print(f"Process complete. Matched {matched_count} files, successfully moved & renamed {moved_count} files.")

if __name__ == "__main__":
    process_files()
