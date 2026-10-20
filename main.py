import os
import sys
import argparse

# Enable UTF-8 output encoding for Windows terminal
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

import loksatta_downloader
import english_newspaper_downloader
import organize_newspapers
import prep_photos

BANNER = """
==================================================
        📰 Newspaper Downloader & Organizer 📰
==================================================
"""

def print_menu():
    print(BANNER)
    print("  [1] Download English Newspapers (Economic Times, Mint, FE, etc.)")
    print("  [2] Download Loksatta ePaper")
    print("  [3] Organize Newspapers from Telegram Desktop Downloads")
    print("  [4] Prep Photo Scans (Compress & Grayscale Images)")
    print("  [5] Run All (Download Latest Loksatta + English Papers + Organize)")
    print("  [q] Quit")
    print("=" * 50)

def interactive_menu():
    while True:
        print_menu()
        choice = input("\nEnter your choice (1-5, q): ").strip().lower()
        print()
        
        if choice in ['q', 'quit', 'exit']:
            print("Goodbye!")
            break
        elif choice == '1':
            english_newspaper_downloader.main()
        elif choice == '2':
            loksatta_downloader.main()
        elif choice == '3':
            organize_newspapers.process_files()
        elif choice == '4':
            folder_path = input("Enter photos folder path (or press Enter for default 'images_raw'): ").strip()
            if folder_path:
                sys.argv = ['prep_photos.py', folder_path]
            else:
                sys.argv = ['prep_photos.py']
            prep_photos.main()
        elif choice == '5':
            print("🚀 Running complete newspaper processing workflow...\n")
            print("--- Step 1: Downloading Latest Loksatta ePaper ---")
            loksatta_downloader.main(date_choice='latest')
            print("\n--- Step 2: Downloading Selected English Newspapers (Latest) ---")
            print("Enter papers to download (e.g. 'economic,mint,financial', 'all', or press Enter to skip): ")
            paper_inp = input("Papers: ").strip()
            if paper_inp:
                english_newspaper_downloader.main(paper_choice=paper_inp, date_choice='latest')
            print("\n--- Step 3: Organizing Telegram Downloads ---")
            organize_newspapers.process_files()
            print("\n✨ All operations completed!")
        else:
            print("Invalid selection. Please enter 1-5 or 'q'.\n")

def main():
    parser = argparse.ArgumentParser(
        description="Newspaper Downloader and Organizer CLI Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
               "  python main.py                           # Interactive CLI menu\n"
               "  python main.py --loksatta --date latest  # Download latest Loksatta\n"
               "  python main.py --english --paper mint    # Download Mint paper\n"
               "  python main.py --organize                # Organize Telegram downloads\n"
               "  python main.py --all                     # Run full workflow\n"
    )
    
    parser.add_argument('-e', '--english', action='store_true', help='Download English newspapers')
    parser.add_argument('-l', '--loksatta', action='store_true', help='Download Loksatta ePaper')
    parser.add_argument('-o', '--organize', action='store_true', help='Organize newspapers from Telegram Desktop downloads')
    parser.add_argument('-p', '--prep-photos', type=str, nargs='?', const='images_raw', help='Prep photo scans (optional path)')
    parser.add_argument('-a', '--all', action='store_true', help='Run full download and organize workflow')
    parser.add_argument('--paper', type=str, help='Newspaper search query/name for --english (e.g. "economic,mint" or "all")')
    parser.add_argument('--date', type=str, help='Date choice for downloading (e.g. "latest", "1", "1-3", "all")')

    # If no arguments provided, launch interactive menu
    if len(sys.argv) == 1:
        interactive_menu()
        return

    args = parser.parse_args()

    if args.all:
        print("🚀 Running complete newspaper processing workflow...\n")
        print("--- Step 1: Downloading Latest Loksatta ePaper ---")
        loksatta_downloader.main(date_choice=args.date if args.date else 'latest')
        print("\n--- Step 2: Downloading Latest English Newspapers ---")
        paper_sel = args.paper if args.paper else 'all'
        english_newspaper_downloader.main(paper_choice=paper_sel, date_choice=args.date if args.date else 'latest')
        print("\n--- Step 3: Organizing Telegram Downloads ---")
        organize_newspapers.process_files()
        print("\n✨ All operations completed!")
        return

    if args.loksatta:
        loksatta_downloader.main(date_choice=args.date)

    if args.english:
        english_newspaper_downloader.main(paper_choice=args.paper, date_choice=args.date)

    if args.organize:
        organize_newspapers.process_files()

    if args.prep_photos is not None:
        sys.argv = ['prep_photos.py', args.prep_photos]
        prep_photos.main()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nProgram interrupted by user. Exiting...")
        sys.exit(0)
