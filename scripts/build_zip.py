"""Build the flat archive expected by TRMNL's private-plugin importer."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
FILES = ("settings.yml", "transform.py", "full.liquid", "half_horizontal.liquid",
         "half_vertical.liquid", "quadrant.liquid")


def build():
    target = ROOT / "techzei-trmnl-dashboard.zip"
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        for name in FILES:
            entry = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, (ROOT / "plugin" / name).read_bytes())
    print(f"Built {target.name}: {target.stat().st_size} bytes")
    return target


if __name__ == "__main__":
    build()
