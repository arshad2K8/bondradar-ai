import os

from django.core.management.base import BaseCommand, CommandError

from bonds.models import Bond
from bonds.services.ai import explain_bond


class Command(BaseCommand):
    help = "Generate structured, educational OpenAI explanations for published bonds."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=5)
        parser.add_argument("--force", action="store_true", help="Replace existing explanations")

    def handle(self, *args, **options):
        if not os.getenv("OPENAI_API_KEY"):
            raise CommandError("Set OPENAI_API_KEY before generating explanations")
        bonds = Bond.objects.select_related("issuer").prefetch_related("evidence").filter(
            status=Bond.Status.PUBLISHED, is_mock=False
        )
        if not options["force"]:
            bonds = bonds.filter(summary="")
        updated = failed = 0
        for bond in bonds[:options["limit"]]:
            try:
                evidence = "\n".join(f"{item.field_name}: {item.value_text} — {item.quote}" for item in bond.evidence.all())
                result = explain_bond(bond, evidence)
                allowed = {choice for choice, _ in Bond.RiskLevel.choices}
                bond.summary = result.summary
                bond.risk_explanation = result.risk_explanation
                bond.risk_level = result.risk_level if result.risk_level in allowed else Bond.RiskLevel.INSUFFICIENT
                bond.risk_rationale = result.risk_rationale
                bond.save(update_fields=("summary", "risk_explanation", "risk_level", "risk_rationale", "updated_at"))
                updated += 1
            except Exception as exc:
                failed += 1
                self.stderr.write(f"Bond {bond.pk} failed: {exc}")
        self.stdout.write(self.style.SUCCESS(f"Generated {updated} explanation(s); {failed} failed."))
