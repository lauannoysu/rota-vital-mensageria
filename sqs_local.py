import os

import boto3
from botocore.config import Config

QUEUE_NAME = "guias"
VISIBILITY_TIMEOUT = 15


def cliente():
    return boto3.client(
        "sqs",
        endpoint_url=os.environ.get("SQS_ENDPOINT", "http://127.0.0.1:9324"),
        region_name="us-east-1",
        aws_access_key_id="elasticmq-local",
        aws_secret_access_key="elasticmq-local",
        config=Config(connect_timeout=3, read_timeout=15),
    )


def url_da_fila(sqs):
    return sqs.get_queue_url(QueueName=QUEUE_NAME)["QueueUrl"]
