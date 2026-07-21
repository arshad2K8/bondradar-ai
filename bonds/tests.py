from datetime import date
import json
from unittest import mock
import httpx
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse
from .models import Bond, IngestionRecord, Issuer
from .services.extraction import classify_document, extract_fixed_rate_tranches
from .services.ingestion import process_record
from .services.sec import SecClient, parse_master_index


class CatalogueTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        issuer = Issuer.objects.create(name="Test Issuer", sector="Utilities")
        cls.published = Bond.objects.create(issuer=issuer, name="5% Notes", coupon_rate=5, issue_date=date(2026, 1, 1), maturity_date=date(2031, 1, 1), status=Bond.Status.PUBLISHED)
        cls.hidden = Bond.objects.create(issuer=issuer, name="Draft Notes", issue_date=date(2026, 1, 1), status=Bond.Status.REVIEW)

    def test_catalogue_only_shows_published_bonds(self):
        response = self.client.get(reverse("bonds:catalogue"))
        self.assertContains(response, "5% Notes")
        self.assertNotContains(response, "Draft Notes")

    def test_search_filters_by_issuer(self):
        response = self.client.get(reverse("bonds:catalogue"), {"q": "Test Issuer"})
        self.assertContains(response, "5% Notes")

    def test_sort_by_highest_coupon_with_missing_values_last(self):
        Bond.objects.create(
            issuer=self.published.issuer, name="6% Notes", coupon_rate=6,
            issue_date=date(2025, 1, 1), status=Bond.Status.PUBLISHED,
        )
        Bond.objects.create(
            issuer=self.published.issuer, name="Unknown coupon Notes",
            issue_date=date(2027, 1, 1), status=Bond.Status.PUBLISHED,
        )
        response = self.client.get(reverse("bonds:catalogue"), {"sort": "coupon_desc"})
        content = response.content
        self.assertLess(content.find(b"6% Notes"), content.find(b"5% Notes"))
        self.assertLess(content.find(b"5% Notes"), content.find(b"Unknown coupon Notes"))

    def test_detail_rejects_unpublished_bond(self):
        response = self.client.get(reverse("bonds:detail", args=[self.hidden.pk]))
        self.assertEqual(response.status_code, 404)

    def test_compare_preserves_selected_order(self):
        second = Bond.objects.create(issuer=self.published.issuer, name="Second", issue_date=date(2026, 2, 1), status=Bond.Status.PUBLISHED)
        response = self.client.get(reverse("bonds:compare") + f"?bond={second.pk}&bond={self.published.pk}")
        self.assertLess(response.content.find(b"Second"), response.content.find(b"5% Notes"))

    def test_knowledge_page_explains_cashflows_and_trading(self):
        response = self.client.get(reverse("bonds:knowledge"))
        self.assertContains(response, "Understanding cash flows")
        self.assertContains(response, "How bond trading usually works")
        self.assertContains(response, "accrued interest")


class SecClientTests(TestCase):
    def test_discovers_only_supported_filing_forms(self):
        payload = {
            "cik": 1234, "name": "Example Corp",
            "filings": {"recent": {
                "form": ["424B5", "10-K"],
                "accessionNumber": ["0000001234-26-000001", "0000001234-26-000002"],
                "filingDate": ["2026-07-20", "2026-07-19"],
                "primaryDocument": ["notes.htm", "annual.htm"],
            }},
        }
        transport = httpx.MockTransport(lambda request: httpx.Response(200, content=json.dumps(payload)))
        candidates = list(SecClient("BondRadar test@example.com", transport=transport).recent_debt_candidates("1234"))
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].form, "424B5")
        self.assertIn("/1234/000000123426000001/notes.htm", candidates[0].document_url)

    def test_requires_identifying_user_agent(self):
        with self.assertRaises(ValueError):
            SecClient("anonymous")

    def test_parses_daily_master_index(self):
        content = """Description header
CIK|Company Name|Form Type|Date Filed|Filename
72971|WELLS FARGO & COMPANY|424B2|2026-07-20|edgar/data/72971/0000072971-26-000001.txt
1234|ANOTHER COMPANY|10-K|2026-07-20|edgar/data/1234/0000001234-26-000002.txt
"""
        candidates = list(parse_master_index(content))
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].accession_number, "0000072971-26-000001")
        self.assertEqual(candidates[0].document_url, "https://www.sec.gov/Archives/edgar/data/72971/0000072971-26-000001.txt")


class ExtractionTests(TestCase):
    document = """
        PROSPECTUS SUPPLEMENT
        Example Corporation
        $750,000,000 5.125% Senior Notes due 2031
        $1.5 billion 5.625% Senior Notes due 2036
    """

    def test_extracts_multiple_fixed_rate_tranches(self):
        classification = classify_document(self.document)
        tranches = extract_fixed_rate_tranches(self.document)
        self.assertTrue(classification.accepted)
        self.assertEqual(len(tranches), 2)
        self.assertEqual(tranches[0].issue_size, 750_000_000)
        self.assertEqual(tranches[1].maturity_year, 2036)

    def test_rejects_unsupported_document(self):
        result = classify_document("Offering of common stock and warrants")
        self.assertFalse(result.accepted)

    def test_processes_into_review_not_publication(self):
        record = IngestionRecord.objects.create(
            provider="SEC EDGAR", external_id="0000001234-26-000001", issuer_name="Example Corporation",
            document_type="424B5", document_url="https://www.sec.gov/example.htm", filed_on=date(2026, 7, 20),
            raw_metadata={"cik": "1234"},
        )
        bonds = process_record(record, self.document)
        record.refresh_from_db()
        self.assertEqual(len(bonds), 2)
        self.assertEqual(record.state, IngestionRecord.State.PROCESSED)
        self.assertTrue(all(bond.status == Bond.Status.REVIEW for bond in bonds))
        self.assertTrue(all(not bond.is_mock for bond in bonds))
        self.assertTrue(all(bond.maturity_date is None for bond in bonds))
        self.assertEqual(bonds[0].evidence.count(), 3)


class AiCommandTests(TestCase):
    def test_explanation_command_requires_api_key(self):
        with mock.patch.dict("os.environ", {"OPENAI_API_KEY": ""}):
            with self.assertRaisesMessage(CommandError, "OPENAI_API_KEY"):
                call_command("explain_bonds", limit=1)
