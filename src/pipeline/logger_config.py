import sys
import logging
from pathlib import Path 


def setup_pipeline_log():
    pipeline_logger = logging.getLogger("pipeline")
    log_file_path = Path("logs/pipeline.log").resolve()
    pipeline_handler = logging.FileHandler(log_file_path, mode='a', encoding='utf-8')
    pipeline_handler_formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] [%(module)s:%(lineno)d] - %(message)s")
    pipeline_handler.setFormatter(pipeline_handler_formatter)
    pipeline_handler.setLevel(logging.DEBUG)
    pipeline_logger.addHandler(pipeline_handler)
    pipeline_logger.setLevel(logging.DEBUG)
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setLevel(logging.WARNING)
    stream_handler_formatter = logging.Formatter("%(levelname)s, %(module)s:%(lineno)d, - %(message)s")
    stream_handler.setFormatter(stream_handler_formatter)
    pipeline_logger.addHandler(stream_handler)






