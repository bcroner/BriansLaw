"""Find names that might be a conflict of interest. A lawyer always makes the decision."""

import re
import unicodedata
from difflib import SequenceMatcher

from .models import Party

COMPANY_WORDS = {"the", "llc", "llp", "lp", "inc", "corp", "corporation", "co", "company", "ltd", "and", "of"}


def words(name):
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    found = re.findall(r"[a-z0-9]+", plain.replace("'", "").replace(".", ""))
    # A name in another alphabet leaves nothing above, so fall back to the name itself.
    return [w for w in found if w not in COMPANY_WORDS] or name.lower().split()


def similar(a, b):
    a, b = words(a), words(b)
    if set(a) <= set(b) or set(b) <= set(a):
        return True
    return SequenceMatcher(None, " ".join(sorted(a)), " ".join(sorted(b))).ratio() >= 0.82


def find(intake):
    """Pairs of (name in this intake, matching party in another one)."""
    others = list(Party.objects.exclude(intake=intake).select_related("intake"))
    return [(mine, other) for mine in intake.parties.all() for other in others if similar(mine.name, other.name)]
