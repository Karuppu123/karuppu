import logging
import sys
from collections import deque

# Stores the last 100 log lines in memory
LOG_BUFFER = deque(maxlen=1000)

class WebLogHandler(logging.Handler):
    def emit(self, record):
        log_entry = self.format(record)
        LOG_BUFFER.append(log_entry)

def get_logger(name):
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] [%(name)s] %(message)s")
    
    # Console handler (for Vercel dashboard)
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    
    # Web handler (for your /logs webpage)
    web_handler = WebLogHandler()
    web_handler.setFormatter(formatter)

    logging.basicConfig(
        level=logging.INFO,
        handlers=[stream_handler, web_handler],
        force=True
    )
    return logging.getLogger(name)
    
