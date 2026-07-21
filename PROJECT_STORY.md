# BondRadar AI — Project Story

## Inspiration

Bond markets are enormous, but discovering a newly issued bond is still surprisingly difficult for an ordinary investor. Important terms are scattered across long prospectuses, pricing supplements and regulatory filings. Even after finding the documents, readers must distinguish coupon from yield, understand call provisions and decide which risks actually matter.

BondRadar AI started from a simple question: **what if a new bond could be as easy to inspect as a product card, while every important fact remained traceable to its official source?**

The goal is not to tell people what to buy. It is to make fixed-income discovery more transparent: find recent issues, extract their terms, explain their structure in plain English and compare opportunities without hiding uncertainty.

## What it does

BondRadar AI provides:

- A searchable, sortable catalogue of recently issued bonds
- Official SEC EDGAR source links and field-level evidence
- Side-by-side bond comparison
- Clear separation between sourced facts, illustrative data and generated explanations
- Plain-English bond and risk explanations using the OpenAI Responses API
- An educational Bond Knowledge section covering terminology, cash flows and trading mechanics
- A review-first workflow that prevents raw extraction results from silently becoming published financial facts

Users can sort by yield at issue, coupon, maturity, issue price, issue size or recency. Risk is displayed next to return-related information as an educational indicator, never as a promise or personalised recommendation.

## How we built it

BondRadar AI is a Django application with deliberately separated layers:

1. **Discovery:** scheduled commands read SEC daily indexes or issuer submission feeds and queue `424B2` and `424B5` filings.
2. **Classification:** deterministic rules reject equity offerings, autocallables, contingent-coupon notes and other unsupported structures.
3. **Extraction:** conventional fixed-rate tranches are split into canonical bond records with source evidence and confidence values.
4. **AI explanation:** the OpenAI Responses API produces structured novice-friendly summaries, risk explanations and an educational risk level using only supplied bond facts and evidence.
5. **Review:** Django Admin provides an audit point before records are verified or published.
6. **Presentation:** server-rendered Django templates provide catalogue, detail, comparison and educational pages without a heavy frontend framework.

The application remains usable without an OpenAI key: ingestion, deterministic extraction, browsing and comparison continue to work. AI enrichment is an explicit offline command, which keeps page loads reliable and avoids accidental repeated model spend.

## OpenAI usage

The OpenAI integration uses structured output rather than free-form text. For each bond, the model returns:

- A two-sentence plain-English overview
- A material-risk explanation
- One transparent educational risk category
- A rationale for that category

The prompt prohibits buy/sell recommendations, invented ratings and unsupported terms. When evidence is insufficient, the expected result is `Insufficient data`, not a guess.

## What we learned

The hardest part was not parsing percentages—it was preserving meaning and provenance.

A filing form is only a candidate signal. A single `424B5` may describe several bond tranches, while many `424B2` documents describe structured products rather than conventional bonds. Issuer, guarantor and parent company can be different legal entities. A maturity heading may provide only a year, and treating the filing date as the issue date creates a plausible-looking but incorrect record.

We learned to make uncertainty part of the data model. Missing values remain blank. Each extracted value can retain evidence. AI handles explanation, while calculations and validation remain deterministic.

We also learned that “higher coupon” and “higher yield” are not synonyms for “better investment.” Price, maturity, seniority, callability, currency and credit risk must be visible beside potential return.

## Challenges

### Separating conventional bonds from structured products

One SEC filing day produced hundreds of prospectus documents dominated by autocallable, linked and contingent-coupon products. Conservative classification was essential to avoid presenting them as ordinary fixed-rate bonds.

### Avoiding false precision

Prospectus headings often provide coupon, size and maturity year but omit exact dates, issue price or yield. The system intentionally refuses to manufacture those details.

### Data rights and market prices

Public regulatory filings are useful for issuance terms, but live prices and trade data have separate licensing conditions. The MVP therefore distinguishes issue terms from current executable market data and does not scrape commercial bond websites.

### Financial recommendation risk

The product uses neutral discovery language and transparent sorting. It does not produce a “best bond” score or personalised suitability decision. Generated risk indicators are educational summaries—not credit ratings or default predictions.

## What is next

- Broader extraction for floating-rate and fixed-to-floating bonds
- Stronger date, redemption and denomination extraction
- Licensed secondary-market trade data with timestamps
- Benchmark spread and deterministic yield calculations
- Watchlists and new-issue alerts
- Evaluation sets for extraction accuracy and explanation grounding
- UK and EU source adapters alongside SEC EDGAR

BondRadar AI’s long-term vision is a trustworthy research layer for primary fixed-income markets: broad enough to discover opportunities, simple enough for newcomers and rigorous enough to show where every fact came from.
