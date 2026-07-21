"""SEC EDGAR discovery boundary.

Network and source-specific behaviour lives here so another provider can implement
the same candidate shape without affecting views or models.
"""
from dataclasses import dataclass
from datetime import date
import re
from typing import Iterable

import httpx


@dataclass(frozen=True)
class FilingCandidate:
    cik: str
    issuer_name: str
    accession_number: str
    form: str
    filed_on: date
    primary_document: str
    archive_path: str = ""

    @property
    def document_url(self) -> str:
        if self.archive_path:
            return f"https://www.sec.gov/Archives/{self.archive_path}"
        accession = self.accession_number.replace("-", "")
        return f"https://www.sec.gov/Archives/edgar/data/{int(self.cik)}/{accession}/{self.primary_document}"


class SecClient:
    base_url = "https://data.sec.gov/submissions"

    def __init__(self, user_agent: str, timeout: float = 15.0, transport=None):
        if not user_agent or "@" not in user_agent:
            raise ValueError("SEC user agent must identify the application and include a contact email")
        self.client = httpx.Client(headers={"User-Agent": user_agent}, timeout=timeout, transport=transport)

    def recent_debt_candidates(self, cik: str) -> Iterable[FilingCandidate]:
        payload = self.client.get(f"{self.base_url}/CIK{int(cik):010d}.json").raise_for_status().json()
        recent = payload["filings"]["recent"]
        for index, form in enumerate(recent["form"]):
            if form not in {"424B2", "424B5"}:
                continue
            yield FilingCandidate(
                cik=str(payload["cik"]),
                issuer_name=payload["name"],
                accession_number=recent["accessionNumber"][index],
                form=form,
                filed_on=date.fromisoformat(recent["filingDate"][index]),
                primary_document=recent["primaryDocument"][index],
            )

    def daily_debt_candidates(self, filing_date: date) -> Iterable[FilingCandidate]:
        quarter = ((filing_date.month - 1) // 3) + 1
        stamp = filing_date.strftime("%Y%m%d")
        url = f"https://www.sec.gov/Archives/edgar/daily-index/{filing_date.year}/QTR{quarter}/master.{stamp}.idx"
        response = self.client.get(url).raise_for_status()
        yield from parse_master_index(response.text)

    def document_text(self, url: str) -> str:
        """Return readable text while retaining the official URL as provenance."""
        from bs4 import BeautifulSoup

        response = self.client.get(url).raise_for_status()
        return BeautifulSoup(response.text, "html.parser").get_text(" ", strip=True)


def parse_master_index(content: str) -> Iterable[FilingCandidate]:
    """Parse SEC's pipe-delimited daily master index."""
    for line in content.splitlines():
        parts = line.split("|")
        if len(parts) != 5:
            continue
        cik, company_name, form, filed_on, archive_path = parts
        if form not in {"424B2", "424B5"}:
            continue
        match = re.search(r"(\d{10}-\d{2}-\d{6})", archive_path)
        if not match:
            continue
        yield FilingCandidate(
            cik=cik,
            issuer_name=company_name,
            accession_number=match.group(1),
            form=form,
            filed_on=date.fromisoformat(filed_on),
            primary_document="",
            archive_path=archive_path,
        )
