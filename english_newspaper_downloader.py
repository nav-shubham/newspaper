import os
import re
import sys
import urllib.request
import http.cookiejar
from html.parser import HTMLParser

if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Parser to extract the list of newspapers and their target URLs from the main page
class EnglishNewspapersParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.papers = []  # List of tuples: (name, page_url)
        # State for new card-grid layout (.dep-news-card)
        self.card_div_depth = 0
        self.div_text_stack = []
        self.card_div_texts = []
        self.in_card_link = False
        # State for legacy table layout (<td> + .wptb-text-container)
        self.in_td = False
        self.in_text_container = False
        self.current_name = ""
        self.current_url = None

    @staticmethod
    def _normalize_name(text):
        name = text.replace('\xa0', ' ')
        return re.sub(r'\s+', ' ', name).strip()

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        classes = attrs_dict.get('class', '').split()

        if tag == 'div' and 'dep-news-card' in classes and self.card_div_depth == 0:
            self.card_div_depth = 1
            self.div_text_stack = [""]
            self.card_div_texts = []
            self.in_card_link = False
            self.current_url = None
            return

        if self.card_div_depth > 0:
            if tag == 'div':
                self.card_div_depth += 1
                self.div_text_stack.append("")
            elif tag == 'a':
                self.in_card_link = True
                if not self.current_url:
                    self.current_url = attrs_dict.get('href', '')
            return

        if tag == 'td':
            self.in_td = True
            self.current_name = ""
            self.current_url = None
        elif self.in_td and tag == 'div' and 'wptb-text-container' in classes:
            self.in_text_container = True
        elif self.in_td and tag == 'a':
            self.current_url = attrs_dict.get('href', '')

    def handle_endtag(self, tag):
        if self.card_div_depth > 0:
            if tag == 'a':
                self.in_card_link = False
            elif tag == 'div':
                text = self._normalize_name(self.div_text_stack.pop())
                if text:
                    self.card_div_texts.append(text)
                self.card_div_depth -= 1
                if self.card_div_depth == 0:
                    if self.card_div_texts and self.current_url:
                        # Last non-empty div inside the card holds the newspaper name (after the badge initials)
                        self.papers.append((self.card_div_texts[-1], self.current_url))
                    self.card_div_texts = []
                    self.current_url = None
                    self.in_card_link = False
            return

        if tag == 'td':
            self.in_td = False
            name = self._normalize_name(self.current_name)
            if name and self.current_url:
                self.papers.append((name, self.current_url))
            self.current_name = ""
            self.current_url = None
        elif tag == 'div':
            self.in_text_container = False

    def handle_data(self, data):
        if self.card_div_depth > 0:
            if not self.in_card_link and self.div_text_stack:
                self.div_text_stack[-1] += data
        elif self.in_td and self.in_text_container:
            self.current_name += data


# Parser to extract download dates and Google Drive links from an individual newspaper's page
class PaperEditionsParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []  # List of tuples: (date_str, drive_url, file_id)
        self.current_date = None
        self.date_pattern = re.compile(r'(\d{1,2}\s+[A-Za-z]{3}\s+\d{4})')
        self.drive_pattern = re.compile(r'(?:drive|docs)\.google\.com/(?:file/d/|open\?id=)([A-Za-z0-9_-]+)')

    def handle_starttag(self, tag, attrs):
        if tag == 'a' and self.current_date:
            attrs_dict = dict(attrs)
            href = attrs_dict.get('href', '')
            drive_match = self.drive_pattern.search(href)
            if drive_match:
                file_id = drive_match.group(1)
                # Avoid duplicates
                if not any(x[0] == self.current_date for x in self.links):
                    self.links.append((self.current_date, href, file_id))
                self.current_date = None

    def handle_data(self, data):
        data_clean = data.strip()
        match = self.date_pattern.search(data_clean)
        if match:
            self.current_date = match.group(1)


def get_html_content(url, local_fallback_file=None):
    """Fetches HTML from URL, falls back to local file if fetch fails or requested."""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    print(f"Attempting to fetch page from:\n{url}\n")
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.read().decode('utf-8', errors='ignore')
    except Exception as e:
        print(f"Network error or block encountered: {e}")
        
        # Check if local fallback is provided
        if local_fallback_file and os.path.exists(local_fallback_file):
            print(f"Falling back to local file: {local_fallback_file}\n")
            with open(local_fallback_file, 'r', encoding='utf-8') as f:
                return f.read()
                
        # Ask user for a local HTML file
        print("\nCould not connect to the live website.")
        local_path = input("Enter path to a local HTML file (or press Enter to exit): ").strip()
        if local_path and os.path.exists(local_path):
            with open(local_path, 'r', encoding='utf-8') as f:
                return f.read()
        else:
            print("Exiting...")
            sys.exit(1)


def parse_selection(user_input, total_count, date_list):
    """Parses user input range, comma separated indexes, keywords or date strings."""
    user_input = user_input.strip().lower()
    if not user_input:
        return []
    
    if user_input == 'all':
        return list(range(total_count))
        
    if user_input == 'latest':
        return [0]
        
    # Match ranges like 1-5
    range_match = re.match(r'^(\d+)\s*-\s*(\d+)$', user_input)
    if range_match:
        start = int(range_match.group(1)) - 1
        end = int(range_match.group(2)) - 1
        if 0 <= start < total_count and 0 <= end < total_count:
            step = 1 if start <= end else -1
            return list(range(start, end + step, step))
            
    # Match comma separated numbers like 1, 2, 5
    if re.match(r'^[\d\s,]+$', user_input):
        parts = [p.strip() for p in user_input.split(',')]
        indices = []
        for p in parts:
            if p:
                idx = int(p) - 1
                if 0 <= idx < total_count:
                    indices.append(idx)
        return indices
        
    # Match exact date string (case and space insensitive)
    for i, (date_str, _, _) in enumerate(date_list):
        norm_date = re.sub(r'[^a-z0-9]', '', date_str.lower())
        norm_input = re.sub(r'[^a-z0-9]', '', user_input)
        if norm_date == norm_input:
            return [i]
            
    return []


def download_file_from_gdrive(file_id, dest_path):
    """Downloads a public Google Drive file, handling confirmation warning pages."""
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    opener.addheaders = [('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')]
    
    url = f"https://drive.google.com/uc?export=download&id={file_id}"
    
    try:
        response = opener.open(url)
        content_type = response.info().get_content_type()
        
        # Check if Google Drive returned HTML (confirmation/warning or quota limit error)
        if 'text/html' in content_type:
            content = response.read()
            html_text = content.decode('utf-8', errors='ignore')
            
            # Search for confirm code
            confirm_match = re.search(r'confirm=([A-Za-z0-9_]+)', html_text)
            if not confirm_match:
                confirm_match = re.search(r'"downloadUrl"\s*:\s*"[^"]*confirm=([A-Za-z0-9_]+)', html_text)
                
            if confirm_match:
                confirm_code = confirm_match.group(1)
                download_url = f"https://drive.google.com/uc?export=download&confirm={confirm_code}&id={file_id}"
                response = opener.open(download_url)
            else:
                if "Quota exceeded" in html_text or "too many users have viewed" in html_text:
                    raise Exception("Google Drive download quota exceeded for this file.")
                raise Exception("Google Drive returned an HTML warning or error page instead of PDF.")
        
        # Retrieve size from content-length if available
        total_size = response.info().get('Content-Length')
        if total_size:
            total_size = int(total_size)
            
        block_size = 1024 * 64
        downloaded = 0
        
        # Ensure output directory exists
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        
        with open(dest_path, 'wb') as f:
            while True:
                buffer = response.read(block_size)
                if not buffer:
                    break
                downloaded += len(buffer)
                f.write(buffer)
                
                # Update progress bar
                if total_size:
                    percent = int(downloaded * 100 / total_size)
                    bar = '#' * (percent // 5) + '-' * (20 - percent // 5)
                    print(f"\r[{bar}] {percent}% ({downloaded / (1024*1024):.2f}MB / {total_size / (1024*1024):.2f}MB)", end='', flush=True)
                else:
                    print(f"\rDownloaded {downloaded / (1024*1024):.2f}MB", end='', flush=True)
            print()
            
        # Validate that we actually got a PDF file
        if os.path.exists(dest_path) and os.path.getsize(dest_path) > 0:
            with open(dest_path, 'rb') as f:
                header = f.read(4)
                if header != b'%PDF':
                    # Clean up invalid file
                    f.seek(0)
                    err_content = f.read(2048).decode('utf-8', errors='ignore')
                    os.remove(dest_path)
                    if "Quota exceeded" in err_content:
                        raise Exception("Google Drive download quota exceeded for this file.")
                    raise Exception("Downloaded content is not a valid PDF file.")
            return True
        else:
            raise Exception("Empty file downloaded.")
            
    except Exception as e:
        print(f"\nError: {e}")
        if os.path.exists(dest_path):
            try:
                os.remove(dest_path)
            except:
                pass
        return False


def select_newspapers(papers):
    """Prompts the user to select one or more newspapers from the list."""
    while True:
        print("Available English Newspapers:")
        print("-" * 50)
        for i, (name, _) in enumerate(papers, 1):
            print(f"  [{i:2d}]  {name}")
        print("-" * 50)
        print("Options: number (e.g. '4'), range (e.g. '1-3'), list (e.g. '4,14'), 'all', or name search (e.g. 'economic, mint')")
        user_choice = input("\nEnter your selection (or 'q' to quit): ").strip()
        
        if not user_choice:
            continue
        if user_choice.lower() in ['q', 'quit', 'exit']:
            print("Exiting...")
            sys.exit(0)
            
        if user_choice.lower() == 'all':
            return papers
            
        # Split by comma to handle multiple selections
        parts = [p.strip() for p in user_choice.split(',') if p.strip()]
        selected_papers = []
        invalid_found = False
        
        for part in parts:
            # Check if it's a range like 1-3
            range_match = re.match(r'^(\d+)\s*-\s*(\d+)$', part)
            if range_match:
                start = int(range_match.group(1)) - 1
                end = int(range_match.group(2)) - 1
                if 0 <= start < len(papers) and 0 <= end < len(papers):
                    step = 1 if start <= end else -1
                    for idx in range(start, end + step, step):
                        if papers[idx] not in selected_papers:
                            selected_papers.append(papers[idx])
                else:
                    print(f"Range '{part}' is out of bounds.")
                    invalid_found = True
                continue
                
            # Check if it's a single number
            try:
                idx = int(part) - 1
                if 0 <= idx < len(papers):
                    if papers[idx] not in selected_papers:
                        selected_papers.append(papers[idx])
                else:
                    print(f"Index '{part}' is out of bounds.")
                    invalid_found = True
                continue
            except ValueError:
                pass
                
            # Otherwise, treat as search query for name
            matches = []
            for name, url in papers:
                if part.lower() == name.lower():
                    matches = [(name, url)]
                    break
                elif part.lower() in name.lower():
                    matches.append((name, url))
                    
            if len(matches) == 1:
                if matches[0] not in selected_papers:
                    selected_papers.append(matches[0])
            elif len(matches) > 1:
                print(f"\nMultiple newspapers matched for query '{part}':")
                for m_idx, (name, _) in enumerate(matches, 1):
                    print(f"  [{m_idx}] {name}")
                sub_choice = input("Enter the numbers to choose (e.g. '1,2') or press Enter to skip: ").strip()
                if sub_choice:
                    sub_parts = [sp.strip() for sp in sub_choice.split(',') if sp.strip()]
                    for sp in sub_parts:
                        try:
                            s_idx = int(sp) - 1
                            if 0 <= s_idx < len(matches):
                                if matches[s_idx] not in selected_papers:
                                    selected_papers.append(matches[s_idx])
                        except ValueError:
                            pass
            else:
                print(f"No newspaper matches found for '{part}'.")
                invalid_found = True
                
        if selected_papers and not invalid_found:
            print("\nSelected Newspapers:")
            for idx, (name, _) in enumerate(selected_papers, 1):
                print(f"  {idx}. {name}")
            confirm = input("\nProceed with these selections? (Y/n): ").strip().lower()
            if confirm not in ['n', 'no']:
                return selected_papers
        elif invalid_found:
            print("Please correct your selections and try again.\n")


def main(paper_choice=None, date_choice=None):
    target_url = "https://dailyepaper.in/english-newspapers/"
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    local_sample = os.path.join(script_dir, "English Newspapers - DailyEpaper.html")
    
    # 1. Fetch and Parse main newspaper index page
    html_content = get_html_content(target_url, local_sample)
    
    main_parser = EnglishNewspapersParser()
    main_parser.feed(html_content)
    
    if not main_parser.papers:
        print("No English Newspapers found on the index page. Page format may have changed.")
        sys.exit(1)
        
    print(f"Found {len(main_parser.papers)} newspapers in the directory.\n")
    
    if paper_choice is not None:
        # Non-interactive execution mode
        if paper_choice == 'all':
            selected_papers = main_parser.papers
        else:
            selected_papers = []
            parts = [p.strip() for p in paper_choice.split(',') if p.strip()]
            for part in parts:
                for name, url in main_parser.papers:
                    if part.lower() in name.lower():
                        if (name, url) not in selected_papers:
                            selected_papers.append((name, url))
        if not selected_papers:
            print(f"No papers matching choice '{paper_choice}'")
            return
            
        g_date_choice = date_choice if date_choice else 'latest'
        
        for paper_idx, (selected_name, paper_url) in enumerate(selected_papers, 1):
            print(f"\n==================================================")
            print(f"Processing newspaper [{paper_idx}/{len(selected_papers)}]: {selected_name}")
            print(f"==================================================")
            
            paper_html = get_html_content(paper_url)
            editions_parser = PaperEditionsParser()
            editions_parser.feed(paper_html)
            
            if not editions_parser.links:
                print(f"No download editions found for {selected_name}. Skipping...")
                continue
                
            selected_indices = parse_selection(g_date_choice, len(editions_parser.links), editions_parser.links)
            if not selected_indices:
                print(f"No matching editions for date choice '{g_date_choice}'. Skipping...")
                continue
                
            clean_paper_name = re.sub(r'[^a-zA-Z0-9_]', '_', selected_name.replace(' ', '_'))
            output_dir = os.path.join(script_dir, "Downloaded_Newspapers", clean_paper_name)
            
            print(f"Selected {len(selected_indices)} file(s) for download.")
            print(f"Saving files to folder: '{output_dir}'\n")
            
            success_count = 0
            for index in selected_indices:
                date_str, drive_url, file_id = editions_parser.links[index]
                clean_date = date_str.replace(" ", "-")
                filename = f"{clean_paper_name}_{clean_date}.pdf"
                dest_path = os.path.join(output_dir, filename)
                
                print(f"Downloading {selected_name} for {date_str}...")
                success = download_file_from_gdrive(file_id, dest_path)
                if success:
                    print(f"Saved: {dest_path}\n")
                    success_count += 1
                else:
                    print(f"Failed to download for date: {date_str}\n")
            print(f"Done! Successfully downloaded {success_count}/{len(selected_indices)} files for {selected_name}.\n")
        return
    
    while True:
        # 2. Let the user select newspapers
        selected_papers = select_newspapers(main_parser.papers)
        
        # 3. Fetch editions of the FIRST newspaper to show dates as a reference
        ref_paper_name, ref_paper_url = selected_papers[0]
        print(f"\nFetching dates reference from: {ref_paper_name} ({ref_paper_url})...")
        ref_html = get_html_content(ref_paper_url)
        
        ref_parser = PaperEditionsParser()
        ref_parser.feed(ref_html)
        
        if not ref_parser.links:
            print(f"Could not load dates from {ref_paper_name}. Please run again.")
            continue
            
        # Display the reference dates
        page_size = 15
        print(f"\nAvailable Dates (referenced from {ref_paper_name}):")
        print("-" * 50)
        limit = min(page_size, len(ref_parser.links))
        for idx in range(limit):
            date_str, _, _ = ref_parser.links[idx]
            print(f"  [{idx + 1:2d}]  {date_str}")
        print("-" * 50)
        if len(ref_parser.links) > page_size:
            print(f"Showing latest {page_size} of {len(ref_parser.links)} editions.")
            
        print("\nEnter selection for dates (applies to ALL selected papers).")
        print("Options: number (e.g. '1'), range (e.g. '1-3'), list (e.g. '1,3'), exact date (e.g. '16 Jul 2026'), 'latest', or 'all'")
        global_date_choice = input("Your choice: ").strip()
        
        if not global_date_choice:
            print("No choice entered. Skipping this round.\n")
            continue
            
        if global_date_choice.lower() in ['q', 'quit', 'exit']:
            print("Exiting...")
            break
            
        # Process each selected newspaper one by one
        for paper_idx, (selected_name, paper_url) in enumerate(selected_papers, 1):
            print(f"\n==================================================")
            print(f"Processing newspaper [{paper_idx}/{len(selected_papers)}]: {selected_name}")
            print(f"==================================================")
            
            # Fetch editions page (for the first paper, we reuse the already parsed ref_parser)
            if selected_name == ref_paper_name:
                editions_parser = ref_parser
            else:
                paper_html = get_html_content(paper_url)
                editions_parser = PaperEditionsParser()
                editions_parser.feed(paper_html)
            
            if not editions_parser.links:
                print(f"No download editions found for {selected_name}. Skipping...")
                continue
                
            # Parse the choices for this specific paper
            selected_indices = parse_selection(global_date_choice, len(editions_parser.links), editions_parser.links)
            
            if not selected_indices:
                print(f"No matching editions or invalid date selection for {selected_name}. Skipping...")
                continue
                
            clean_paper_name = re.sub(r'[^a-zA-Z0-9_]', '_', selected_name.replace(' ', '_'))
            output_dir = os.path.join(script_dir, "Downloaded_Newspapers", clean_paper_name)
            
            # Download files
            print(f"Selected {len(selected_indices)} file(s) for download.")
            print(f"Saving files to folder: '{output_dir}'\n")
            
            success_count = 0
            for index in selected_indices:
                date_str, drive_url, file_id = editions_parser.links[index]
                clean_date = date_str.replace(" ", "-")
                filename = f"{clean_paper_name}_{clean_date}.pdf"
                dest_path = os.path.join(output_dir, filename)
                
                print(f"Downloading {selected_name} for {date_str}...")
                success = download_file_from_gdrive(file_id, dest_path)
                if success:
                    print(f"Saved: {dest_path}\n")
                    success_count += 1
                else:
                    print(f"Failed to download for date: {date_str}\n")
                    
            print(f"Done! Successfully downloaded {success_count}/{len(selected_indices)} files for {selected_name}.\n")
            
        next_action = input("Do you want to select other newspapers? (y/n): ").strip().lower()
        if next_action not in ['y', 'yes']:
            print("Exiting...")
            break
        print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nProgram interrupted by user. Exiting...")
        sys.exit(0)
