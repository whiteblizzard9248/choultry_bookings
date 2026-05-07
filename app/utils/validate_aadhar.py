import logging
import re
import time
from collections import Counter
from typing import List, Dict

from fitz import Document

logging.getLogger("ppocr").setLevel(logging.ERROR)
# Initialize once (keep global to avoid reloading models)
AADHAAR_REGEX = r'\b[2-9]{1}[0-9]{3}\s?[0-9]{4}\s?[0-9]{4}\b'
# --- Verhoeff (same as before) ---
_d = [
    [0,1,2,3,4,5,6,7,8,9],
    [1,2,3,4,0,6,7,8,9,5],
    [2,3,4,0,1,7,8,9,5,6],
    [3,4,0,1,2,8,9,5,6,7],
    [4,0,1,2,3,9,5,6,7,8],
    [5,9,8,7,6,0,4,3,2,1],
    [6,5,9,8,7,1,0,4,3,2],
    [7,6,5,9,8,2,1,0,4,3],
    [8,7,6,5,9,3,2,1,0,4],
    [9,8,7,6,5,4,3,2,1,0]
]

_p = [
    [0,1,2,3,4,5,6,7,8,9],
    [1,5,7,6,2,8,3,0,9,4],
    [5,8,0,3,7,9,6,1,4,2],
    [8,9,1,6,0,4,3,5,2,7],
    [9,4,5,3,1,2,6,8,7,0],
    [4,2,8,6,5,7,3,9,0,1],
    [2,7,9,3,8,0,6,4,1,5],
    [7,0,4,6,9,1,3,2,5,8]
]

def verhoeff_validate(num: str) -> bool:
    c = 0
    for i, digit in enumerate(reversed(num)):
        c = _d[c][_p[i % 8][int(digit)]]
    return c == 0


def extract_text_pymupdf(doc: Document) -> str:
    texts = []

    for page in doc:
        text = page.get_text("text")
        if text:
            texts.append(text)

    return "\n".join(texts)

def get_single_aadhaar(candidates: List[str]) -> str | None:
    valid = filter_valid_aadhaar_numbers(candidates)

    if not valid:
        return None

    counts = Counter(valid)
    return counts.most_common(1)[0][0]

def extract_aadhaar_numbers(text: str) -> List[str]:
    matches = re.findall(AADHAAR_REGEX, text)
    cleaned = [
        re.sub(r'\D', '', m)  # remove everything except digits
        for m in matches
    ]
    return list(set(cleaned))


def extract_aadhaar_from_pdf(doc: Document) -> Dict:
    timings = {}

    # Step 1: Text extraction
    start = time.perf_counter()
    text = extract_text_pymupdf(doc)
    timings["text_extraction"] = time.perf_counter() - start

    # Step 2: Regex extraction
    start = time.perf_counter()
    candidates = extract_aadhaar_numbers(text)
    timings["regex_extraction"] = time.perf_counter() - start

    # Step 3: Verhoeff validation + selection
    start = time.perf_counter()
    aadhaar_number = get_single_aadhaar(candidates)
    timings["validation"] = time.perf_counter() - start

    timings["total"] = sum(timings.values())

    return {
        "text": text,
        "aadhaar_number": aadhaar_number,
        "timings": timings
    }

def filter_valid_aadhaar_numbers(candidates: List[str]) -> List[str]:
    valid = []
    for num in candidates:
        if len(num) == 12 and num.isdigit() and verhoeff_validate(num):
            valid.append(num)
    return valid


def mask_aadhaar(aadhaar: str) -> str:
    return f"XXXX-XXXX-{aadhaar[-4:]}"