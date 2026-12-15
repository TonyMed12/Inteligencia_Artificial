"""Revisa el dataset antes de subirlo a Colab (paso A.3 de los apuntes del profe).

- Cada línea de metadata.jsonl apunta a una foto que existe.
- Ninguna descripción está vacía.
- Avisa de fotos que no tienen descripción y de fotos chicas (menos de 512 px).

Uso:
    python validar_dataset.py
"""

import json
from pathlib import Path

from PIL import Image

DATASET = Path(__file__).resolve().parent / "dataset"


def main():
    meta = DATASET / "metadata.jsonl"
    assert meta.exists(), "Falta dataset/metadata.jsonl (corre crear_metadata.py)"

    con_texto = set()
    with meta.open(encoding="utf-8") as f:
        for i, linea in enumerate(f, 1):
            if not linea.strip():
                continue
            fila = json.loads(linea)
            foto = DATASET / fila["file_name"]
            assert foto.exists(), f"Línea {i}: no existe {foto.name}"
            assert fila.get("text", "").strip(), f"Línea {i}: descripción vacía"
            with Image.open(foto) as img:
                if min(img.size) < 512:
                    print(f"Aviso: {foto.name} mide {img.size[0]}x{img.size[1]} (menos de 512 px)")
            con_texto.add(foto.name)

    fotos = {p.name for p in DATASET.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")}
    for sin in sorted(fotos - con_texto):
        print(f"Aviso: {sin} no tiene descripción en metadata.jsonl")

    print(f"OK: {len(con_texto)} pares foto + descripción")
    if len(con_texto) < 12:
        print("El profe pide al menos 12 pares.")


if __name__ == "__main__":
    main()
