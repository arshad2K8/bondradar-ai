import os
from datetime import date, timedelta

from django.core.management.base import BaseCommand, CommandError

from bonds.models import IngestionRecord
from bonds.services.sec import SecClient


class Command(BaseCommand):
    help = "Load all 424B2/424B5 candidates from an SEC daily master index into the review inbox."

    def add_arguments(self, parser):
        parser.add_argument("--date", dest="filing_date", help="Filing date in YYYY-MM-DD; defaults to previous weekday")
        parser.add_argument("--user-agent", help="Application name and contact email; defaults to SEC_USER_AGENT")

    def handle(self, *args, **options):
        user_agent = options["user_agent"] or os.getenv("SEC_USER_AGENT")
        if not user_agent:
            raise CommandError("Set SEC_USER_AGENT='BondRadar contact@example.com' or pass --user-agent")
        filing_date = date.fromisoformat(options["filing_date"]) if options["filing_date"] else _previous_weekday(date.today())
        client = SecClient(user_agent)
        created_count = 0
        try:
            for candidate in client.daily_debt_candidates(filing_date):
                _, created = IngestionRecord.objects.update_or_create(
                    provider="SEC EDGAR", external_id=candidate.accession_number,
                    defaults={
                        "issuer_name": candidate.issuer_name,
                        "document_type": candidate.form,
                        "document_url": candidate.document_url,
                        "filed_on": candidate.filed_on,
                        "raw_metadata": {"cik": candidate.cik, "archive_path": candidate.archive_path},
                    },
                )
                created_count += int(created)
        except Exception as exc:
            raise CommandError(f"Could not ingest SEC index for {filing_date}: {exc}") from exc
        self.stdout.write(self.style.SUCCESS(f"Added {created_count} candidate(s) for {filing_date}."))


def _previous_weekday(value: date) -> date:
    value -= timedelta(days=1)
    while value.weekday() >= 5:
        value -= timedelta(days=1)
    return value
