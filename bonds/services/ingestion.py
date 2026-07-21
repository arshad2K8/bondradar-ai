from datetime import datetime, time, timezone

from django.db import transaction

from bonds.models import Bond, FieldEvidence, IngestionRecord, Issuer, SourceDocument
from bonds.services.extraction import classify_document, extract_fixed_rate_tranches


@transaction.atomic
def process_record(record: IngestionRecord, document_text: str) -> list[Bond]:
    classification = classify_document(document_text)
    record.raw_metadata = {**record.raw_metadata, "classification": classification.reason}
    if not classification.accepted:
        record.state = IngestionRecord.State.REJECTED
        record.save(update_fields=("state", "raw_metadata", "updated_at"))
        return []

    raw_cik = str(record.raw_metadata.get("cik", "")).strip()
    if raw_cik:
        issuer, _ = Issuer.objects.get_or_create(cik=raw_cik.zfill(10), defaults={"name": record.issuer_name})
    else:
        issuer, _ = Issuer.objects.get_or_create(name=record.issuer_name)
    bonds = []
    for tranche in extract_fixed_rate_tranches(document_text):
        bond, _ = Bond.objects.update_or_create(
            issuer=issuer,
            name=tranche.name,
            issue_date=record.filed_on,
            defaults={
                "currency": tranche.currency,
                "issue_size": tranche.issue_size,
                "coupon_rate": tranche.coupon_rate,
                # A heading often states only the year. Do not invent a day/month.
                "maturity_date": None,
                "seniority": tranche.seniority,
                "status": Bond.Status.REVIEW,
                "extraction_confidence": tranche.confidence,
                "is_mock": False,
            },
        )
        source, _ = SourceDocument.objects.update_or_create(
            bond=bond,
            accession_number=record.external_id,
            defaults={
                "kind": SourceDocument.Kind.PRICING_SUPPLEMENT,
                "title": f"{record.document_type} filed {record.filed_on:%d %b %Y}",
                "url": record.document_url,
                "provider": record.provider,
                "filed_at": datetime.combine(record.filed_on, time.min, tzinfo=timezone.utc),
            },
        )
        for field_name, value in (
            ("coupon_rate", f"{tranche.coupon_rate}%"),
            ("issue_size", f"USD {tranche.issue_size:,.0f}"),
            ("maturity_year", str(tranche.maturity_year)),
        ):
            FieldEvidence.objects.update_or_create(
                bond=bond, field_name=field_name, source=source,
                defaults={"value_text": value, "quote": tranche.evidence_quote, "confidence": tranche.confidence},
            )
        bonds.append(bond)

    record.state = IngestionRecord.State.PROCESSED
    record.save(update_fields=("state", "raw_metadata", "updated_at"))
    return bonds
