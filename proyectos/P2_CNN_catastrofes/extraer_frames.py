#!/usr/bin/env python3
"""
Paso 4 — Sacar imágenes de los videos para la CNN de catástrofes.

Estructura esperada (junto a este archivo):
    videos/<clase>/   ← videos (.mp4, .avi, .mov...) y también imágenes sueltas (.jpg, .png...)
    dataset/<clase>/  ← aquí se guardan las fotos chiquitas (se crea solo)

Uso:
    python extraer_frames.py              # procesa todas las clases
    python extraer_frames.py incendio     # solo una clase

Se puede correr varias veces: lo que ya se extrajo no se repite.
"""

import sys
from pathlib import Path

import cv2
import numpy as np

# ---------------- configuración ----------------
ANCHO, ALTO = 28, 21      # mismo tamaño que la plantilla del profe (21×28). Máximo 40×40.
PASO = 30                 # 1 foto cada 30 fotogramas ("un cambio real se ve cada 30 fotogramas")
ESPEJO = True             # guarda también la foto volteada (duplica el dataset)
MIN_DIFERENCIA = 6.0      # si la foto casi no cambia respecto a la anterior, se salta (escena quieta)
MAX_POR_VIDEO = 600       # tope de fotos por video (sin contar espejo) para que un video largo no domine;
                          # en videos largos el paso crece solo (nunca baja de PASO)

BASE = Path(__file__).resolve().parent
VIDEOS = BASE / "videos"
DATASET = BASE / "dataset"
EXT_VIDEO = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v", ".wmv"}
EXT_IMAGEN = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def guardar(img, ruta: Path) -> None:
    """cv2.imwrite falla con acentos en Windows; imencode + tofile no."""
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 95])
    if ok:
        buf.tofile(str(ruta))


def leer_imagen(ruta: Path):
    datos = np.fromfile(str(ruta), dtype=np.uint8)
    return cv2.imdecode(datos, cv2.IMREAD_COLOR)


def recortar_proporcion(frame):
    """Recorta el centro a la proporción ANCHO:ALTO para no aplastar videos verticales."""
    h, w = frame.shape[:2]
    objetivo = ANCHO / ALTO
    if w / h > objetivo:          # muy ancho → recortar lados
        nuevo_w = int(h * objetivo)
        x0 = (w - nuevo_w) // 2
        return frame[:, x0:x0 + nuevo_w]
    nuevo_h = int(w / objetivo)   # muy alto (vertical) → recortar arriba y abajo
    y0 = (h - nuevo_h) // 2
    return frame[y0:y0 + nuevo_h, :]


def chiquita(frame):
    # INTER_AREA es el mejor método para reducir imágenes
    return cv2.resize(recortar_proporcion(frame), (ANCHO, ALTO), interpolation=cv2.INTER_AREA)


def guardar_par(img, destino: Path, nombre: str) -> int:
    guardar(img, destino / f"{nombre}.jpg")
    if ESPEJO:
        guardar(cv2.flip(img, 1), destino / f"{nombre}_espejo.jpg")
        return 2
    return 1


def procesar_video(video: Path, destino: Path) -> int:
    marca = destino / f".{video.stem}.hecho"
    if marca.exists():
        print(f"   (ya procesado) {video.name}")
        return 0
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        print(f"   ✗ no se pudo abrir {video.name} (¿nombre con acentos o formato raro?)")
        return 0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    paso = max(PASO, total // MAX_POR_VIDEO) if total > 0 else PASO
    guardadas, i, anterior = 0, 0, None
    while True:
        if i % paso == 0:
            ret, frame = cap.read()
        else:
            ret, frame = cap.grab(), None   # grab() avanza sin convertir el frame: más rápido
        if not ret:
            break
        if frame is not None:
            img = chiquita(frame)
            # Saltar si es casi igual a la última guardada (cámara quieta, pantalla negra fija...)
            if anterior is None or np.abs(img.astype(np.int16) - anterior).mean() >= MIN_DIFERENCIA:
                guardadas += guardar_par(img, destino, f"{video.stem}_f{i:06d}")
                anterior = img.astype(np.int16)
        i += 1
    cap.release()
    marca.touch()
    print(f"   ✓ {video.name}: {i} fotogramas, 1 de cada {paso} → {guardadas} imágenes")
    return guardadas


def procesar_imagen(imagen: Path, destino: Path) -> int:
    if (destino / f"img_{imagen.stem}.jpg").exists():
        return 0
    img = leer_imagen(imagen)
    if img is None:
        print(f"   ✗ no se pudo leer {imagen.name}")
        return 0
    return guardar_par(chiquita(img), destino, f"img_{imagen.stem}")


def main() -> None:
    if not VIDEOS.is_dir():
        sys.exit(f"No existe la carpeta {VIDEOS}")
    clases = sorted(p for p in VIDEOS.iterdir() if p.is_dir())
    if len(sys.argv) > 1:
        clases = [c for c in clases if c.name in sys.argv[1:]]
    for carpeta in clases:
        destino = DATASET / carpeta.name
        destino.mkdir(parents=True, exist_ok=True)
        print(f"\n== {carpeta.name} ==")
        nuevas = 0
        for archivo in sorted(carpeta.rglob("*")):
            ext = archivo.suffix.lower()
            if ext in EXT_VIDEO:
                nuevas += procesar_video(archivo, destino)
            elif ext in EXT_IMAGEN:
                nuevas += procesar_imagen(archivo, destino)
        total = len(list(destino.glob("*.jpg")))
        falta = max(0, 5000 - total)
        print(f"   nuevas: {nuevas} | total en dataset/{carpeta.name}: {total}"
              + (f" | faltan ~{falta} para 5,000" if falta else " | ✔ meta de 5,000 cumplida"))


if __name__ == "__main__":
    main()
