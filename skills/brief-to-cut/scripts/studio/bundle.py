"""Stage an atomic review folder. All catalog matching runs locally."""
from shutil import copyfile
from pathlib import Path
from tempfile import TemporaryDirectory

from . import editorial, stock, replay, audio, media, cut, director, voice as speech
from .review import dashboard
from .editor import LANGUAGES, DEMO_ART, chapters, hook, pairing, stamp
from .plan import dump, validate


def build(plan, output, render=False, voice="none", assets=None, *, cfg=None, music=None,
          experiment=None, decision=None, catalog=None, freeze=False, openings=None):
    validate(plan)
    cfg = cfg or speech.resolve(speech.Voice(engine=voice, language=plan["language"]))
    voice = cfg.engine
    if not render and (voice != "none" or music):
        raise ValueError("Use --render for media")
    directed = "direction" in plan or any("shot" in scene for scene in plan["scenes"])
    if (catalog or freeze) and (not directed or not render):
        raise ValueError("Use --catalog and --freeze with a directed render")
    if (catalog or openings) and (decision or experiment):
        raise ValueError("Keep the original recorded evidence and script")
    if catalog and not assets:
        raise ValueError("Use --catalog with --assets")
    if openings:
        from .plan import load
        if voice == "files":
            raise ValueError("Do not change the script under recorded narration")
        plan, ranked = editorial.choose(plan, load(openings))
    if directed:
        if experiment:
            raise ValueError("Keep recorded experiment evidence in its dedicated renderer")
        if decision:
            # The evidence check verifies numbered stills. Never let a custom shot replace them.
            plan = dict(plan, scenes=[{**scene, "shot": {"kind": "media"}} for scene in plan["scenes"]])
        direction = director.defaults(plan["title"], plan["format"],
                                      {k:v for k,v in plan.get("direction", {}).items() if v != "auto"})
        plan = dict(plan, direction=direction)
    if cfg.music == "score" and (not directed or not render):
        raise ValueError("Use score with a directed render")
    if render:
        if directed:
            if catalog:
                options = stock.prepare(plan, assets, catalog)
            else:
                shots = cut.resolve(plan, assets)
            cut.preflight()
        audio.preflight(cfg, music)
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
        data, timings = media.timing(plan, cfg, assets, work)
        if catalog:
            plan, selections = stock.assign(plan, options, assets, data)
            dump(stage / "footage.json", selections)
            shots = cut.resolve(plan, assets)
        if render and directed and any("framing" in s for s in shots):
            plan = editorial.frame_stills(plan, shots)
            shots = cut.resolve(plan, assets)
        scenes = plan["scenes"]
        lines, methods = media.captions(plan, data, timings)
        outline = [(a, b, scene["heading"]) for (a, b, _), scene in zip(data, scenes)]
        lang = plan["language"]
        marks = chapters(outline, lang=lang) if plan["format"] != "short" else []
        report = dict(timeline=[[round(a, 3), round(b, 3)] for a, b, _ in data],
                      duration=round(data[-1][1], 3), voice=voice, chapters=marks,
                      caption_timing=methods, music="custom" if music and music != speech.GLOW else cfg.music,
                      hook=hook(scenes[0]["narration"], lang),
                      packaging=pairing(plan["title"], plan["thumbnail"], lang))
        report["editorial"] = editorial.review(plan, data)
        if openings:
            report["editorial"].update(ranked)
        if catalog:
            report["footage_log"] = "footage.json"
        if decision:
            dump(stage / "selection.json", decision)
            report["selection"] = decision["selected"]["id"]
        if experiment:
            from .plan import load
            trial = load(experiment / "trial.json")
            report["experiment"] = dict(guesses=trial["guesses"], correct=trial["correct"],
                                        total=trial["side"]**2, evidence="trial.json")
        if directed:
            dump(stage / "direction.json", direction)
            report["direction"] = direction
            if direction.get("duration"):
                report["requested_seconds"] = direction["duration"]
                report["error_frames"] = round((data[-1][1]-direction["duration"])*24)
        if render and directed:
            report["visuals"] = "directed"
            report.update(cut.report(shots, data, direction["content"]))
        elif render and not experiment:
            complete = assets and all(any((assets / f"{i:02}{ext}").is_file() for ext in cut.STILLS)
                                      for i in range(1, len(scenes)+1))
            report["visuals"] = "illustrated" if complete else "layout preview only"
        report.setdefault("review_notes", []).extend(report["editorial"]["notes"])
        description = "\n\n".join(x for x in (plan["description"], "\n".join(marks),
                                               "\n".join(plan["sources"])) if x)
        if voice != "none":
            dump(stage / "voice.json", cfg.public())
        if voice == "openai":
            report["review_notes"].append(
                "Compare each recording with the script, including names and numbers. "
                "The provider transcript check cannot verify pronunciation or the actual audio.")
        if voice not in ("none", "files"):
            description += "\n\n" + LANGUAGES[lang]["disclosure"]
        if len(description.encode()) > 5000:
            report["description_overflow"] = True
            report.setdefault("review_notes", []).append(
                "Keep source credits. Edit metadata.json to fit the 5,000-byte limit before upload.")
        metadata = dict(title=plan["title"], description=description, tags=plan["tags"])
        dump(stage / "metadata.json", metadata)
        dump(stage / "plan.json", plan)
        dump(stage / "report.json", report)
        srt = "\n".join(f"{i}\n{stamp(a, True)} --> {stamp(b, True)}\n{line}\n"
                        for i, (a, b, line) in enumerate(lines, 1))
        script = "\n\n".join(f'{stamp(a)}   {s["heading"]}\n{s["narration"]}\n[{s["visual"]}]'
                             for (a, _, _), s in zip(data, scenes))
        illustrated = assets == DEMO_ART and not render
        if illustrated:
            for index in range(1, len(scenes) + 1):
                name = f"{index:02}.jpg"
                copyfile(assets / name, stage / name)
        for name, content in {"captions.srt": srt, "script.txt": script, "description.txt": description,
                              "index.html": dashboard(plan, report, render, description, illustrated)}.items():
            (stage / name).write_text(content, encoding="utf-8")
        if experiment:
            from .experiment import render as render_experiment
            render_experiment(experiment, stage, data, lines, cfg, music)
        elif render and directed:
            cut.render(stage, work, plan, shots, data, lines, cfg, music)
        elif render:
            media.render(plan, stage, data, lines, assets, work, cfg, music)
        if render:
            report["verification"] = media.verify(stage / "video.mp4", data[-1][1], lines,
                                                  (1080, 1920) if experiment else cut.dimensions(plan) if directed else media.dimensions(plan))
            if directed:
                report["frame_review"] = editorial.check_frames(stage/"video.mp4", data[-1][1])
                for flag in report["frame_review"]["flags"]:
                    report["review_notes"].append(
                        f"Inspect {flag['issue']} frames from {flag['start']} to {flag['end']} seconds.")
                if freeze:
                    replay.freeze(stage, plan, shots, data, lines, cfg, music)
                    report["replay"] = "replay/lock.json"
                (stage/"index.html").write_text(dashboard(plan, report, render, description, illustrated),
                                                encoding="utf-8")
            if "requested_seconds" in report:
                report["error_frames"] = round((report["verification"]["duration"]-report["requested_seconds"])*24)
                if report["error_frames"]:
                    raise ValueError("Rendered frame count missed the requested runtime")
            dump(stage / "report.json", report)
        stage.rename(folder)
    return dict(review=str(folder / "index.html"), duration=report["duration"], rendered=render, voice=voice)
