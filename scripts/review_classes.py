"""Create full-dataset contact sheets for selected wildlife classes."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from PIL import Image, ImageDraw


DEFAULT_CLASSES = [
    "Ameiurus_melas",
    "Amia_calva",
    "Acanthisitta_chloris",
    "Acanthiza_chrysorrhoa",
]


def read_class_rows(manifest: Path, class_names: list[str]):
    with manifest.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    return {
        name: [row for row in rows if row["class_name"] == name]
        for name in class_names
    }


def create_contact_sheet(rows, data_root: Path, output_path: Path, columns: int = 5):
    if not rows:
        raise ValueError("Cannot create a contact sheet without images.")
    cell_width, cell_height = 220, 205
    row_count = (len(rows) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * cell_width, row_count * cell_height), "white")
    draw = ImageDraw.Draw(sheet)

    for index, row in enumerate(rows):
        image_path = data_root / row["image_path"]
        with Image.open(image_path) as source:
            image = source.convert("RGB")
            image.thumbnail((cell_width - 12, 155))
        x = (index % columns) * cell_width
        y = (index // columns) * cell_height
        sheet.paste(image, (x + (cell_width - image.width) // 2, y + 3))
        draw.text((x + 6, y + 163), f"Split: {row['split']}", fill="black")
        draw.text((x + 6, y + 181), Path(row["image_path"]).name[:30], fill="black")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_path, quality=90)
    return output_path


def main():
    parser = argparse.ArgumentParser(description="Review all images for selected wildlife classes.")
    parser.add_argument("--manifest", type=Path, default=Path("data/processed/splits.csv"))
    parser.add_argument("--data-root", type=Path, default=Path("data"))
    parser.add_argument("--output-dir", type=Path, default=Path("reports/class_review"))
    parser.add_argument("--classes", nargs="+", default=DEFAULT_CLASSES)
    args = parser.parse_args()

    grouped = read_class_rows(args.manifest, args.classes)
    for class_name in args.classes:
        rows = sorted(grouped[class_name], key=lambda item: (item["split"], item["image_path"]))
        if not rows:
            print(f"Skipping {class_name}: no rows found.")
            continue
        output = args.output_dir / f"{class_name}.jpg"
        create_contact_sheet(rows, args.data_root, output)
        print(f"{class_name}: {len(rows)} images -> {output}")


if __name__ == "__main__":
    main()
