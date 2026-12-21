"""Build the portable plugin from an allowlist, without personal output or caches."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/youtube-ai-agent"
FILES = [ROOT / "plugin.json", ROOT / "LICENSE", SKILL / "SKILL.md",
         SKILL / "scripts/agent.py", *sorted((SKILL / "scripts/studio").glob("*.py"))]
FILES.extend(SKILL / "references" / name for name in (
    "playbook.md", "hooks.json", "LICENSE-hooks.txt", "example.json", "example-fa.json"
))


def package(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        for file in FILES:
            if file.is_symlink() or not file.resolve().is_relative_to(ROOT):
                raise ValueError(f"Unexpected path {file}")
            archive.write(file, file.relative_to(ROOT))


if __name__ == "__main__":
    target = ROOT / "dist/youtube-ai-agent-plugin.zip"
    package(target)
    print(target)
