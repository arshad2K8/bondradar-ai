from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


class Issuer(models.Model):
    name = models.CharField(max_length=240)
    cik = models.CharField(max_length=10, blank=True, unique=True, null=True)
    sector = models.CharField(max_length=120, blank=True)
    country = models.CharField(max_length=2, default="US")

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name


class IngestionRecord(models.Model):
    """A source item awaiting classification/extraction; it is not yet a bond."""

    class State(models.TextChoices):
        NEW = "new", "New"
        PROCESSED = "processed", "Processed"
        REJECTED = "rejected", "Rejected"
        FAILED = "failed", "Failed"

    provider = models.CharField(max_length=80)
    external_id = models.CharField(max_length=120)
    issuer_name = models.CharField(max_length=240)
    document_type = models.CharField(max_length=40)
    document_url = models.URLField(max_length=1000)
    filed_on = models.DateField()
    state = models.CharField(max_length=16, choices=State.choices, default=State.NEW)
    raw_metadata = models.JSONField(default=dict, blank=True)
    discovered_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-filed_on",)
        constraints = [models.UniqueConstraint(fields=("provider", "external_id"), name="unique_provider_record")]

    def __str__(self):
        return f"{self.provider}: {self.external_id}"


class Bond(models.Model):
    class Status(models.TextChoices):
        DETECTED = "detected", "Detected"
        REVIEW = "review", "Needs review"
        VERIFIED = "verified", "Verified"
        PUBLISHED = "published", "Published"

    class CouponType(models.TextChoices):
        FIXED = "fixed", "Fixed"
        FLOATING = "floating", "Floating"
        FIXED_FLOATING = "fixed_floating", "Fixed-to-floating"
        ZERO = "zero", "Zero coupon"

    class RiskLevel(models.TextChoices):
        LOWER = "lower", "Lower risk"
        MEDIUM = "medium", "Medium risk"
        HIGHER = "higher", "Higher risk"
        INSUFFICIENT = "insufficient", "Insufficient data"

    issuer = models.ForeignKey(Issuer, related_name="bonds", on_delete=models.PROTECT)
    name = models.CharField(max_length=280)
    isin = models.CharField(max_length=12, blank=True, db_index=True)
    currency = models.CharField(max_length=3, default="USD")
    issue_size = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    minimum_denomination = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    coupon_type = models.CharField(max_length=24, choices=CouponType.choices, default=CouponType.FIXED)
    coupon_rate = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)
    issue_price = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)
    stated_yield = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)
    issue_date = models.DateField()
    maturity_date = models.DateField(null=True, blank=True)
    seniority = models.CharField(max_length=120, blank=True)
    rating = models.CharField(max_length=30, blank=True)
    callable = models.BooleanField(default=False)
    summary = models.TextField(blank=True)
    risk_explanation = models.TextField(blank=True)
    risk_level = models.CharField(max_length=16, choices=RiskLevel.choices, default=RiskLevel.INSUFFICIENT)
    risk_rationale = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DETECTED)
    extraction_confidence = models.PositiveSmallIntegerField(
        default=0, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    is_mock = models.BooleanField(default=False, help_text="True when terms are illustrative rather than sourced facts.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-issue_date", "issuer__name")
        indexes = [models.Index(fields=("status", "issue_date"))]

    def __str__(self):
        return f"{self.issuer.name} — {self.name}"

    @property
    def years_to_maturity(self):
        if not self.maturity_date:
            return None
        return round((self.maturity_date - self.issue_date).days / 365.25, 1)


class SourceDocument(models.Model):
    class Kind(models.TextChoices):
        PROSPECTUS = "prospectus", "Prospectus"
        PRICING_SUPPLEMENT = "pricing_supplement", "Pricing supplement"
        FILING = "filing", "Regulatory filing"

    bond = models.ForeignKey(Bond, related_name="sources", on_delete=models.CASCADE)
    kind = models.CharField(max_length=30, choices=Kind.choices)
    title = models.CharField(max_length=280)
    url = models.URLField(max_length=1000)
    provider = models.CharField(max_length=120, default="SEC EDGAR")
    accession_number = models.CharField(max_length=40, blank=True)
    filed_at = models.DateTimeField(null=True, blank=True)
    retrieved_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class FieldEvidence(models.Model):
    bond = models.ForeignKey(Bond, related_name="evidence", on_delete=models.CASCADE)
    field_name = models.CharField(max_length=80)
    value_text = models.CharField(max_length=500)
    quote = models.TextField(blank=True)
    source = models.ForeignKey(SourceDocument, related_name="evidence", on_delete=models.CASCADE)
    confidence = models.PositiveSmallIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(100)])

    class Meta:
        ordering = ("field_name",)
        constraints = [models.UniqueConstraint(fields=("bond", "field_name", "source"), name="unique_field_evidence")]
