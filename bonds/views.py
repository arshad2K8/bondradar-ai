from django.http import Http404
from django.shortcuts import get_object_or_404, render

from .models import Bond
from .services.catalogue import published_bonds


def catalogue(request):
    bonds = published_bonds(request.GET)
    context = {
        "bonds": bonds,
        "currencies": Bond.objects.filter(status=Bond.Status.PUBLISHED).values_list("currency", flat=True).distinct().order_by("currency"),
        "sectors": Bond.objects.filter(status=Bond.Status.PUBLISHED).exclude(issuer__sector="").values_list("issuer__sector", flat=True).distinct().order_by("issuer__sector"),
    }
    return render(request, "bonds/catalogue.html", context)


def detail(request, pk):
    bond = get_object_or_404(
        Bond.objects.select_related("issuer").prefetch_related("sources", "evidence__source"),
        pk=pk,
        status=Bond.Status.PUBLISHED,
    )
    return render(request, "bonds/detail.html", {"bond": bond})


def compare(request):
    raw_ids = request.GET.getlist("bond")
    try:
        ids = list(dict.fromkeys(int(value) for value in raw_ids))
    except ValueError as exc:
        raise Http404("Invalid bond selection") from exc
    bonds_by_id = {bond.id: bond for bond in Bond.objects.select_related("issuer").filter(id__in=ids, status=Bond.Status.PUBLISHED)}
    bonds = [bonds_by_id[pk] for pk in ids if pk in bonds_by_id][:4]
    return render(request, "bonds/compare.html", {"bonds": bonds})


def knowledge(request):
    return render(request, "bonds/knowledge.html")
