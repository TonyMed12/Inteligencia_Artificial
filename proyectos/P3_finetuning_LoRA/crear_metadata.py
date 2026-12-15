"""Convierte captions.csv (archivo, texto) en dataset/metadata.jsonl.

Es más cómodo escribir las descripciones en una tabla (Excel o VS Code) que a mano en JSONL.
Cada fila: el nombre de la foto que está en dataset/ y su descripción.

Uso:
    python crear_metadata.py
"""

import csv
import json
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
DATASET = CARPETA / "dataset"


def main():
    filas = []
    with open(CARPETA / "captions.csv", encoding="utf-8-sig", newline="") as f:
        for fila in csv.DictReader(f):
            archivo, texto = fila["archivo"].strip(), fila["texto"].strip()
            if archivo and texto:
                filas.append({"file_name": archivo, "text": texto})

    with open(DATASET / "metadata.jsonl", "w", encoding="utf-8") as f:
        for fila in filas:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    print(f"metadata.jsonl con {len(filas)} líneas")


if __name__ == "__main__":
    main()
