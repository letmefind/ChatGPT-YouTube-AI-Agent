"""Stage an atomic review folder. Only explicit cloud narration uses the network."""
from shutil import copyfile
from pathlib import Path
from tempfile import TemporaryDirectory

from . import audio, media, cut, director, voice as speech
from .review import dashboard
from .editor import LANGUAGES, DEMO_ART, chapters, hook, pairing, stamp
from .plan import dump, validate


def build(plan, output, render=False, voice="none", assets=None, *, cfg=None, music=None,
          experiment=None, decision=None):
    validate(plan)
    cfg = cfg or speech.resolve(speech.Voice(engine=voice, language=plan["language"]))
    voice = cfg.engine
    if not render and (voice != "none" or music):
        raise ValueError("Use --render for media")
    directed = "direction" in plan or any("shot" in scene for scene in plan["scenes"])
    if directed:
        if experiment or decision:
            raise ValueError("Keep recorded experiment evidence in its dedicated renderer")
        direction = director.defaults(plan["title"], plan["format"],
                                      {k:v for k,v in plan.get("direction", {}).items() if v != "auto"})
        plan = dict(plan, direction=direction)
    if cfg.music == "score" and (not directed or not render):
        raise ValueError("Use score with a directed render")
    if render:
        if directed:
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
        scenes = plan["scenes"]
        lines, methods = media.captions(plan, data, timings)
        outline = [(a, b, scene["heading"]) for (a, b, _), scene in zip(data, scenes)]
        lang = plan["language"]
        marks = chapters(outline, lang=lang) if plan["format"] == "wide" else []
        report = dict(timeline=[[round(a, 3), round(b, 3)] for a, b, _ in data],
                      duration=round(data[-1][1], 3), voice=voice, chapters=marks,
                      caption_timing=methods, music="custom" if music and music != speech.GLOW else cfg.music,
                      hook=hook(scenes[0]["narration"], lang),
                      packaging=pairing(plan["title"], plan["thumbnail"], lang))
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
        if render and directed:
            report["visuals"] = "directed"
            report.update(cut.report(shots, data))
        elif render and not experiment:
            complete = assets and all(any((assets / f"{i:02}{ext}").is_file() for ext in cut.STILLS)
                                      for i in range(1, len(scenes)+1))
            report["visuals"] = "illustrated" if complete else "layout preview only"
        description = "\n\n".join(x for x in (plan["description"], "\n".join(marks),
                                               "\n".join(plan["sources"])) if x)
        if voice != "none":
            dump(stage / "voice.json", cfg.public())
        if voice not in ("none", "files"):
            description += "\n\n" + LANGUAGES[lang]["disclosure"]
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
            dump(stage / "report.json", report)
        stage.rename(folder)
    return dict(review=str(folder / "index.html"), duration=report["duration"], rendered=render, voice=voice)
