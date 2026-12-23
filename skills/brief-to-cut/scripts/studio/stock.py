"""Opt-in Commons discovery and deterministic, local-only footage selection."""
import hashlib
from html import unescape
from itertools import zip_longest
import json
from pathlib import Path
import re
from urllib.parse import urlencode, urlsplit
import urllib.request

from . import cut, editorial, online, plan

LIMIT = 128 * 1024**2
AGENT = "BriefToCut/0.6 (https://github.com/letmefind/ChatGPT-YouTube-AI-Agent)"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1024**2), b""):
            h.update(chunk)
    return h.hexdigest()


def tokens(text):
    return set(re.findall(r"[^\W_]+", text.casefold())) - set("a the an of in at for to with video footage".split())


def score(query, text):
    wanted = tokens(query)
    matches = len(wanted & tokens(text))
    if not wanted or matches < min(2, len(wanted)) or matches * 3 < 2 * len(wanted):
        return 0
    return matches/len(wanted)


def fetch(url, limit):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.build_opener(online.NoRedirect()).open(req, timeout=40) as response:
        data = response.read(limit+1)
    if len(data) > limit:
        raise ValueError("Download exceeded the size limit")
    return data


def candidate(page):
    info = page["imageinfo"][0]
    meta = info["extmetadata"]

    def field(name):
        return " ".join(unescape(re.sub("<[^>]+>", "", meta.get(name, {}).get("value", ""))).split())

    license_id, name = field("License"), field("LicenseShortName")
    author = field("Artist")
    url = info["url"].split("?")[0]
    parsed = urlsplit(url)
    source = info["descriptionurl"].split("?")[0]
    size = info["size"]
    if ((license_id, name) not in {("pd", "Public domain"), ("cc0", "CC0")}
            or field("AttributionRequired") != "false" or not author or len(author) > 90
            or info["mime"] != "video/webm" or not 0 < size <= LIMIT
            or min(info["width"], info["height"]) < 720
            or parsed.scheme != "https" or parsed.netloc != "upload.wikimedia.org"
            or not re.fullmatch(r"/wikipedia/commons/[a-f0-9]/[a-f0-9]{2}/[^/]+\.webm", parsed.path, re.I)
            or not source.startswith("https://commons.wikimedia.org/wiki/File:")
            or type(page["pageid"]) is not int or page["pageid"] <= 0):
        return None
    terms = (page["title"][5:] + " " + field("ImageDescription"))[:800]
    return dict(file=f"commons-{page['pageid']}.webm", page=page["pageid"], source=source,
                terms=terms, credit=author+" / "+name, license=name, size=size, url=url)


def queries(story):
    shots = (scene.get("shot", {}) for scene in story["scenes"])
    return [s["query"] for s in shots
            if s.get("kind") == "media" and "query" in s and "file" not in s]


def source(queries, pages, take, out):
    if not 0 <= take <= 10 or not 1 <= len(queries)+len(pages) <= 20 or any(p < 1 for p in pages):
        raise ValueError("Use 1–20 terms or positive page IDs and --take 0–10")
    jobs = []
    for query in dict.fromkeys(queries):
        plan.clean(query, 100)
        jobs.append((query, dict(generator="search", gsrsearch=query+" filetype:video",
                                 gsrnamespace=6, gsrlimit=18)))
    if pages:
        jobs.append(("", dict(pageids="|".join(map(str, pages)))))
    out.mkdir(parents=True, exist_ok=False)
    groups, warnings, items, options = [], [], [], {}
    for term, params in jobs:
        args = dict(action="query", **params, prop="imageinfo", iiprop="url|extmetadata|size|mime", format="json")
        try:
            raw = json.loads(fetch("https://commons.wikimedia.org/w/api.php?"+urlencode(args), 4*1024**2))
            if "error" in raw:
                raise ValueError(raw["error"].get("code", "Commons error"))
            group = []
            for page in raw["query"]["pages"].values():
                if not page.get("imageinfo"):
                    continue
                row = candidate(page)
                if row and (not term or score(term, row["terms"])):
                    group.append(row)
            if term:
                groups.append(sorted(group, key=lambda x: -score(term, x["terms"])))
            else:
                for row in sorted(group, key=lambda x: pages.index(x["page"])):
                    options[row["page"]] = row
        except (OSError, ValueError, KeyError, TypeError, IndexError) as err:
            warnings.append(f"{term or 'page IDs'}: {err}")
    # Honor explicit selections, then give each query a turn before taking extras.
    for level in zip_longest(*groups):
        for row in level:
            if row:
                options.setdefault(row["page"], row)
    total = 0
    for row in options.values():
        if len(items) >= take:
            break
        if total + row["size"] > LIMIT*2:
            warnings.append("Batch size limit reached")
            continue
        total += row["size"]
        try:
            body = fetch(row["url"], row["size"])
            if len(body) != row["size"] or not body.startswith(b"\x1aE\xdf\xa3"):
                raise ValueError("Invalid WebM download")
            path = out / row["file"]
            with path.open("xb") as f:
                f.write(body)
            items.append(dict(row, sha256=digest(path)))
        except (OSError, ValueError) as err:
            warnings.append(f"{row['page']}: {err}")
    plan.dump(out/"candidates.json", dict(results=list(options.values()), warnings=warnings))
    plan.dump(out/"catalog.json", items)
    if not options or (take and not items):
        raise ValueError(f"No usable results. Check {out}/candidates.json and retry with a page ID.")
    return dict(candidates=len(options), downloaded=len(items), warnings=warnings, folder=str(out))


def prepare(story, assets, catalog):
    """Preflight every local candidate and requested topic before synthesizing audio."""
    items = plan.load(catalog)
    if not isinstance(items, list) or not items:
        raise ValueError("Expected a nonempty catalog array")
    options, hashes = {}, {}
    for item in items:
        plan.clean(item["terms"], 800)
        plan.clean(item["license"], 120)
        plan.clean(item["credit"], 120)
        entry = dict(kind="media", file=item["file"], start=item.get("start", 0))
        resolved = cut.resolve(dict(scenes=[dict(shot=entry)], sources=[]), assets)[0]
        path = Path(resolved["path"])
        if path not in hashes:
            hashes[path] = digest(path)
        if item.get("sha256", hashes[path]) != hashes[path]:
            raise ValueError(f"Media changed: {path.name}")
        item["sha256"] = hashes[path]
        plan.check_source(item["source"])
    for i, scene in enumerate(story["scenes"]):
        shot = scene.get("shot", {})
        if shot.get("kind") != "media" or "file" in shot or "query" not in shot:
            continue
        if any(k in shot for k in ("source", "credit", "start", "pin", "camera")):
            raise ValueError("Put footage credits, source and in-point in the catalog")
        ranked = sorted(items, key=lambda x: -score(shot["query"], x["terms"]))
        options[i] = [row for row in ranked if score(shot["query"], row["terms"])]
    missing = [f"{i+1} ({story['scenes'][i]['shot']['query']})"
               for i, rows in options.items() if not rows]
    if missing:
        raise ValueError("No close match for shot(s) " + ", ".join(missing))
    if not options:
        raise ValueError("Add a query to at least one unassigned media shot")
    cut.resolve(dict(story, scenes=[s if i not in options else dict(s, shot=dict(
        s["shot"], file=options[i][0]["file"])) for i, s in enumerate(story["scenes"])]), assets)
    return options


def assign(story, options, assets, data):
    sources, scenes, used, log = list(story["sources"]), list(story["scenes"]), {}, []
    # Reserve explicit in-points first, even for later shots and renamed copies.
    fixed = {row["sha256"] for rows in options.values() for row in rows}
    for i, scene in enumerate(scenes):
        if i in options:
            continue
        shot = scene.get("shot", {})
        if shot.get("kind") == "media" and Path(shot.get("file", "")).suffix.lower() in cut.CLIPS:
            key = digest(assets / shot["file"])
            if key in fixed:
                start = shot.get("start", 0)
                used.setdefault(key, []).append((start, start+data[i][1]-data[i][0]))
    for i, rows in options.items():
        shot = scenes[i]["shot"]
        length = data[i][1]-data[i][0]
        rejected = []
        for row in rows:
            start = row.get("start", 0)
            spans = used.setdefault(row["sha256"], [])
            try:
                if any(start < b and start+length > a for a, b in spans):
                    raise ValueError("Repeated footage")
                check = editorial.check_frames(assets/row["file"], length, start, candidate=True)
                if check["flags"]:
                    raise ValueError(check["flags"][0]["issue"] + " footage")
            except ValueError as err:
                rejected.append(dict(file=row["file"], reason=str(err)))
                continue
            if row["source"] not in sources:
                sources.append(row["source"])
            chosen = dict(shot, start=start, file=row["file"], credit=row["credit"],
                          source=sources.index(row["source"])+1)
            scenes[i] = dict(scenes[i], shot=chosen)
            spans.append((start, start+length))
            log.append(dict(shot=i+1, query=shot["query"], chosen=row, rejected=rejected))
            break
        else:
            raise ValueError(f"No usable clip for shot {i+1} ({length:.2f}s): {rejected}")
    return plan.validate(dict(story, scenes=scenes, sources=sources)), log
