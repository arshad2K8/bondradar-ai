from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from bonds.models import Bond, FieldEvidence, Issuer, SourceDocument


DEMO_BONDS = [
    {
        "issuer": {"name": "Northstar Energy Group", "sector": "Energy"},
        "name": "5.250% Senior Notes due 2031", "currency": "USD", "issue_size": "750000000",
        "minimum_denomination": "2000", "coupon_rate": "5.2500", "issue_price": "99.6500", "stated_yield": "5.3290",
        "issue_date": date(2026, 7, 15), "maturity_date": date(2031, 7, 15), "seniority": "Senior unsecured",
        "rating": "BBB (illustrative)", "callable": True,
        "summary": "A five-year, fixed-rate senior unsecured bond. The issuer pays a 5.25% annual coupon, subject to its ability to meet its obligations.",
        "risk_explanation": "The bond can lose value if market rates rise or the issuer's credit quality weakens. It is callable, so the issuer may repay it early when reinvestment opportunities are less attractive.",
    },
    {
        "issuer": {"name": "Harbour Telecom Inc.", "sector": "Telecommunications"},
        "name": "4.875% Notes due 2029", "currency": "USD", "issue_size": "500000000",
        "minimum_denomination": "1000", "coupon_rate": "4.8750", "issue_price": "99.9200", "stated_yield": "4.9050",
        "issue_date": date(2026, 7, 11), "maturity_date": date(2029, 7, 11), "seniority": "Senior unsecured",
        "rating": "A- (illustrative)", "callable": False,
        "summary": "A three-year fixed-rate senior unsecured bond with a 4.875% annual coupon.",
        "risk_explanation": "Its shorter maturity reduces interest-rate sensitivity relative to longer bonds, but investors still face issuer default and secondary-market liquidity risk.",
    },
    {
        "issuer": {"name": "Juniper Finance Corp.", "sector": "Financials"},
        "name": "6.100% Subordinated Notes due 2036", "currency": "USD", "issue_size": "1000000000",
        "minimum_denomination": "2000", "coupon_rate": "6.1000", "issue_price": "100.0000", "stated_yield": "6.1000",
        "issue_date": date(2026, 7, 8), "maturity_date": date(2036, 7, 8), "seniority": "Subordinated",
        "rating": "BBB- (illustrative)", "callable": True,
        "summary": "A ten-year subordinated bond offering a higher coupon in exchange for lower repayment priority.",
        "risk_explanation": "Subordinated holders rank behind senior creditors if the issuer fails. The longer maturity increases sensitivity to rates, while the call feature can limit upside.",
    },
]


class Command(BaseCommand):
    help = "Create an explicitly illustrative dataset for local demonstrations."

    @transaction.atomic
    def handle(self, *args, **options):
        for item in DEMO_BONDS:
            item = item.copy()
            issuer_data = item.pop("issuer")
            issuer, _ = Issuer.objects.get_or_create(name=issuer_data["name"], defaults=issuer_data)
            bond, _ = Bond.objects.update_or_create(
                issuer=issuer, name=item["name"],
                defaults={**item, "status": Bond.Status.PUBLISHED, "extraction_confidence": 100, "is_mock": True},
            )
            source, _ = SourceDocument.objects.get_or_create(
                bond=bond, url="https://www.sec.gov/edgar/search/", defaults={"kind": "filing", "title": "Illustrative source placeholder", "provider": "Demo data"},
            )
            FieldEvidence.objects.update_or_create(
                bond=bond, field_name="data_status", source=source,
                defaults={"value_text": "Illustrative", "quote": "This record is mock data and is not an investment security.", "confidence": 100},
            )
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(DEMO_BONDS)} illustrative bonds."))
