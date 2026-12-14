# Proyecto 2: CNN de reconocimiento de caras

**Autor:** José Antonio Medina Ayala

**Número de control:** 22121289

Red neuronal convolucional (CNN) que reconoce la cara de 5 personas. Se entrena en un notebook y luego se usa en tiempo real con la cámara: Haar Cascade encuentra dónde está la cara y la CNN dice de quién es. Si no está segura, muestra "No se".

Es la misma red que la CNN de catástrofes, adaptada a imágenes de 28×28.

## Archivos

| Archivo | Qué es |
|---|---|
| `22121289_CNN_caras.ipynb` | Lee las imágenes, separa los datos, arma la red, la entrena, la guarda y la evalúa |
| `modelo_caras.keras` | El modelo entrenado (capas y pesos) |
| `clases_caras.json` | Los nombres de las clases y el tamaño de imagen que espera el modelo |
| `reconocer_cnn.py` | Reconocimiento en tiempo real con la cámara, un video o una zona de la pantalla |
| `haarcascade_frontalface_alt.xml` | El detector de caras de OpenCV |

## Dataset

14,467 imágenes de caras de 5 clases, una carpeta por persona dentro de `dataset/`. El notebook las ajusta a 28×28 a color. El dataset no se sube al repositorio porque son fotos de personas.

## Diferencias con la CNN de catástrofes

| | Catástrofes | Caras |
|---|---|---|
| Tamaño de imagen | 21×28 | 28×28 |
| Imágenes | 48,333 | 14,467 |
| Learning rate | 0.1 fijo | 0.05, que va bajando (`InverseTimeDecay`) |
| Dropout | 0.2 | 0.5 |
| Pesos | 158,789 | 201,797 |

La separación (64% entrenamiento, 16% validación, 20% prueba), la normalización, el one-hot, las 80 épocas y los lotes de 64 son iguales.

## Resultado

**99.55% de exactitud en prueba** (2,894 imágenes).

## Cómo correrlo

```
pip install tensorflow scikit-learn matplotlib pillow opencv-python
```

1. Poner el dataset en `dataset/` y correr el notebook de arriba a abajo. Genera `modelo_caras.keras` y `clases_caras.json`.
2. Probar en tiempo real:

```
python reconocer_cnn.py
python reconocer_cnn.py --video prueba.mp4
python reconocer_cnn.py --umbral 0.6
```

Esc para salir.
