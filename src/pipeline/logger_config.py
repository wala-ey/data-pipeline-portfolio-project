import sys
import logging


def setup_pipeline_log():
    pipeline_logger = logging.getLogger("pipeline")

    pipeline_handler = logging.FileHandler('logs/pipeline.log', mode='a', encoding='utf-8')
    pipeline_handler_formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] [%(module)s:%(lineno)d] - %(message)s")
    pipeline_handler.setFormatter(pipeline_handler_formatter)
    pipeline_handler.setLevel(logging.DEBUG)
    pipeline_logger.addHandler(pipeline_handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setLevel(logging.WARNING)
    stream_handler_formatter = logging.Formatter("%(levelname)s, %(module)s:%(lineno)d, - %(message)s")
    stream_handler.setFormatter(stream_handler_formatter)
    pipeline_logger.addHandler(stream_handler)






