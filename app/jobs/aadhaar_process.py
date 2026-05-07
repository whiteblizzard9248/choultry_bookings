# app/jobs/aadhaar_process.py

import asyncio
from typing import Optional, Dict
from app.core import process_pool
from app.services.eaadhar_reader import find_qr_in_pdf


def run_extractor(file_path: str) -> Optional[Dict]:
    try:
        return find_qr_in_pdf(file_path)
    except Exception:
        return None


def extract_aadhaar_data(file_path: str) -> Optional[Dict]:
    return run_extractor(file_path)
    

async def run_with_timeout(loop, func, *args, timeout=20):
    return await asyncio.wait_for(
        loop.run_in_executor(process_pool, func, *args),
        timeout=timeout
    )