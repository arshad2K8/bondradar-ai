from django.contrib import admin
from .models import Bond, FieldEvidence, IngestionRecord, Issuer, SourceDocument


class SourceInline(admin.TabularInline):
    model = SourceDocument
    extra = 0


class EvidenceInline(admin.TabularInline):
    model = FieldEvidence
    extra = 0


@admin.register(Bond)
class BondAdmin(admin.ModelAdmin):
    list_display = ("name", "issuer", "coupon_rate", "maturity_date", "risk_level", "status", "extraction_confidence", "is_mock")
    list_filter = ("status", "risk_level", "currency", "coupon_type", "is_mock", "issuer__sector")
    search_fields = ("name", "issuer__name", "isin")
    inlines = (SourceInline, EvidenceInline)


@admin.register(Issuer)
class IssuerAdmin(admin.ModelAdmin):
    search_fields = ("name", "cik")

admin.site.register(SourceDocument)
admin.site.register(FieldEvidence)


@admin.register(IngestionRecord)
class IngestionRecordAdmin(admin.ModelAdmin):
    list_display = ("external_id", "issuer_name", "document_type", "filed_on", "state")
    list_filter = ("provider", "document_type", "state")
    search_fields = ("external_id", "issuer_name")
