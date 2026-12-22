"""Explicit, verified download for the optional local speech engine."""
import hashlib
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {
    "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}


def directory():
    return Path(os.getenv("BTC_KOKORO_DIR", "models/kokoro")).expanduser().resolve()


def verify(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"Unexpected checksum for {path.name}. Check the model release and destination.")


def install():
    root = directory()
    root.mkdir(exist_ok=True, parents=True)
    for name, expected in FILES.items():
        dest = root / name
        if dest.exists():
            verify(dest, expected)
            continue
        with TemporaryDirectory(dir=root) as tmp:
            candidate = Path(tmp) / name
            try:
                with urlopen(RELEASE + name, timeout=180) as res, candidate.open("xb") as out:
                    while chunk := res.read(1024 * 1024):
                        out.write(chunk)
                        if out.tell() > 350_000_000:
                            raise ValueError("Unexpected model file size")
            except OSError:
                raise RuntimeError(f"Cannot download {name}. See the manual setup in the voice guide.") from None
            verify(candidate, expected)
            os.link(candidate, dest)
    return dict(directory=str(root), verified=list(FILES))
