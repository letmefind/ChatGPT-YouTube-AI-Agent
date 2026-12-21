"""Run from a source checkout, with no installation or Python dependencies."""
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent / "skills/youtube-ai-agent/scripts"))
    from studio.cli import main

    main()
