import os

from django.core.management.base import BaseCommand, CommandError

from bonds.models import IngestionRecord
from bonds.services.ingestion import process_record
from bonds.services.sec import SecClient


class Command(BaseCommand):
    help = "Download and conservatively extract new SEC ingestion records for human review."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=20)
        parser.add_argument("--accession", help="Process one exact SEC accession number")
        parser.add_argument("--user-agent", help="Application name and contact email; defaults to SEC_USER_AGENT")

    def handle(self, *args, **options):
        user_agent = options["user_agent"] or os.getenv("SEC_USER_AGENT")
        if not user_agent:
            raise CommandError("Set SEC_USER_AGENT='BondRadar contact@example.com' or pass --user-agent")
        client = SecClient(user_agent)
        records = IngestionRecord.objects.filter(provider="SEC EDGAR", state=IngestionRecord.State.NEW)
        if options["accession"]:
            records = records.filter(external_id=options["accession"])
        records = records[:options["limit"]]
        processed = rejected = failed = 0
        for record in records:
            try:
                bonds = process_record(record, client.document_text(record.document_url))
                processed += bool(bonds)
                rejected += not bool(bonds)
            except Exception as exc:
                record.state = IngestionRecord.State.FAILED
                record.raw_metadata = {**record.raw_metadata, "error": str(exc)[:500]}
                record.save(update_fields=("state", "raw_metadata", "updated_at"))
                failed += 1
        self.stdout.write(self.style.SUCCESS(f"Processed {processed}; rejected {rejected}; failed {failed}."))
