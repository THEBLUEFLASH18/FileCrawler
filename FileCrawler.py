#!/usr/bin/env python
# File Name: FileCrawler.py
# Description: This script searches for specified keywords in various file types
#              (text and PDF) within a given directory. It logs the occurrences
#              of the keywords along with their positions in the files.
# Author: Ajay Singh
# Version: 1.0
# Date: 27-10-2024

import os
import fnmatch
import io
import zipfile
import xml.etree.ElementTree as ET

# Attempt to import necessary libraries for PDF handling
try:
    import PyPDF2
    PDF_SUPPORTED = True
except ImportError:
    PDF_SUPPORTED = False

# Optional fallback PDF parser
try:
    import pypdfium2 as pdfium
    PDFIUM_SUPPORTED = True
except ImportError:
    PDFIUM_SUPPORTED = False

# Attempt to import colorama for colored terminal output
try:
    from colorama import Fore, Style, init
    init(autoreset=True)
except ImportError:
    Fore = Style = None

# ========================== DOCX Handling ==========================
DOCX_SUPPORTED = True
DOCX_DOCUMENT_PATH = 'word/document.xml'
DOCX_NAMESPACE = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}

# ========================== Constants ==========================
OUTPUT_HEADER = "Search Results"
OUTPUT_SEPARATOR = "=" * 50 + "\n"
FILE_PATTERNS = [
    '*.txt', '*.csv', '*.log', '*.bat', '*.py', '*.java', '*.cpp', '*.c',
    '*.js', '*.html', '*.xml', '*.json', '*.md', '*.doc', '*.docx', '*.xls',
    '*.xlsx', '*.ppt', '*.pptx', '*.rtf', '*.sql', '*.yaml', '*.yml',
    '*.tsv', '*.ini', '*.config', '*.svg', '*.sh', '*.pl', '*.rb', '*.pdf'
]
INPUT_FILE = 'input.txt'
OUTPUT_FILE = 'output.txt'
DISPLAY_SUMMARY = 0  # 0 = No summary, 1 = Full summary
DIRECTORY_PROMPT = "Please enter the directory to search (leave blank to use existing): "
KEYWORDS_PROMPT = "Please enter keywords to search (separated by '--', leave blank to use existing): "
ANOTHER_SEARCH_PROMPT = "Do you want to perform another search? (y/n): "

# ========================== Error Handling ==========================
def log_error(message):
    """Log error messages in red."""
    if Fore and Style:
        print(f"{Fore.RED}Error: {message}{Style.RESET_ALL}")
    else:
        print(f"Error: {message}")

def write_and_print(out_file, message, print_to_console=True):
    """Write the message to the output file and optionally print to the console."""
    out_file.write(message + "\n")
    if print_to_console:
        print(message)

# ========================== File Search ==========================
def get_word_positions(words, search_string):
    """Return positions of search_string in a list of words."""
    return [index for index, word in enumerate(words) if word.lower() == search_string.lower()]

def search_text_file(filename, search_string):
    """Search for a string in a text file and return its line and word positions."""
    occurrences = []
    try:
        with open(filename, 'r', encoding='utf-8', errors='ignore') as file:
            for line_num, line in enumerate(file, start=1):
                words = line.split()
                positions = get_word_positions(words, search_string)
                if positions:
                    occurrences.append((line_num, positions))
    except Exception as e:
        log_error(f"Failed to read file {filename}: {e}")
    return occurrences

def search_pdf_file(filename, search_string):
    """Search for a string in a PDF file and return its page and word positions."""
    occurrences = []
    if PDF_SUPPORTED:
        try:
            with open(filename, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                if getattr(reader, "is_encrypted", False):
                    try:
                        reader.decrypt("")
                    except Exception:
                        log_error(f"Failed to read encrypted PDF file {filename}: password required.")
                        return occurrences
                page_errors = False
                for page_num, page in enumerate(reader.pages):
                    try:
                        text = page.extract_text()
                    except Exception as e:
                        page_errors = True
                        log_error(f"Failed to read page {page_num + 1} in PDF file {filename}: {e}")
                        continue
                    if text:
                        words = text.split()
                        positions = get_word_positions(words, search_string)
                        if positions:
                            occurrences.append((page_num + 1, positions))
            if not page_errors or not PDFIUM_SUPPORTED:
                return occurrences
            log_error(f"PyPDF2 had page errors in {filename}; trying pypdfium2 fallback.")
        except Exception as e:
            log_error(f"Failed to read PDF file {filename}: {e}")

    if not PDFIUM_SUPPORTED:
        if not PDF_SUPPORTED:
            log_error("PDF support is not available. Install PyPDF2 or pypdfium2.")
        return occurrences

    fallback_occurrences = []
    try:
        pdf = pdfium.PdfDocument(filename)
        for page_index in range(len(pdf)):
            try:
                page = pdf[page_index]
                textpage = page.get_textpage()
                text = textpage.get_text_range()
            except Exception as e:
                log_error(
                    f"Failed to read page {page_index + 1} in PDF file {filename}: {e}"
                )
                continue
            if text:
                words = text.split()
                positions = get_word_positions(words, search_string)
                if positions:
                    fallback_occurrences.append((page_index + 1, positions))
        pdf.close()
    except Exception as e:
        log_error(f"Failed to read PDF file {filename} with pypdfium2: {e}")
    return fallback_occurrences or occurrences

def extract_docx_paragraphs(filename):
    """Extract paragraph text from a DOCX file using standard libraries."""
    paragraphs = []
    try:
        with zipfile.ZipFile(filename) as docx_zip:
            if DOCX_DOCUMENT_PATH not in docx_zip.namelist():
                return paragraphs
            with docx_zip.open(DOCX_DOCUMENT_PATH) as xml_file:
                tree = ET.parse(xml_file)
                root = tree.getroot()
                for para in root.findall('.//w:p', DOCX_NAMESPACE):
                    texts = [node.text for node in para.findall('.//w:t', DOCX_NAMESPACE) if node.text]
                    if texts:
                        paragraphs.append(' '.join(texts))
    except Exception as e:
        log_error(f"Failed to read DOCX file {filename}: {e}")
    return paragraphs

def search_docx_file(filename, search_string):
    """Search for a string in a DOCX file and return its line and word positions."""
    occurrences = []
    if not DOCX_SUPPORTED:
        log_error("DOCX support is not available.")
        return occurrences

    paragraphs = extract_docx_paragraphs(filename)
    for line_num, line in enumerate(paragraphs, start=1):
        words = line.split()
        positions = get_word_positions(words, search_string)
        if positions:
            occurrences.append((line_num, positions))
    return occurrences

def search_files_in_stream(directory, search_strings, out_file, print_to_console=True):
    """Search for strings in all readable files in the specified directory."""
    files_searched = []
    matched_directories = set()

    for dirpath, _, filenames in os.walk(directory):
        directory_match_found = False

        for pattern in FILE_PATTERNS:
            for filename in fnmatch.filter(filenames, pattern):
                file_path = os.path.join(dirpath, filename)
                files_searched.append(file_path)
                occurrences_by_keyword = {}

                for search_string in search_strings:
                    lower_name = filename.lower()
                    if lower_name.endswith('.pdf'):
                        occurrences = search_pdf_file(file_path, search_string)
                    elif lower_name.endswith('.docx'):
                        occurrences = search_docx_file(file_path, search_string)
                    else:
                        occurrences = search_text_file(file_path, search_string)
                    occurrences_by_keyword[search_string] = occurrences

                if all(occurrences_by_keyword.values()):
                    if not directory_match_found:
                        matched_directories.add(dirpath)
                        directory_match_found = True
                    for search_string, occurrences in occurrences_by_keyword.items():
                        log_and_print_occurrences(
                            out_file, file_path, occurrences, search_string, print_to_console
                        )

    if DISPLAY_SUMMARY == 1:
        write_summary(out_file, files_searched, search_strings, matched_directories, print_to_console)

def search_files(directory, search_strings, output_file):
    """Search for strings in all readable files in the specified directory."""
    with open(output_file, 'a') as out_file:
        search_files_in_stream(directory, search_strings, out_file)

def log_and_print_occurrences(out_file, file_path, occurrences, search_string, print_to_console=True):
    """Log and print occurrences of the found string in a structured format, with full file path."""
    header = f"Matches found for '{search_string}' in file: {file_path}"
    write_and_print(out_file, header, print_to_console)
    write_and_print(out_file, f"{'LINE/PAGE':<10} | {'WORD POSITIONS'}", print_to_console)
    write_and_print(out_file, "-" * 30, print_to_console)

    for index, positions in occurrences:
        out_line = f"{index:<10} | {positions}"
        write_and_print(out_file, out_line, print_to_console)
    write_and_print(out_file, "\n", print_to_console)

def write_summary(out_file, files_searched, search_strings, matched_directories, print_to_console=True):
    """Write a summary of the search results."""
    summary = "\n\n" + OUTPUT_SEPARATOR + "SUMMARY OF SEARCH\n" + OUTPUT_SEPARATOR
    summary += f"Keywords Searched: {', '.join(search_strings)}\n"
    summary += f"Matched Directories: {len(matched_directories)}\n"
    summary += "Directories with Matches:\n" + "\n".join(matched_directories) + "\n"
    summary += "Files Searched:\n" + "\n".join(files_searched) + "\n"
    write_and_print(out_file, summary, print_to_console)

# ========================== Public Runner ==========================
def run_search(directory, keywords, output_file=OUTPUT_FILE):
    """Run a search for files that contain all keywords."""
    if not os.path.isdir(directory):
        log_error(f"Invalid directory: '{directory}'")
        return False
    if not keywords:
        log_error("No keywords provided.")
        return False

    unique_keywords = list(dict.fromkeys(keywords))
    with open(output_file, 'w') as f:
        f.write(OUTPUT_HEADER + "\n" + OUTPUT_SEPARATOR)
    search_files(directory, unique_keywords, output_file)
    return True

def run_search_to_string(directory, keywords):
    """Run a search and return the results as a string."""
    if not os.path.isdir(directory):
        log_error(f"Invalid directory: '{directory}'")
        return None
    if not keywords:
        log_error("No keywords provided.")
        return None

    unique_keywords = list(dict.fromkeys(keywords))
    buffer = io.StringIO()
    buffer.write(OUTPUT_HEADER + "\n" + OUTPUT_SEPARATOR)
    search_files_in_stream(directory, unique_keywords, buffer, print_to_console=False)
    return buffer.getvalue()

# ========================== Input Handling ==========================
def read_input_file(input_file):
    """Read the input file to get the directory and keywords."""
    try:
        with open(input_file, 'r') as file:
            lines = file.readlines()
            directory = lines[0].strip()
            keywords = [keyword.strip() for keyword in lines[1].split('--') if keyword.strip()]
            return directory, keywords
    except Exception as e:
        log_error(f"Failed to read input file {input_file}: {e}")
        return "", []

def update_input_file(input_file, directory, keywords):
    """Update the input file with the new directory and keywords."""
    try:
        with open(input_file, 'w') as file:
            file.write(directory + "\n")
            file.write('--'.join(keywords) + "\n")
    except Exception as e:
        log_error(f"Failed to update input file {input_file}: {e}")

# ========================== Main Function ==========================
def main():
    """Main function to handle user input and initiate the search process."""
    input_file = INPUT_FILE
    output_file = OUTPUT_FILE  # Output file to log results

    # Clear the output file at the start of each run
    with open(output_file, 'w') as f:
        f.write(OUTPUT_HEADER + "\n" + OUTPUT_SEPARATOR)

    while True:
        # Read inputs from the input file
        directory, existing_keywords = read_input_file(input_file)

        # Prompt user for input
        directory_input = input(DIRECTORY_PROMPT).strip()
        search_keywords_input = input(KEYWORDS_PROMPT).strip()

        # Use existing inputs if none provided
        if directory_input:
            directory = directory_input

        search_keywords = (
            [keyword.strip() for keyword in search_keywords_input.split('--') if keyword.strip()]
            if search_keywords_input else existing_keywords
        )

        # Keep only the first occurrence of each keyword while preserving order
        unique_keywords = list(dict.fromkeys(search_keywords))

        # Validate directory
        if not os.path.isdir(directory):
            log_error(f"Invalid directory: '{directory}'")
            continue

        # Update the input file only if new inputs were provided
        if directory_input or search_keywords_input:
            update_input_file(input_file, directory, unique_keywords)

        # Perform search for files that contain all unique keywords
        print(f"\nSearching for all keywords in directory '{directory}'...")
        search_files(directory, unique_keywords, output_file)

        # Ask user if they want to perform another search
        if input(ANOTHER_SEARCH_PROMPT).strip().lower() not in {'y', 'yes', ''}:
            break

# Entry point of the script
if __name__ == "__main__":
    main()
