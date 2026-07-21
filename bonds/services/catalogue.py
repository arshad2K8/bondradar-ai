from django.db.models import F, Q, QuerySet
from bonds.models import Bond


def published_bonds(params) -> QuerySet[Bond]:
    bonds = Bond.objects.select_related("issuer").filter(status=Bond.Status.PUBLISHED)
    if query := params.get("q", "").strip():
        bonds = bonds.filter(Q(name__icontains=query) | Q(issuer__name__icontains=query) | Q(isin__icontains=query))
    if currency := params.get("currency", "").strip():
        bonds = bonds.filter(currency=currency)
    if sector := params.get("sector", "").strip():
        bonds = bonds.filter(issuer__sector=sector)
    if max_maturity := params.get("max_maturity", "").strip():
        try:
            bonds = bonds.filter(maturity_date__year__lte=int(max_maturity))
        except ValueError:
            pass
    sort = params.get("sort", "newest")
    orderings = {
        "newest": (F("issue_date").desc(nulls_last=True), "issuer__name"),
        "yield_desc": (F("stated_yield").desc(nulls_last=True), F("issue_date").desc()),
        "coupon_desc": (F("coupon_rate").desc(nulls_last=True), F("issue_date").desc()),
        "maturity_asc": (F("maturity_date").asc(nulls_last=True), "issuer__name"),
        "maturity_desc": (F("maturity_date").desc(nulls_last=True), "issuer__name"),
        "price_asc": (F("issue_price").asc(nulls_last=True), F("issue_date").desc()),
        "size_desc": (F("issue_size").desc(nulls_last=True), F("issue_date").desc()),
    }
    return bonds.order_by(*orderings.get(sort, orderings["newest"]))
