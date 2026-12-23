"""Check an editor's observations and reject changes to the underlying viewer challenge."""
import math
import re
from urllib.parse import urlsplit

from . import editor, plan


def tile_title(side, sample):
    subject = "Animal" if sample else "Subject"
    return f"Can You Spot the {subject} in {side*side:,} Shuffled Tiles?"


def valid_run(item):
    run = item.get("run")
    if not isinstance(run, dict):
        return False
    grid, seed, photo = [run.get(k) for k in ("grid", "seed", "photo")]
    return (type(grid) is int and grid in (8, 14, 16, 28, 32)
            and type(seed) is int and 0 <= seed < 2**32
            and isinstance(photo, str) and (photo == "sample" or re.fullmatch("[0-9a-f]{64}", photo))
            and item["title"] == tile_title(grid, photo == "sample"))


def read(path):
    brief = plan.load(path)
    ref = brief["reference"]
    for field in ("url", "title", "mechanism", "viewer_question"):
        plan.clean(ref[field], 700)
    parsed = urlsplit(ref["url"])
    if parsed.scheme != "https" or not parsed.hostname or parsed.username is not None:
        raise ValueError("Supply the inspected HTTPS reference URL")
    beats = ref["observations"]
    if not isinstance(beats, list) or len(beats) < 3:
        raise ValueError("Record a visible opening, test and payoff. Titles alone cannot qualify.")
    last = -1
    for beat in beats:
        sec = beat["second"]
        if type(sec) not in (int, float) or not math.isfinite(sec) or sec < 0 or sec <= last:
            raise ValueError("Use increasing, non-negative timestamps")
        plan.clean(beat["seen"])
        last = sec
    if len({editor.norm(beat["seen"]) for beat in beats}) < 3:
        raise ValueError("The observations must describe three distinct moments")
    if not isinstance(brief["candidates"], list) or not brief["candidates"]:
        raise ValueError("Supply at least one original candidate")
    results, eligible, ids = [], [], set()
    required = ref.get("model_required")
    if required is not None:
        plan.clean(required)
    for item in brief["candidates"]:
        for field in ("id", "mechanism", "title", "model", "proof", "opening", "test", "reveal", "original_change"):
            plan.clean(item[field])
        if item["id"] in ids:
            raise ValueError("Duplicate candidate ID")
        ids.add(item["id"])
        reasons = []
        if editor.words(item["title"]) == editor.words(ref["title"]):
            reasons.append("Repeats the reference title")
        if item["mechanism"] != ref["mechanism"]:
            reasons.append("Changes the viewer challenge")
        if item["depends_on_test"] is not True:
            reasons.append("The story still works without the test")
        if item["viewer_can_check"] is not True:
            reasons.append("No visible comparison with a known answer")
        if required and editor.norm(item["model"]) != editor.norm(required):
            reasons.append("Substitutes a different model")
        proof = item["proof"]
        if proof not in ("local-jigsaw", "recorded"):
            reasons.append("Requires observed output or a runnable experiment")
        if proof == "local-jigsaw" and (item["model"] != "MobileNet V2" or
                                         item["mechanism"] != "visual-reconstruction"):
            reasons.append("The local renderer cannot demonstrate that claim")
        if proof == "local-jigsaw" and not valid_run(item):
            reasons.append("Title, grid, seed and photo must identify the runnable experiment")
        if proof == "recorded":
            steps = item.get("proof_scenes")
            if (not isinstance(steps, list) or len(steps) != 3 or
                    any(type(n) is not int or not 1 <= n <= 40 for n in steps)
                    or steps != sorted(set(steps))):
                reasons.append("Missing ordered input, action and outcome scene numbers")
        if not reasons:
            eligible.append(item)
        results.append({"id": item["id"], "reasons": reasons, "eligible": not reasons})
    return {"selected": eligible[0] if eligible else None, "decisions": results,
            "reference": ref, "basis": "Editor observations in priority order. Confirm the result before release."}


def select(path, proof=None):
    report = read(path)
    selected = report["selected"]
    if not selected:
        raise ValueError("No matching experiment. Revise the candidate pool. " +
                         " / ".join(r for row in report["decisions"] for r in row["reasons"]))
    if proof and selected["proof"] != proof:
        raise ValueError("The selected candidate needs " + selected["proof"] + " evidence")
    return report


def check_recording(report, storyboard, folder):
    """Bind the title and three named moments to distinct, local scene assets."""
    from hashlib import sha256
    selected = report["selected"]
    if editor.words(storyboard["title"]) != editor.words(selected["title"]):
        raise ValueError("The storyboard changed the selected title")
    steps = selected.get("proof_scenes")
    if (not folder or not isinstance(steps, list) or len(steps) != 3 or
            any(type(n) is not int or n < 1 or n > len(storyboard["scenes"]) for n in steps)
            or steps != sorted(set(steps))):
        raise ValueError("Identify three ordered proof_scenes and supply the recorded --assets")
    fingerprints = {}
    for i in range(1, len(storyboard["scenes"])+1):
        files = [folder / f"{i:02}{ext}" for ext in (".png", ".jpg", ".jpeg")]
        hits = [p for p in files if p.exists() or p.is_symlink()]
        if (len(hits) != 1 or hits[0].is_symlink() or not hits[0].is_file()
                or not hits[0].stat().st_size):
            raise ValueError(f"Provide exactly one approved still for shot {i}")
        if i in steps:
            fingerprints[str(i)] = sha256(hits[0].read_bytes()).hexdigest()
    if len(set(fingerprints.values())) != 3:
        raise ValueError("Opening, test and reveal require distinct evidence")
    report["proof_sha256"] = fingerprints


def looks_like_link(topic):
    return bool(re.search(r"(?:youtube\.com/(?:watch\?|shorts/|live/)|youtu\.be/)", topic, re.I))
