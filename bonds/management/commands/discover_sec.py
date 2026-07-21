import os

from django.core.management.base import BaseCommand, CommandError

from bonds.models import IngestionRecord
from bonds.services.sec import SecClient


class Command(BaseCommand):
    help = "Discover recent 424B2/424B5 filing candidates for one or more SEC CIKs."

    def add_arguments(self, parser):
        parser.add_argument("ciks", nargs="+", help="SEC Central Index Key values")
        parser.add_argument("--user-agent", help="Application name and contact email; defaults to SEC_USER_AGENT")

    def handle(self, *args, **options):
        user_agent = options["user_agent"] or os.getenv("SEC_USER_AGENT")
        if not user_agent:
            raise CommandError("Set SEC_USER_AGENT='BondRadar contact@example.com' or pass --user-agent")

        client = SecClient(user_agent)
        created_count = 0
        for cik in options["ciks"]:
            try:
                candidates = client.recent_debt_candidates(cik)
                for candidate in candidates:
                    _, created = IngestionRecord.objects.update_or_create(
                        provider="SEC EDGAR",
                        external_id=candidate.accession_number,
                        defaults={
                            "issuer_name": candidate.issuer_name,
                            "document_type": candidate.form,
                            "document_url": candidate.document_url,
                            "filed_on": candidate.filed_on,
                            "raw_metadata": {"cik": candidate.cik, "primary_document": candidate.primary_document},
                        },
                    )
                    created_count += int(created)
            except Exception as exc:
                raise CommandError(f"SEC discovery failed for CIK {cik}: {exc}") from exc
        self.stdout.write(self.style.SUCCESS(f"Added {created_count} new filing candidate(s) to the ingestion inbox."))
