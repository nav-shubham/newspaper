# Newspaper Downloader & Organizer 📰

An integrated Python tool suite for downloading English & Marathi newspapers and automatically organizing downloaded newspapers from Telegram.

## Features

- 📰 **English Newspaper Downloader**: Scrapes daily editions of major English newspapers (Economic Times, Mint, Financial Express, etc.) and downloads PDFs from Google Drive.
- 🗞️ **Loksatta ePaper Downloader**: Downloads Marathi Loksatta daily e-paper editions.
- 📁 **Telegram Desktop Newspaper Organizer**: Automatically scans Telegram Desktop downloads (`C:\Users\Shubham Kadam\Downloads\Telegram Desktop`), parses dates and titles (Economic Times, Mint, Business Standard, Indian Express, Times of India, Hindu Analysis), renames them into a standard format (`<Paper>_<City>_DD-MMM-YYYY.pdf`), and moves them into organized folders.
- 📸 **Photo Prep Utility**: Compresses and converts scanned newspaper or study material photos into optimized, grayscale JPEG images.

---

## Quick Start

### 1. Interactive CLI Menu

Simply run:
```bash
python main.py
```
This presents an interactive menu to choose which downloader or organizer action to run.

---

### 2. Command Line Arguments

You can also run specific actions directly via flags:

- **Organize Telegram Downloads:**
  ```bash
  python main.py --organize
  ```
- **Download Latest Loksatta ePaper:**
  ```bash
  python main.py --loksatta --date latest
  ```
- **Download English Newspaper(s):**
  ```bash
  python main.py --english --paper mint --date latest
  ```
- **Prep Photo Scans:**
  ```bash
  python main.py --prep-photos path/to/photos
  ```
- **Run Full Automated Workflow (All):**
  ```bash
  python main.py --all
  ```

---

## Directory Structure

```
newspaper/
├── main.py                          # Main integrated CLI entry point
├── english_newspaper_downloader.py  # Downloader for English papers
├── loksatta_downloader.py           # Downloader for Loksatta paper
├── organize_newspapers.py           # Telegram Desktop organizer
├── prep_photos.py                   # Image optimization tool
└── Downloaded_Newspapers/           # Downloaded & organized PDFs
    ├── Business_Standard_Delhi/
    ├── Business_Standard_Mumbai/
    ├── Indian_Express_Mumbai/
    ├── Loksatta/
    ├── Mint_Mumbai/
    └── Times_of_India_Pune/
```
