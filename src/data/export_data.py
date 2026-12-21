"""Zip the built data for upload as a private Kaggle dataset.

  data/export/cpt_data.zip   cpt/{urdu,english,mixes}/...   (M1)
  data/export/sft_data.zip   sft/{train,val}.jsonl          (M2)

Upload both zips to ONE Kaggle dataset (e.g. "llm-project-data"). The Kaggle
notebooks find the cpt/ and sft/ folders wherever Kaggle unpacks them.

Usage:  python -m src.data.export_data [--what cpt sft]
"""
import argparse
import zipfile

from src.common.log import get_logger
from src.common.paths import repo_path

log = get_logger("export_data")
PARTS = {"cpt": ["urdu", "english", "mixes"], "sft": ["."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--what", nargs="+", default=["cpt", "sft"], choices=list(PARTS))
    parser.add_argument("--out-dir", default="data/export")
    args = parser.parse_args()

    for what in args.what:
        root = repo_path("data") / what
        files = sorted(p for sub in PARTS[what] for p in (root / sub).glob("*")
                       if p.is_file() and p.suffix in (".jsonl", ".json", ".yaml"))
        out = repo_path(args.out_dir) / f"{what}_data.zip"
        out.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for path in files:
                z.write(path, f"{what}/{path.relative_to(root).as_posix()}")
        log.info("wrote %s (%d files, %.1f MB)", out, len(files), out.stat().st_size / 2**20)


if __name__ == "__main__":
    main()
