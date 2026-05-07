# app/jobs/aadhaar_cli.py

import sys
import json
from app.services.eaadhar_reader import find_qr_in_pdf


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Missing file path"}))
        sys.exit(1)

    pdf_path = sys.argv[1]

    try:
        result = find_qr_in_pdf(pdf_path)

        if result is None:
            print(json.dumps({"error": "No QR found"}))
            return

        print(json.dumps(result))

    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)


if __name__ == "__main__":
    main()