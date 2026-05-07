# app/core/process_pool.py

from concurrent.futures import ProcessPoolExecutor
import os

def init_worker():
    import cv2
    import fitz

# Tune based on CPU cores
process_pool = ProcessPoolExecutor(max_workers=os.cpu_count(), initializer=init_worker)