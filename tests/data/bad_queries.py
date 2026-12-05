"""Noisy queries with known targets and queries with no answer in the corpus."""

from tests.data.reranker_messy_notes import MESSY_CANDIDATES
from tests.data.vocabulary_mismatch import VOCABULARY_CANDIDATES

BAD_QUERY_CANDIDATES = {
    **VOCABULARY_CANDIDATES,
    "train_replacement": MESSY_CANDIDATES["train_replacement"],
    "class_credit": MESSY_CANDIDATES["class_credit"],
    "water_isolation": MESSY_CANDIDATES["water_isolation"],
}

BAD_QUERIES = (
    ("mria flite pickp purp li", "airport_pickup"),
    ("438 grei chr retu- no prnter qr??", "parcel_return"),
    ("mld behnd wardr... wash dry inside", "mold_prevention"),
    ("fern white pott wet wet drink??", "plant_overwatering"),
    ("bak brek disk rub aftr tyre off", "bike_brakes"),
    ("218 duplicate dep R-82 whre money", "payment_refund"),
    ("bok due extnsn if sumone waitng", "library_renewal"),
    ("heel hot sp--- hike boot eugh", "shoe_blisters"),
    ("4 -> 6 ppl recep x?? oven same", "recipe_scaling"),
    ("15:00 UK is LT?? 17?? calendar", "meeting_timezone"),
    ("https://example.com/travel/notice-17 0842 bus wher", "train_replacement"),
    ("kiln bust tues pymnt agn?? potter", "class_credit"),
    ("IMG_2117 tap drp silver thing not whole flat", "water_isolation"),
)

UNANSWERABLE_BAD_QUERIES = (
    ("...?? / ###", None),
    ("zzqfm blrrr 908771 ???", None),
    ("https://example.com/unknown/case-9174", None),
    ("passport renewl pic size 35x45 near me", None),
    ("how much 218", None),
)
