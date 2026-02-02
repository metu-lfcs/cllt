import re

# List of stopwords to skip when selecting the first content word in the title
stopwords = {"a", "an", "the", "and", "or", "in", "on", "to", "of", "for", "with", "at", "by", "from", "about", "as", "into", "like", "through", "after", "over", "between", "out", "against", "during", "without", "before", "under", "around", "among"}

def extract_surnames(author_field):
    authors = [a.strip() for a in re.split(r'\s+and\s+', author_field, flags=re.IGNORECASE)]
    surnames = []
    for author in authors:
        # Handle "First Last" and "Last, First"
        if ',' in author:
            surnames.append(author.split(',')[0].strip().lower())
        else:
            surnames.append(author.strip().split()[-1].lower())
    return surnames

def extract_first_content_word(title):
    words = re.findall(r'\b\w+\b', title.lower())
    for word in words:
        if word not in stopwords:
            return word
    return words[0] if words else "title"

def generate_key(authors, year, title):
    surnames = extract_surnames(authors)
    first_word = extract_first_content_word(title)
    year = year.strip()

    if len(surnames) == 1:
        return f"{surnames[0]}-{year}-{first_word}"
    elif len(surnames) == 2:
        return f"{surnames[0]}-{surnames[1]}-{year}-{first_word}"
    else:
        return f"{surnames[0]}-etal-{year}-{first_word}"

def process_bibtex_file(input_path, output_path):
    with open(input_path, 'r', encoding='utf-8') as f:
        contents = f.read()

    entries = re.split(r'@(?=\w+{)', contents)
    updated_entries = []

    for entry in entries:
        if not entry.strip():
            continue

        match = re.match(r'(\w+)\s*{\s*([^,]+),', entry)
        if not match:
            updated_entries.append('@' + entry)  # Leave it untouched
            continue

        entry_type = match.group(1)
        key = match.group(2)

        # Try to extract author, title, and year
        author_match = re.search(r'author\s*=\s*[{"](.+?)[}"],?', entry, re.IGNORECASE | re.DOTALL)
        title_match = re.search(r'title\s*=\s*[{"](.+?)[}"],?', entry, re.IGNORECASE | re.DOTALL)
        year_match = re.search(r'year\s*=\s*[{"](\d{4})[}"],?', entry, re.IGNORECASE)

        if author_match and title_match and year_match:
            new_key = generate_key(author_match.group(1), year_match.group(1), title_match.group(1))
            entry = entry.replace(f'{key},', f'{new_key},', 1)

        updated_entries.append('@' + entry.strip())

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(updated_entries))

# Example usage:
# process_bibtex_file("input.bib", "output.bib")
