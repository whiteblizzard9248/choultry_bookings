# app/core/queue.py
from redis import Redis
from rq import Queue

redis_conn = Redis()
aadhaar_queue = Queue("aadhaar", connection=redis_conn)