import logging
import sys
from collections import deque

LOG_BUFFER = deque(maxlen=100)

class WebLogHandler(logging.Handler):
    def emit(self, record):
        log_entry = self.format(record)
        LOG_BUFFER.append(log_entry)

def get_logger(name):
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] [%(name)s] %(message)s")
    
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    
    web_handler = WebLogHandler()
    web_handler.setFormatter(formatter)

    logging.basicConfig(
        level=logging.INFO,
        handlers=[stream_handler, web_handler],
        force=True
    )

    # Stop yfinance from flooding /api/logs with internal ticker errors
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    logging.getLogger("urllib3").setLevel(logging.WARNING)

    return logging.getLogger(name)
    
