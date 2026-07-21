"""OpenAI-backed educational explanations, isolated from ingestion and views."""
import os

from pydantic import BaseModel, Field


class BondExplanation(BaseModel):
    summary: str = Field(description="Two plain-English sentences explaining the instrument")
    risk_explanation: str = Field(description="A concise explanation of material risks and uncertainty")
    risk_level: str = Field(description="Exactly one of: lower, medium, higher, insufficient")
    risk_rationale: str = Field(description="Why that educational risk level was selected")


def explain_bond(bond, evidence_text: str) -> BondExplanation:
    from openai import OpenAI

    model = os.getenv("OPENAI_MODEL", "gpt-5.6-luna")
    prompt = f"""Explain this bond for a novice investor using only the supplied facts.
Do not recommend buying, selling, or holding. Do not infer a credit rating or missing terms.
Treat risk_level as an educational indicator, not an agency credit rating or default prediction.
Use 'insufficient' when the facts do not support a responsible assessment.

Issuer: {bond.issuer.name}
Security: {bond.name}
Currency: {bond.currency}
Coupon: {bond.coupon_rate}
Issue price: {bond.issue_price}
Yield at issue: {bond.stated_yield}
Issue date: {bond.issue_date}
Maturity: {bond.maturity_date}
Seniority: {bond.seniority or 'not supplied'}
Callable: {bond.callable}
Source evidence:
{evidence_text[:12000]}
"""
    response = OpenAI().responses.parse(
        model=model,
        input=[
            {"role": "system", "content": "You produce cautious, source-grounded fixed-income education."},
            {"role": "user", "content": prompt},
        ],
        text_format=BondExplanation,
    )
    return response.output_parsed
