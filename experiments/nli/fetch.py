"""Download only the three files needed by the optional English verifier."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import httpx
from experiments.fetch_assets import check

BASE = "https://huggingface.co/cross-encoder/nli-deberta-v3-small/resolve/main/"
FILES = {
    "config.json": "885d0dceae8fa5c136da9209121ec9eb11160488e840de3bc1f29353674e5712",
    "tokenizer.json": "5124ef2ead1a10a717703bc436de7f353da76d6340e4587719b42b1693707964",
    "onnx/model_quint8_avx2.onnx": "03c2221313dc0c3eac9cec1f746d1319d33f2c2901fcce1c0f08f4daac9b6dae",
}


def fetch(root):
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as tmp:
        for name, digest in FILES.items():
            path = root / Path(name).name
            if path.exists():
                check(path, digest)
                continue
            temp = Path(tmp)/path.name
            with httpx.stream("GET", BASE+name, follow_redirects=True, timeout=120) as response:
                response.raise_for_status()
                with temp.open("wb") as f:
                    for chunk in response.iter_bytes():
                        f.write(chunk)
            check(temp, digest)
            temp.replace(path)


if __name__ == "__main__":
    fetch(Path(sys.argv[1]))
