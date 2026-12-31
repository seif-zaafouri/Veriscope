"""Index staged PDFs with celery -A veriscope.ingestion.jobs:queue worker."""

from celery import Celery, Task
from sqlalchemy.exc import OperationalError

from veriscope.config import required
from veriscope.ingestion import catalog

queue = Celery("imports", broker=required("BROKER"))
queue.conf.update(
    worker_prefetch_multiplier=1,
    task_ignore_result=True,
    broker_connection_retry_on_startup=True,
    task_publish_retry=False,
    broker_transport_options={"socket_connect_timeout": 3, "socket_timeout": 5},
)


class ImportTask(Task):
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        catalog.mark_failed(args[0])


@queue.task(
    # Workers must also accept tasks queued before the module move.
    name="jobs.ingest",
    base=ImportTask,
    acks_late=True,
    autoretry_for=(OperationalError,),
    retry_backoff=True,
    max_retries=3,
)
def ingest(digest):
    catalog.index_document(digest)
