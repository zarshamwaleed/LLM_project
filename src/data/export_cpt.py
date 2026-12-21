"""Zip the CPT data (pools, eval sets, manifests) for upload as a private Kaggle dataset.

Usage:  python -m src.data.export_cpt [--out data/export/cpt_data.zip]
On Kaggle the zip is unpacked to /kaggle/input/<dataset-name>/; point the CPT
config's `data_dir` there.
"""
import argparse
import zipfile

from src.common.config import get, load_config
from src.common.log import get_logger
from src.common.paths import repo_path

log = get_logger("export_cpt")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default="configs/cpt_data.yaml")
    parser.add_argument("--out", default="data/export/cpt_data.zip")
    args = parser.parse_args()

    cfg = load_config(args.config)
    data_dir = repo_path(get(cfg, "cpt_data.out_dir"))
    out = repo_path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(p for sub in ("urdu", "english", "mixes") for p in (data_dir / sub).glob("*")
                   if p.is_file())
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path in files:
            z.write(path, path.relative_to(data_dir).as_posix())
    log.info("wrote %s (%d files, %.1f MB)", out, len(files), out.stat().st_size / 2**20)


if __name__ == "__main__":
    main()
