"""Make a reviewable, local production folder. No network access."""
from html import escape as e
from pathlib import Path
from tempfile import TemporaryDirectory

from . import media
from .editor import chapters, hook, pairing, stamp
from .plan import dump, validate


def dashboard(plan, report, video, text):
    fa = plan["language"] == "fa"

    def t(en, persian):
        return persian if fa else en

    def links():
        return "".join(f'<p><a rel="noreferrer" href="{e(u)}">{e(u)}</a></p>' for u in plan["sources"])

    rows = "".join(
        f'<article><time dir="ltr">{stamp(a)}</time><div><h3>{e(scene["heading"])}</h3>'
        f'<p>{e(scene["narration"])}</p><small>{e(scene["visual"])}</small></div></article>'
        for (a, b), scene in zip(report["timeline"], plan["scenes"])
    )
    player = ('<video src="video.mp4" controls preload="metadata" playsinline></video>'
              if video else f'<div class="poster">{e(plan["thumbnail"])}</div>')
    return f"""<!doctype html>
<html lang="{plan['language']}" dir="{'rtl' if fa else 'ltr'}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; media-src 'self' file:">
<title>{e(plan["title"])}</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f6f5ee;color:#101825;font:17px/1.6 Arial,Tahoma,sans-serif}}
main{{margin:auto;max-width:1180px;padding:24px 5% 90px}}header,nav,article{{display:flex;align-items:baseline;gap:22px}}
header{{border-bottom:2px solid;justify-content:space-between;font-size:14px;padding-block:0 12px}}
b{{background:#d6fa61;padding:3px 10px}}h1{{font-size:clamp(34px,5vw,68px);line-height:1.15;max-width:930px;margin:40px 0 16px}}
h2{{margin:36px 0 10px}}h3,p{{margin:0 0 7px}}aside{{position:sticky;top:24px}}
section{{margin-top:32px;display:grid;grid-template-columns:38% 1fr;gap:6%;align-items:start}}
article{{border-top:1px solid #c7c9c4;padding:22px 0}}small{{color:#465469;display:block}}
video,.poster{{display:block;width:100%;max-height:77vh;background:#101825;color:#d6fa61}}
.poster{{font-size:40px;line-height:1.15;padding:20% 10%;font-weight:700}}
time{{color:#3354b3;font:bold 15px monospace}}nav{{margin:14px 0;flex-wrap:wrap;gap:5px 16px}}
a{{color:#233f9c;text-underline-offset:4px}}pre{{font:inherit;white-space:pre-wrap}}
div,article,p,pre{{min-width:0;overflow-wrap:anywhere}}section h2:first-child{{margin-top:0}}
@media(max-width:720px){{section{{display:block}}aside{{position:static;margin-bottom:32px}}video{{max-height:60vh}}}}
</style>
<main><header><strong>YouTube AI Agent</strong><b>{t("Review copy","نسخهٔ بازبینی")}</b></header>
<h1>{e(plan["title"])}</h1><p>{e(plan["angle"])}</p>
<section><aside>{player}
<nav><a href="plan.json">{t("Plan","طرح")}</a><a href="captions.srt">{t("Subtitles","زیرنویس")}</a>
<a href="report.json">{t("Checks","بررسی")}</a>
{'<a href="thumbnail.jpg">'+t("Cover","کاور")+'</a>' if video else ''}</nav>
<small>{t("Audio","صدا")} · {e(report['voice'])} &nbsp; / &nbsp; {stamp(report['duration'])}
 &nbsp; / &nbsp; {t("Opening score","امتیاز شروع")} {report["hook"]["score"]}/100</small>
</aside><div><h2>{t("Shot list","نمای صحنه‌ها")}</h2>{rows}
<h2>{t("Description","توضیحات")}</h2><pre>{e(text)}</pre>
<p>{e(" · ".join(plan['tags']))}</p>{links()}
</div></section></main></html>"""


def build(plan, output, render=False, voice="none", assets=None):
    validate(plan)
    if voice == "files" and assets is None:
        raise ValueError("--voice files requires --assets with numbered WAV files")
    if assets is not None and not assets.is_dir():
        raise ValueError("Media directory not found")
    folder = Path(output).resolve()
    if folder.exists():
        raise ValueError(f"{folder} already exists. Choose a fresh --out directory.")
    folder.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder.parent) as tmp:
        work = Path(tmp)
        stage = work / "bundle"
        stage.mkdir()
        data = media.timing(plan, voice, assets, work)
        scenes = plan["scenes"]
        lines = media.captions(plan, data)
        outline = [(a, b, scene["heading"]) for (a, b, _), scene in zip(data, scenes)]
        marks = chapters(outline) if plan["format"] == "wide" else []
        report = dict(timeline=[[round(a, 3), round(b, 3)] for a, b, _ in data],
                      duration=round(data[-1][1], 3), voice=voice, chapters=marks,
                      hook=hook(scenes[0]["narration"]),
                      packaging=pairing(plan["title"], plan["thumbnail"]))
        description = "\n\n".join(x for x in (plan["description"], "\n".join(marks),
                                               "\n".join(plan["sources"])) if x)
        if voice in ("say", "espeak", "elevenlabs"):
            description += "\n\n" + ("صدای گوینده مصنوعی است." if plan["language"] == "fa"
                                      else "Narration uses a synthetic voice.")
        if len(description.encode()) > 5000:
            raise ValueError("Shorten description or sources to fit the 5,000-byte upload limit")
        metadata = dict(title=plan["title"], description=description, tags=plan["tags"])
        dump(stage / "metadata.json", metadata)
        dump(stage / "plan.json", plan)
        dump(stage / "report.json", report)
        srt = "\n".join(f"{i}\n{stamp(a, True)} --> {stamp(b, True)}\n{line}\n"
                        for i, (a, b, line) in enumerate(lines, 1))
        script = "\n\n".join(f'{stamp(a)}   {s["heading"]}\n{s["narration"]}\n[{s["visual"]}]'
                             for (a, _, _), s in zip(data, scenes))
        for name, content in {"captions.srt": srt, "script.txt": script, "description.txt": description,
                              "index.html": dashboard(plan, report, render, description)}.items():
            (stage / name).write_text(content, encoding="utf-8")
        if render:
            media.render(plan, stage, data, lines, assets, work)
        stage.rename(folder)
    return dict(review=str(folder / "index.html"), duration=report["duration"], rendered=render, voice=voice)
