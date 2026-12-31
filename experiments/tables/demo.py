"""Download only the two verified QM9 papers into the local library."""
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.fetch_assets import fetch
from veriscope.config import setting


def main():
    folder = Path(setting("PAPERS", Path(__file__).resolve().parents[2] / "papers"))
    folder.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        fetch(root, qm9=True)
        for pdf in (root / "atoms").glob("*.pdf"):
            target = folder / pdf.name
            if target.exists():
                if target.read_bytes() != pdf.read_bytes():
                    raise FileExistsError(f"Different file at {target}")
            else:
                with target.open("xb") as stream:
                    stream.write(pdf.read_bytes())
            print(target)


if __name__ == "__main__":
    main()
