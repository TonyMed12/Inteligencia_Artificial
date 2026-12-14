"""
Reconocimiento de catástrofes en tiempo real.
Adaptado de reconocimientoFacial/src/reconocer.py (ciclo VideoCapture → predecir → putText → ESC),
cambiando LBPH por la CNN y SIN Haar: aquí la CNN ve la escena completa.

Uso:
    python tiempo_real.py --video "videos_prueba/tornado_prueba.mp4"
    python tiempo_real.py                 # usa la cámara 0
    python tiempo_real.py --video x.mp4 --guardar salida.mp4   # además graba el resultado

Necesita modelo_catastrofes.keras y clases.json (los genera el notebook).
"""
import argparse
import json
import os
from collections import deque

import cv2 as cv
import numpy as np
from tensorflow import keras

RAIZ = os.path.dirname(os.path.abspath(__file__))


def recortar_proporcion(frame, ancho, alto):
    """El mismo recorte que extraer_frames.py: centro del frame a la proporción ancho:alto."""
    h, w = frame.shape[:2]
    objetivo = ancho / alto
    if w / h > objetivo:
        nuevo_w = int(h * objetivo)
        x0 = (w - nuevo_w) // 2
        return frame[:, x0:x0 + nuevo_w]
    nuevo_h = int(w / objetivo)
    y0 = (h - nuevo_h) // 2
    return frame[y0:y0 + nuevo_h, :]


def preparar(frame, ancho, alto):
    """Frame completo → misma forma que las imágenes de entrenamiento (21×28 RGB, /255)."""
    img = cv.resize(recortar_proporcion(frame, ancho, alto), (ancho, alto), interpolation=cv.INTER_AREA)
    img = cv.cvtColor(img, cv.COLOR_BGR2RGB)  # OpenCV lee en BGR; el notebook entrenó en RGB
    return img.astype(np.float32)[None, ...] / 255.0


def main():
    ap = argparse.ArgumentParser(description="CNN de catástrofes en tiempo real.")
    ap.add_argument("--video", default=None, help="ruta de un video; sin esto usa la cámara")
    ap.add_argument("--camara", type=int, default=0)
    ap.add_argument("--modelo", default=os.path.join(RAIZ, "modelo_catastrofes.keras"))
    ap.add_argument("--promedio", type=int, default=15,
                    help="promedia la predicción de los últimos N frames para que no parpadee")
    ap.add_argument("--guardar", default=None, help="opcional: graba el video con la predicción")
    args = ap.parse_args()

    with open(os.path.join(RAIZ, "clases.json"), encoding="utf-8") as f:
        info = json.load(f)
    clases, alto, ancho = info["clases"], info["alto"], info["ancho"]
    modelo = keras.models.load_model(args.modelo)

    cap = cv.VideoCapture(args.video if args.video else args.camara)
    if not cap.isOpened():
        raise SystemExit("No se pudo abrir el video/cámara (¿ruta con acentos?).")
    fps = cap.get(cv.CAP_PROP_FPS) or 30
    escritor = None
    historial = deque(maxlen=args.promedio)
    conteo = np.zeros(len(clases), dtype=int)  # para el resumen final

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        proba = modelo.predict(preparar(frame, ancho, alto), verbose=0)[0]
        historial.append(proba)
        media = np.mean(historial, axis=0)
        i = int(media.argmax())
        conteo[i] += 1

        color = (0, 255, 0) if media[i] >= 0.60 else (0, 200, 255)
        cv.rectangle(frame, (0, 0), (frame.shape[1], 70), (0, 0, 0), -1)
        cv.putText(frame, f"{clases[i].upper()}  {media[i]:.0%}", (12, 48),
                   cv.FONT_HERSHEY_SIMPLEX, 1.4, color, 3, cv.LINE_AA)
        # barras pequeñas con todas las clases
        for k, (nombre, p) in enumerate(zip(clases, media)):
            y = 95 + k * 24
            cv.rectangle(frame, (12, y - 14), (12 + int(200 * p), y + 4), (80, 180, 255), -1)
            cv.putText(frame, f"{nombre} {p:.0%}", (220, y), cv.FONT_HERSHEY_SIMPLEX, 0.55,
                       (255, 255, 255), 1, cv.LINE_AA)

        if args.guardar:
            if escritor is None:
                h, w = frame.shape[:2]
                escritor = cv.VideoWriter(args.guardar, cv.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
            escritor.write(frame)
        cv.imshow("CNN catastrofes", frame)
        if cv.waitKey(1) == 27:  # ESC
            break

    cap.release()
    if escritor:
        escritor.release()
    cv.destroyAllWindows()
    if conteo.sum():
        print("Resumen (frames en que ganó cada clase):")
        for nombre, n in zip(clases, conteo):
            print(f"  {nombre}: {n} ({n / conteo.sum():.0%})")


if __name__ == "__main__":
    main()
