from difflib import SequenceMatcher
from .models import SearchLog


def score(p, q):
    q = q.lower().strip()
    name, cat = p.name.lower(), p.category.name.lower()
    if name == q:
        return 100
    if name.startswith(q):
        return 80
    if q in name:
        return 60
    if q in cat:
        return 40
    close = max(SequenceMatcher(None, q, w).ratio() for w in name.split() + [cat, name])
    return int(close * 30) if close >= 0.6 else 0


def rank(products, q):
    """Mil-wala age, tarpor eki category, tarpor naam-er character mil onujayi baki sob."""
    scored = [(score(p, q), p) for p in products]
    cats = {p.category_id for s, p in scored if s}
    like = lambda p: SequenceMatcher(None, q.lower(), p.name.lower()).ratio()
    ordered = sorted(
        scored, key=lambda x: (-x[0], x[1].category_id not in cats, -like(x[1]))
    )
    return [p for _, p in ordered]


def _mine(request):
    if request.user.is_authenticated:
        return SearchLog.objects.filter(user=request.user)
    return SearchLog.objects.filter(
        user=None, session_key=request.session.session_key or "-"
    )


def remember(request, q, products):
    if not request.session.session_key:
        request.session.save()
    SearchLog.objects.create(
        user=request.user if request.user.is_authenticated else None,
        session_key=request.session.session_key,
        query=q[:100],
        category=", ".join(sorted({p.category.name for p in products if score(p, q)}))[
            :200
        ]
        or "Not found",
    )


def personalise(request, products):
    """Ager search onujayi product upore ana; notun search beshi gurutto pay."""
    recent = list(_mine(request).order_by("-id").values_list("query", flat=True)[:5])
    if not recent:
        return list(products)
    return sorted(
        products,
        key=lambda p: -sum(score(p, q) * (5 - i) for i, q in enumerate(recent)),
    )


def history(request):
    seen = (
        _mine(request)
        .filter(hidden=False)
        .order_by("-id")
        .values_list("query", flat=True)[:50]
    )
    return list(dict.fromkeys(seen))[:5]


def hide(request, q):
    _mine(request).filter(query=q).update(hidden=True)
