"""
Reconocimiento de caras en tiempo real con la CNN.
Adaptado de reconocimientoFacial/src/reconocer.py (mismo ciclo: cámara → Haar → recorte → predecir → putText → ESC).
Haar Cascade SOLO detecta dónde está la cara; la CNN es la que dice quién es.

Uso:
    python reconocer_cnn.py                      # cámara 0
    python reconocer_cnn.py --camara 1
    python reconocer_cnn.py --video prueba.mp4   # un video en lugar de la cámara
    python reconocer_cnn.py --umbral 0.6         # abajo de este % se muestra "No se"
    python reconocer_cnn.py --pantalla           # una zona de la pantalla (videollamada), como capturar_pantalla.py

Necesita modelo_caras.keras y clases_caras.json (los genera el notebook) y haarcascade_frontalface_alt.xml.
"""
import argparse
import json
import os

import cv2 as cv
import numpy as np
from tensorflow import keras

RAIZ = os.path.dirname(os.path.abspath(__file__))


def frames_camara(fuente):
    """Fotogramas de la cámara o de un video."""
    cap = cv.VideoCapture(fuente)
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        yield frame
    cap.release()


def frames_pantalla(monitor):
    """Fotogramas de una zona de la pantalla (igual que capturar_pantalla.py).
    Así se prueba a los amigos con la misma fuente con la que se capturaron: la videollamada."""
    import mss  # python -m pip install mss
    with mss.mss() as sct:
        pantalla = cv.cvtColor(np.array(sct.grab(sct.monitors[monitor])), cv.COLOR_BGRA2BGR)
        escala = 0.5
        x, y, w, h = cv.selectROI("Marca el video de tu amigo y presiona ENTER",
                                  cv.resize(pantalla, None, fx=escala, fy=escala), False)
        cv.destroyAllWindows()
        if w == 0 or h == 0:
            raise SystemExit("No se eligió ninguna zona.")
        base = sct.monitors[monitor]
        zona = {"left": base["left"] + int(x / escala), "top": base["top"] + int(y / escala),
                "width": int(w / escala), "height": int(h / escala)}
        while True:
            yield cv.cvtColor(np.array(sct.grab(zona)), cv.COLOR_BGRA2BGR)


def main():
    ap = argparse.ArgumentParser(description="Reconocimiento de caras con CNN.")
    ap.add_argument("--camara", type=int, default=0)
    ap.add_argument("--video", default=None)
    ap.add_argument("--umbral", type=float, default=0.60,
                    help="probabilidad mínima para dar un nombre (si no, 'No se')")
    ap.add_argument("--pantalla", action="store_true",
                    help="leer una zona de la pantalla en lugar de la cámara")
    ap.add_argument("--monitor", type=int, default=1, help="1 = pantalla principal")
    args = ap.parse_args()

    with open(os.path.join(RAIZ, "clases_caras.json"), encoding="utf-8") as f:
        info = json.load(f)
    nombres, alto, ancho = info["clases"], info["alto"], info["ancho"]
    modelo = keras.models.load_model(os.path.join(RAIZ, "modelo_caras.keras"))
    cascade = cv.CascadeClassifier(os.path.join(RAIZ, "haarcascade_frontalface_alt.xml"))
    if cascade.empty():
        raise SystemExit("No encuentro haarcascade_frontalface_alt.xml junto a este archivo.")

    if args.pantalla:
        fuente = frames_pantalla(args.monitor)
    else:
        fuente = frames_camara(args.video if args.video else args.camara)

    for frame in fuente:
        gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
        rostros = cascade.detectMultiScale(gray, 1.3, 3)  # mismos parámetros que el curso
        for (x, y, w, h) in rostros:
            # Mismo recorte que capturar.py: el rostro a color, sin el rectángulo
            roi = cv.resize(frame[y:y + h, x:x + w], (ancho, alto), interpolation=cv.INTER_AREA)
            roi = cv.cvtColor(roi, cv.COLOR_BGR2RGB).astype(np.float32)[None, ...] / 255.0
            proba = modelo.predict(roi, verbose=0)[0]
            i = int(proba.argmax())
            if proba[i] >= args.umbral:
                texto, color = f"{nombres[i]} {proba[i]:.0%}", (0, 255, 0)
            else:
                texto, color = f"No se {proba[i]:.0%}", (0, 0, 255)
            # El rectángulo se dibuja DESPUÉS de recortar, así no entra a la CNN
            cv.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            cv.putText(frame, texto, (x, y - 10), cv.FONT_HERSHEY_SIMPLEX, 0.7, color, 2, cv.LINE_AA)
        # En modo pantalla, mueve esta ventana FUERA de la zona elegida
        cv.imshow("CNN caras", frame)
        if cv.waitKey(1) == 27:  # ESC
            break
    cv.destroyAllWindows()


if __name__ == "__main__":
    main()
