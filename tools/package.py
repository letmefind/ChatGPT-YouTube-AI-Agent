"""Build the portable plugin from an allowlist, without personal output or caches."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/brief-to-cut"
FILES = [ROOT / "plugin.json", ROOT / "LICENSE", SKILL / "SKILL.md",
         SKILL / "scripts/agent.py", *sorted((SKILL / "scripts/studio").glob("*.py"))]
FILES.extend(SKILL / "references" / name for name in (
    "channel.md", "model-guide.md", "direction.md", "experiments.md", "reference.json", "playbook.md", "voice.md", "hooks.json", "LICENSE-hooks.txt", "languages.json", "example.json"
))
FILES.extend(SKILL / "references" / f"example-{code}.json" for code in ("es", "de", "fr", "pt", "sv", "ar", "fa"))
FILES.extend(SKILL / "scripts/studio" / name for name in ("motion.cjs", "prepare.cjs", "jigsaw.cjs", "cut.cjs"))
FILES.extend(SKILL / "scripts" / name for name in ("package.json", "package-lock.json"))
FILES.append(SKILL / "agents/openai.yaml")
FILES.extend(SKILL / "assets" / name for name in ("direction.html", "schedule.html", "mark.svg", "review.html", "review.js", "glow.mp3", "studio.html", "studio.js"))
FILES.extend(SKILL / "assets" / f"{n:02}.jpg" for n in range(1, 6))

FILES.extend(SKILL / "assets/samples" / f"{name}.mp3" for name in (
    "af_heart", "am_michael", "bf_emma", "bm_george", "ff_siwis", "ef_dora", "em_alex", "pf_dora", "pm_alex"
))


def package(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        for file in FILES:
            if file.is_symlink() or not file.resolve().is_relative_to(ROOT):
                raise ValueError(f"Unexpected path {file}")
            archive.write(file, file.relative_to(ROOT))


if __name__ == "__main__":
    target = ROOT / "dist/brief-to-cut.zip"
    package(target)
    print(target)
