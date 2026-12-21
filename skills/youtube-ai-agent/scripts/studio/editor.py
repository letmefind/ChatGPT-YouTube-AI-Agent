"""Transparent editorial checks. Scores are editing hints, never forecasts."""
import csv
import json
import math
import re
import statistics
import unicodedata
from pathlib import Path

REF = Path(__file__).resolve().parents[2] / "references"
FORMULAS = json.loads((REF / "hooks.json").read_text(encoding="utf-8"))["hooks"]
FA = [
    r"\d+\s*(?:%|٪|درصد|از \d+)", r"این کانال|این سازنده", r"اشتباه|غلط",
    r"همه میگن|همه می گویند|برخلاف", r"نشونت|نشانت|نشان می", r"سریع ترین|بهترین|بدترین",
    r"در \d+ (?:دقیقه|ثانیه|ساعت)", r"امتحان کردم|تست کردم|آزمایش کردم",
    r"^(?:چرا|چطور|آیا|چگونه)|[؟?]$", r"قبل و بعد|قبلا", r"بررسی کردم|تحلیل کردم",
    r"ترکیب|با هم", r"قبل از|مراقب|هشدار", r"^\d+ ", r"مدرک|سند|تصویر صفحه",
    r"پنهان|مخفی", r"بدون|حتی یک", r"در برابر|مقایسه|کدام|کدوم",
    r"دلیل اصلی|از اینجا شروع", r"از امروز|هفته آینده|ماه بعد", r"^(?:اگه|اگر) (?:تو|شما)",
]
STOP = set("a an is the it to and how i in for of you your چرا چطور از به با رو را و در است که این یک".split())


def norm(s):
    return unicodedata.normalize("NFKC", s).lower().translate(
        str.maketrans("يكى۰۱۲۳۴۵۶۷۸۹", "یکی0123456789")
    ).replace("\u200c", " ").replace("ـ", "")


def words(s):
    return re.findall(r"[^\W_]+(?:'[^\W_]+)?", norm(s))


def formula(s):
    s = norm(s).strip()
    hits = [(sum(bool(re.search(p, s, re.I)) for p in f["match"]) +
             2 * len(re.findall(fa, s)), f["name"]) for f, fa in zip(FORMULAS, FA)]
    count, name = max(hits, key=lambda x: x[0])
    return name if count else "Unclassified"


def hook(s):
    w = words(s)
    if not w:
        raise ValueError("Empty hook")
    vocab = set(w)
    vague = vocab.intersection("insane huge amazing ultimate crazy بهترین عالی خفن شگفت".split())
    direct = set("you your تو شما اگه اگر".split())
    risk = set("lost lose fail stop waste cost risk before مشکل هزینه خطر اشتباه مشکل قبل گیر".split())
    question = set("why which what how but until چرا چطور چگونه کدام اما چی چیه".split())
    digits = len(re.findall(r"\d+", s))
    parts = {
        "specificity": min(100, max(0, 40 + 22 * digits - 12 * len(vague))),
        "address": 30 + 35 * bool(vocab & direct) + 25 * bool(set(w[:6]) & direct),
        "stakes": 25 + 50 * bool(risk & vocab) + 15 * bool(digits),
        "curiosity": 25 + 40 * bool(vocab & question) + 25 * s.strip().endswith(("?", "؟")),
        "brevity": max(10, 100 - 8 * max(0, 9 - len(w), len(w) - 24)),
    }
    value = round(0.6 * statistics.mean(parts.values()) + 0.4 * min(parts.values()))
    return dict(text=s, score=value, properties=parts, formula=formula(s))


def pairing(title, thumb):
    shared = (set(words(title)) & set(words(thumb))) - STOP
    issues = []
    if len(title) > 60:
        issues.append("long title")
    if len(words(thumb)) > 3:
        issues.append("more than three thumbnail words")
    if shared:
        issues.append("repeated: " + ", ".join(sorted(shared)))
    if not words(title) or not words(thumb):
        issues.append("missing title or thumbnail text")
    return dict(score=100 - 20 * len(issues), issues=issues, mobile_preview=title[:40])


def rank(rows):
    if not isinstance(rows, list):
        raise ValueError("Use an array of independent, comparable observations (not discovery data)")
    groups = {}
    for row in rows:
        views = row["views"]
        if type(views) is not int or views < 0 or not row["channel"] or not row["title"]:
            raise ValueError("Expected channel, title and nonnegative integer views")
        groups.setdefault(row["channel"], []).append(row)
    result, skipped = [], []
    for channel, sample in groups.items():
        median = statistics.median(v["views"] for v in sample)
        if len(sample) < 4 or not median:
            skipped.append(channel)
            continue
        for item in sample:
            result.append(dict(channel=channel, title=item["title"], median=median,
                               multiple=round(item["views"] / median, 2), formula=formula(item["title"])))
    return dict(ranked=sorted(result, key=lambda r: -r["multiple"]), skipped=skipped)


def stamp(t, srt=False):
    sec, ms = divmod(round(t * 1000), 1000)
    minutes, s = divmod(sec, 60)
    h, m = divmod(minutes, 60)
    prefix = f"{h:02d}:" if h or srt else ""
    return prefix + f"{m:02d}:{s:02d}" + (f",{ms:03d}" if srt else "")


def seconds(t):
    parts = [float(p) for p in t.replace(",", ".").split(":")]
    return sum(v * 60**i for i, v in enumerate(reversed(parts)))


def cues(path):
    raw = Path(path).read_text(encoding="utf-8-sig")
    pattern = r"(?m)^[ \t]*([\d:.,]+)\s*-->\s*([\d:.,]+)[^\n]*\n(.+?)(?=\n\s*\n|\Z)"
    data = [(seconds(a), seconds(b), re.sub("<[^>]+>", "", " ".join(t.split())))
            for a, b, t in re.findall(pattern, raw, re.S)]
    if not data or any(a >= b or not t or (i and a < data[i-1][0])
                       for i, (a, b, t) in enumerate(data)):
        raise ValueError("Provide ordered SRT or WebVTT with blank lines between cues")
    return data


def edit(data):
    cuts, previous = [], None
    for i, (a, b, text) in enumerate(data):
        if i and a - data[i-1][1] > .55:
            cuts.append(("gap", round(data[i-1][1] + .2, 3), round(a - .2, 3)))
        w = words(text)
        if w and set(w) <= {"um", "uh", "hmm", "آم", "ام", "اوم", "خب", "یعنی"}:
            cuts.append(("filler", a, b))
        elif w:
            if previous and len(w) >= 3 and previous[2][:5] == w[:5]:
                cuts.append(("restart", previous[0], previous[1]))
            previous = (a, b, w)
    return sorted(cuts, key=lambda x: x[1])


def chapters(data, target=7):
    total = int(data[-1][1])
    if total < 30:
        return []
    def weight(i):
        def terms(span):
            return set(words(" ".join(t for _, _, t in span))) - STOP
        left, right = terms(data[max(0, i-3):i]), terms(data[i:i+3])
        overlap = len(left & right) / max(1, len(left | right))
        return data[i][0] - data[i-1][1] - overlap
    starts = {0: data[0][2]}
    for i in sorted(range(1, len(data)), key=weight, reverse=True):
        t = int(data[i][0])
        if len(starts) >= target:
            break
        if total - t >= 10 and all(abs(t - x) >= 10 for x in starts):
            starts[t] = data[i][2]
    return [stamp(t) + " " + " ".join(starts[t].split()[:6])
            for t in sorted(starts)] if len(starts) >= 3 else []


def retention(path, axis, duration, transcript=()):
    if axis == "percent" and (not duration or not math.isfinite(duration) or duration <= 0):
        raise ValueError("Percent positions require a positive --duration in seconds")
    points = []
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        for i, row in enumerate(csv.reader(file)):
            if not row:
                continue
            if len(row) != 2:
                raise ValueError("Expected a two-column CSV")
            try:
                x, y = [float(c.strip().rstrip("%")) for c in row]
            except ValueError:
                if i == 0 and not re.search(r"\d", "".join(row)):
                    continue
                raise
            if not all(map(math.isfinite, (x, y))) or min(x, y) < 0 or (axis == "percent" and x > 100):
                raise ValueError("Invalid retention point")
            t = x if axis == "seconds" else x * duration / 100
            if points and t <= points[-1][0]:
                raise ValueError("Retention positions must increase")
            points.append((t, y))
    if len(points) < 2:
        raise ValueError("Need at least two retention samples")
    drops = []
    for (a, p), (b, q) in zip(points, points[1:]):
        if q < p:
            drops.append(dict(start=a, end=b, points=round(p-q, 3),
                              spoken=" ".join(t for s, e, t in transcript if s < b and e > a)))
    early = [p for p in points if p[0] <= 30]
    opening = None
    if len(early) > 1:
        opening = dict(start=early[0][0], end=early[-1][0], points=round(early[0][1]-early[-1][1], 3))
    return dict(opening=opening, largest_drops=sorted(drops, key=lambda x: -x["points"])[:5])
