"""
Robust Aadhaar QR extractor from PDF (PyMuPDF + pyzbar + OpenCV fallback)

Features:
- High DPI rendering via PyMuPDF
- Preprocessing (grayscale + autocontrast)
- Primary detection with pyzbar
- Fallback detection with OpenCV
- Multi-candidate QR handling (largest-first)
- Aadhaar secure QR decode + XML fallback

Dependencies:
    pip install pymupdf pyzbar pillow opencv-python

System deps (for pyzbar):
    - libzbar (Ubuntu: sudo apt install libzbar0)
"""

import io
import logging
import os
import sys
import time
import xml.etree.ElementTree as ET
from typing import List, Optional, Union
from pyzbar.pyzbar import decode as zbar_decode
import cv2
import numpy as np
import fitz
import zlib
from PIL import Image, ImageOps
from pyzbar.wrapper import ZBarSymbol

from app.utils.validate_aadhar import extract_aadhaar_from_pdf
logging.basicConfig(level=logging.ERROR)

# -----------------------------
# Preprocessing
# -----------------------------
def preprocess(img: Image.Image) -> Image.Image:
    """Convert to grayscale and enhance contrast."""
    gray = img.convert("L")
    gray = ImageOps.autocontrast(gray)
    
    # Create a 256-value list (Lookup Table)
    # This maps every possible pixel value (0-255) to either 0 or 255
    threshold = 128
    lut = [0 if i < threshold else 255 for i in range(256)]
    
    # Apply the LUT and convert to 'L' (Grayscale)
    return gray.point(lut, mode="L")


# -----------------------------
# Aadhaar XML parser
# -----------------------------
def parse_aadhaar_xml_to_dict(xml_string: str) -> dict:
    try:
        xml_string = xml_string.strip()
        if not xml_string.startswith("<"):
            start_idx = xml_string.find("<")
            if start_idx != -1:
                xml_string = xml_string[start_idx:]

        root = ET.fromstring(xml_string)
        data_dict = root.attrib

        field_mapping = {
            "uid": "Aadhaar_Number",
            "name": "Name",
            "gender": "Gender",
            "yob": "Year_of_Birth",
            "dob": "DOB",
            "yob": "Year_of_Birth",
            "co": "Care_Of",
            "house": "House",
            "street": "Street",
            "lm": "Landmark",
            "loc": "Location",
            "vtc": "VTC",
            "po": "Post_Office",
            "dist": "District",
            "subdist": "Sub_District",
            "state": "State",
            "pc": "Pincode",
        }

        readable = {field_mapping.get(k, k): v for k, v in data_dict.items()}
        return readable

    except ET.ParseError as e:
        return {"error": f"Invalid XML format: {e}"}
    except Exception as e:
        return {"error": f"XML Parsing failed: {e}"}


# -----------------------------
# Aadhaar secure QR decode
# -----------------------------
def decode_aadhaar_manual(raw_data: Union[bytes, bytearray]) -> dict:
    try:
        msg_int = int(raw_data)
        byte_data = msg_int.to_bytes((msg_int.bit_length() + 7) // 8, "big")

        decompressed_data = zlib.decompress(byte_data, 16 + zlib.MAX_WBITS)

        parts = decompressed_data.split(b"\xff")

        fields = [
            "Name",
            "DOB",
            "Gender",
            "Care of",
            "District",
            "Landmark",
            "House",
            "Location",
            "Pincode",
            "State",
            "Street",
            "VTC",
        ]

        result = {}

        result["Email_Hash"] = parts[1].hex() if len(parts) > 1 else ""
        result["Mobile_Hash"] = parts[2].hex() if len(parts) > 2 else ""

        current_field_index = 0
        for i in range(3, len(parts)):
            if current_field_index < len(fields):
                val = parts[i].decode("utf-8", errors="ignore")
                result[fields[current_field_index]] = val
                current_field_index += 1
            else:
                result["Has_Photo"] = True
                break

        return result

    except Exception as e:
        raise RuntimeError(f"Manual decode failed: {e}")

def extract_images_from_page(page, output_dir, prefix="page"):
    os.makedirs(output_dir, exist_ok=True)

    image_list = page.get_images(full=True)
    saved_paths = []

    for img_index, img in enumerate(image_list):
        xref = img[0]

        base_image = page.parent.extract_image(xref)
        image_bytes = base_image["image"]
        ext = base_image["ext"]  # original format (jpeg, png, etc.)

        # ---- Always save as PNG (your requirement) ----
        try:
            pil_img = Image.open(io.BytesIO(image_bytes))
            saved_paths.append(pil_img)
            output_path = os.path.join(
                output_dir,
                f"{prefix}_{page.number}_img_{img_index}.{ext}"
            )
            pil_img.save(output_path, format="PNG")


        except Exception as e:
            logging.error(f"Failed to process image {img_index}: {e}")

    return saved_paths


def filter_large_images(images, min_size=200):
    return [
        img for img in images
        if img.width > min_size and img.height > min_size
    ]

# -----------------------------
# Detection layer
# -----------------------------

def detect_qr_regions(img):
    detector = cv2.QRCodeDetector()

    # detect ONLY (not decode)
    points = detector.detect(np.array(img))[1]

    if points is None:
        return []

    regions = []

    for pts in points:
        x_coords = pts[:, 0]
        y_coords = pts[:, 1]

        x_min, x_max = int(min(x_coords)), int(max(x_coords))
        y_min, y_max = int(min(y_coords)), int(max(y_coords))

        regions.append((x_min, y_min, x_max, y_max))

    return regions

def detect_with_pyzbar(img: Image.Image) -> List[bytes]:
    if zbar_decode is None:
        return []

    codes = zbar_decode(img)
    qr_codes = [c for c in codes if getattr(c, "type", "") == "QRCODE"]

    qr_codes.sort(key=lambda x: x.rect.width * x.rect.height, reverse=True)

    return [q.data for q in qr_codes]


def detect_with_opencv(img: Image.Image) -> List[bytes]:
    if cv2 is None or np is None:
        return []

    detector = cv2.QRCodeDetector()
    data, _, _ = detector.detectAndDecode(np.array(img))

    return [data.encode("utf-8")] if data else []

def detect_with_opencv_multi(img):
    if cv2 is None or np is None:
        return []
    detector = cv2.QRCodeDetector()
    np_img = np.array(img)

    h, w = np_img.shape[:2]
    results = []

    # ---- Try full image first ----
    _, decoded_info, points, _ = detector.detectAndDecodeMulti(np_img)

    if points is not None:
        for d in decoded_info:
            if d:
                results.append(d.encode("utf-8"))

    if results:
        return results

    # ---- Sliding window fallback ----
    logging.info("Full image failed → scanning regions")

    scales = [1.0, 1.5, 2.0]

    for scale in scales:
        resized = cv2.resize(np_img, None, fx=scale, fy=scale)

        rh, rw = resized.shape[:2]

        step = 300  # window stride
        win = 600  # window size

        for y in range(0, rh - win, step):
            for x in range(0, rw - win, step):
                crop = resized[y:y + win, x:x + win]

                data, bbox, _ = detector.detectAndDecode(crop)

                if data:
                    print(f"Detected QR at scale={scale}, x={x}, y={y}")
                    return [data.encode("utf-8")]

    return []


def extract_qr_payloads(img):
    np_img = np.array(img)

    gray = cv2.cvtColor(np_img, cv2.COLOR_BGR2GRAY)

    # --- Same preprocessing as your working code ---
    thresh = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        11, 2
    )

    _, high_contrast = cv2.threshold(
        gray, 0, 255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )

    versions = [gray, thresh, high_contrast]

    payloads = []

    detector = cv2.QRCodeDetector()

    for version in versions:
        # ---- Try pyzbar ----
        decoded_objs = zbar_decode(version, symbols=[ZBarSymbol.QRCODE])
        for obj in decoded_objs:
            payloads.append(obj.data)

        # ---- Try OpenCV ----
        data, _, _ = detector.detectAndDecode(version)
        if data:
            payloads.append(data.encode("utf-8"))

    # ---- Fallback: crop bottom half ----
    h, w = gray.shape
    bottom_half = gray[int(h * 0.5):h, :]

    decoded = zbar_decode(bottom_half, symbols=[ZBarSymbol.QRCODE])
    for obj in decoded:
        payloads.append(obj.data)

    # Remove duplicates
    payloads = list(dict.fromkeys(payloads))

    return payloads


# -----------------------------
# Main pipeline
# -----------------------------


def find_qr_in_pdf(pdf_path: str, password: Optional[str] = None) -> Optional[dict]:
    doc = fitz.open(pdf_path)

    if password:
        doc.authenticate(password)

    try:
        for page_index in range(len(doc)):
            page = doc.load_page(page_index)

            # High-quality render
            images = filter_large_images(extract_images_from_page(page, "./test_data/images/cropped/qr"))
            if not images:
                # fallback to raster
                pix = page.get_pixmap(dpi=400)
                images = [Image.open(io.BytesIO(pix.tobytes("png")))]
            logging.info(f"\n--- Page {page_index + 1} ---")
            for img in images:
                payloads = extract_qr_payloads(img)
                if payloads:
                    for raw_payload in payloads:
                        # Attempt secure decode
                        try:
                            logging.info("Trying secure decode")
                            decoded_val = decode_aadhaar_manual(raw_payload)
                            if isinstance(decoded_val, dict):
                                print("Secure QR decoded")
                                aadhar_from_pdf = extract_aadhaar_from_pdf(doc)
                                aadhaar_number = aadhar_from_pdf.get("aadhaar_number")
                                if aadhaar_number:
                                    decoded_val["Aadhaar_Number"] = aadhaar_number

                                return decoded_val

                        except Exception as e:
                            logging.error(f"Secure decode failed: {e}")

                            # XML fallback
                            try:
                                xml_str = raw_payload.decode("utf-8", errors="ignore")

                                if "<PrintLetterBarcodeData" not in xml_str:
                                    raise ValueError("Not Aadhaar XML")
                                parsed_xml = parse_aadhaar_xml_to_dict(xml_str)
                                if "error" not in parsed_xml:
                                    print("XML fallback succeeded")
                                return parsed_xml

                            except Exception as e:
                                logging.error(f"XML decode failed: {e}")

        return None

    finally:
        doc.close()


# -----------------------------
# CLI usage
# -----------------------------
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python aadhaar_qr_extractor.py <pdf_path> [password]")
        sys.exit(1)

    pdf_path = sys.argv[1]
    password = sys.argv[2] if len(sys.argv) > 2 else None
    start = time.perf_counter()

    result = find_qr_in_pdf(pdf_path, password)

    logging.debug(f"\nResult:{result}")
    end = time.perf_counter()
    logging.debug(f"\n--- Time: {end - start} seconds ---")