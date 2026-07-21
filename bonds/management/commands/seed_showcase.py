from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from bonds.models import Bond, FieldEvidence, Issuer, SourceDocument


SOURCE_URL = "https://www.sec.gov/Archives/edgar/data/835403/000095010325004743/dp227540_424b5.htm"
RECORDS = (
    {
        "name": "5.125% Fixed Rate Notes Due 2030",
        "coupon_rate": Decimal("5.1250"),
        "issue_price": Decimal("99.9610"),
        "stated_yield": Decimal("5.1260"),
        "maturity_date": date(2030, 8, 15),
        "maturity_quote": "The 2030 notes will mature on August 15, 2030.",
    },
    {
        "name": "5.625% Fixed Rate Notes Due 2035",
        "coupon_rate": Decimal("5.6250"),
        "issue_price": Decimal("99.4340"),
        "stated_yield": None,
        "maturity_date": date(2035, 4, 15),
        "maturity_quote": "The 2035 notes will mature on April 15, 2035.",
    },
)


class Command(BaseCommand):
    help = "Seed two source-linked real bonds for a reproducible showcase deployment."

    @transaction.atomic
    def handle(self, *args, **options):
        issuer, _ = Issuer.objects.update_or_create(
            cik="0001087911",
            defaults={"name": "Diageo Investment Corporation", "sector": "Consumer staples", "country": "US"},
        )
        for item in RECORDS:
            bond, _ = Bond.objects.update_or_create(
                issuer=issuer, name=item["name"], issue_date=date(2025, 4, 15),
                defaults={
                    "currency": "USD", "issue_size": Decimal("750000000"),
                    "coupon_type": Bond.CouponType.FIXED, "coupon_rate": item["coupon_rate"],
                    "issue_price": item["issue_price"], "stated_yield": item["stated_yield"],
                    "maturity_date": item["maturity_date"], "seniority": "Senior unsecured",
                    "callable": True, "status": Bond.Status.PUBLISHED,
                    "extraction_confidence": 100, "is_mock": False,
                },
            )
            source, _ = SourceDocument.objects.update_or_create(
                bond=bond, accession_number="0000950103-25-004743",
                defaults={
                    "kind": SourceDocument.Kind.PRICING_SUPPLEMENT,
                    "title": "Diageo prospectus supplement filed 11 April 2025",
                    "url": SOURCE_URL, "provider": "SEC EDGAR",
                },
            )
            evidence = {
                "coupon_rate": (f"{item['coupon_rate']}%", f"{item['coupon_rate']}% Fixed Rate Notes"),
                "issue_size": ("USD 750,000,000", "$750,000,000 aggregate principal amount"),
                "issue_date": ("2025-04-15", "Issue Date: April 15, 2025."),
                "maturity_date": (item["maturity_date"].isoformat(), item["maturity_quote"]),
                "issue_price": (str(item["issue_price"]), f"Issue Price: {item['issue_price']}%"),
            }
            for field_name, (value, quote) in evidence.items():
                FieldEvidence.objects.update_or_create(
                    bond=bond, source=source, field_name=field_name,
                    defaults={"value_text": value, "quote": quote, "confidence": 100},
                )
        self.stdout.write(self.style.SUCCESS("Seeded 2 source-linked showcase bonds."))
