"""Preparo el dataset del LoRA: de las imágenes de raw/ saco recortes de 512x512 en dataset/.

Uso (desde la carpeta del proyecto):
    python preparar_dataset.py

- Convierto todo a RGB y JPG (también las .avif y .webp).
- Escalo para que el lado corto mida 512 y recorto un cuadrado.
- Si la imagen es muy alta o muy ancha, saco dos recortes distintos.
- En AJUSTES pongo a mano dónde recortar las que traen logo o letreros.
- Registro en fuentes_dataset.csv (fuera de dataset/, para que no se mezcle con metadata.jsonl)
  de qué original sale cada recorte.
"""
import csv
import os

from PIL import Image, ImageOps

RAIZ = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(RAIZ, "raw")
DATASET = os.path.join(RAIZ, "dataset")
LADO = 512
PROPORCION_DOBLE = 1.6  # arriba de esta proporción saco dos recortes

# Centro de cada recorte como fracción (x, y) de la imagen. Lo uso para evitar logos y letreros.
AJUSTES = {
    "139b00db271bed97bd22b0b6e784deed.jpg": [(0.5, 0.33)],   # abajo salen siluetas de personas
    "3bd6985f6f522ffd026e7859c611c925.jpg": [(0.5, 0.80)],   # arriba solo hay cielo vacío
    "60e5f5ba673f419203cc99c82ad24e07.jpg": [(0.5, 0.75)],   # arriba está el letrero de Vice City
    "62df70141150285.624e5dbf7d399.jpg": [(0.5, 0.85)],      # bajo hacia el auto para dejar fuera letreros
}


def centros_por_defecto(ancho, alto):
    """Uno al centro; si es muy alta, uno arriba y otro abajo; si es muy ancha, izquierda y derecha."""
    if alto / ancho >= PROPORCION_DOBLE:
        return [(0.5, 0.33), (0.5, 0.72)]
    if ancho / alto >= PROPORCION_DOBLE * 1.3:
        return [(0.3, 0.5), (0.7, 0.5)]
    return [(0.5, 0.5)]


def recortar(img, cx, cy):
    """Escalo para que el lado corto mida LADO y recorto el cuadrado centrado en (cx, cy)."""
    ancho, alto = img.size
    escala = LADO / min(ancho, alto)
    img = img.resize((round(ancho * escala), round(alto * escala)), Image.Resampling.LANCZOS)
    ancho, alto = img.size
    x0 = min(max(round(cx * ancho - LADO / 2), 0), ancho - LADO)
    y0 = min(max(round(cy * alto - LADO / 2), 0), alto - LADO)
    return img.crop((x0, y0, x0 + LADO, y0 + LADO))


def main():
    os.makedirs(DATASET, exist_ok=True)
    for viejo in os.listdir(DATASET):  # vuelvo a generar desde cero
        if viejo.startswith("vc") and viejo.endswith(".jpg"):
            os.remove(os.path.join(DATASET, viejo))
    filas = []
    n = 0
    for nombre in sorted(os.listdir(RAW)):
        with Image.open(os.path.join(RAW, nombre)) as original:
            img = ImageOps.exif_transpose(original).convert("RGB")
        centros = AJUSTES.get(nombre) or centros_por_defecto(*img.size)
        for cx, cy in centros:
            n += 1
            salida = f"vc{n:02d}.jpg"
            recortar(img, cx, cy).save(os.path.join(DATASET, salida), quality=95)
            filas.append({"archivo": salida, "original": nombre,
                          "tamano_original": f"{img.size[0]}x{img.size[1]}",
                          "centro_recorte": f"{cx:.2f},{cy:.2f}"})
    with open(os.path.join(RAIZ, "fuentes_dataset.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["archivo", "original", "tamano_original", "centro_recorte"])
        w.writeheader()
        w.writerows(filas)
    print(f"{n} recortes de {LADO}x{LADO} en dataset/ (fuentes en fuentes_dataset.csv)")


if __name__ == "__main__":
    main()
