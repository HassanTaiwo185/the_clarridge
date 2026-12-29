"""Statistics and export rows. Cleans free-typed values from older applications."""
import re
from collections import Counter, defaultdict
from statistics import mean, median

UNKNOWN = "Unknown"
ALIASES = {"unilag": "University of Lagos", "oau": "Obafemi Awolowo University",
           "ui": "University of Ibadan", "unilorin": "University of Ilorin",
           "uniben": "University of Benin", "unn": "University of Nigeria, Nsukka",
           "uniport": "University of Port Harcourt", "lasu": "Lagos State University",
           "abu": "Ahmadu Bello University", "uniosun": "Osun State University"}


def clean(text, aliases=None):
    text = " ".join((text or "").split()).strip(" .")
    if not text:
        return UNKNOWN
    if aliases and text.lower() in aliases:
        return aliases[text.lower()]
    words = text.title().replace("'S", "'s").split()
    return " ".join(w.lower() if i and w in ("Of", "And", "The") else w for i, w in enumerate(words))


def parse_cgpa(text, scale=""):
    """Return (cgpa, scale) or (None, None). Scale is assumed 5.0 when not stated."""
    numbers = re.findall(r"\d+(?:\.\d+)?", (text or "").replace(",", "."))
    if not numbers:
        return None, None
    value = float(numbers[0])
    if not scale:
        scale = "4.0" if len(numbers) > 1 and float(numbers[1]) == 4 else "5.0"
    return (value, scale) if 0 <= value <= float(scale) else (None, None)


def degree_class(value, scale):
    if value is None:
        return UNKNOWN
    if scale != "5.0":
        return f"Other ({scale} scale)"
    for floor, name in ((4.5, "First Class"), (3.5, "Second Class Upper"),
                        (2.4, "Second Class Lower"), (1.5, "Third Class")):
        if value >= floor:
            return name
    return "Other"


def row(a):
    cgpa, scale = parse_cgpa(a.cgpa, a.cgpa_scale)
    level = re.search(r"[1-7]00", a.level or "")
    return {
        "id": a.id, "full_name": a.full_name, "email": a.email, "phone": a.phone_number,
        "date_applied": a.date_applied.date().isoformat(), "status": a.status,
        "programme": a.programme.name if a.programme else UNKNOWN,
        "track": a.get_track_display() or UNKNOWN,
        "country": a.country or UNKNOWN, "state": a.state or UNKNOWN,
        "zone": a.geopolitical_zone or UNKNOWN,
        "university": clean(a.university, ALIASES), "course": clean(a.course_of_study),
        "academic_status": a.get_academic_status_display() or UNKNOWN,
        "level": f"{level.group()} Level" if level else clean(a.level),
        "cgpa": cgpa, "cgpa_scale": scale or "", "degree_class": degree_class(cgpa, scale),
    }


def filtered_rows(queryset, params):
    rows = [row(a) for a in queryset.select_related("programme")]
    tests = {"programme": lambda r: r["programme"], "year": lambda r: r["date_applied"][:4],
             "country": lambda r: r["country"], "university": lambda r: r["university"],
             "course": lambda r: r["course"]}
    for key, get in tests.items():
        if params.get(key):
            rows = [r for r in rows if get(r) == params[key]]
    return rows


def distribution(rows, key):
    total = len(rows) or 1
    return [{"name": n, "count": c, "percent": round(100 * c / total, 1)}
            for n, c in Counter(r[key] for r in rows).most_common()]


def cgpa_summary(rows):
    values = [r["cgpa"] for r in rows if r["cgpa"] is not None and r["cgpa_scale"] == "5.0"]
    if not values:
        return {"count": 0}
    return {"count": len(values), "average": round(mean(values), 2), "median": round(median(values), 2),
            "highest": max(values), "lowest": min(values)}


def cgpa_by(rows, key):
    groups = defaultdict(list)
    for r in rows:
        groups[r[key]].append(r)
    return [{"name": n, **cgpa_summary(g)} for n, g in sorted(groups.items()) if cgpa_summary(g)["count"]]


def build_report(rows, all_rows):
    keys = ["programme", "track", "country", "state", "zone", "university", "course",
            "academic_status", "degree_class"]
    status = Counter(r["academic_status"] for r in rows)
    undergraduates = [r for r in rows if r["academic_status"] != "Graduate"]
    return {
        "total": len(rows),
        **{k: distribution(rows, k) for k in keys},
        "level": distribution(undergraduates, "level"),
        "undergraduate_to_graduate": round(status["Undergraduate"] / status["Graduate"], 2) if status["Graduate"] else None,
        "cgpa": cgpa_summary(rows),
        "cgpa_by_university": cgpa_by(rows, "university"),
        "cgpa_by_course": cgpa_by(rows, "course"),
        "trend": sorted(({"name": m, "count": c} for m, c in Counter(r["date_applied"][:7] for r in rows).items()),
                        key=lambda x: x["name"]),
        "years": sorted({r["date_applied"][:4] for r in all_rows}),
        "options": {k: sorted({r[k] for r in all_rows}) for k in ["programme", "country", "university", "course"]},
    }
