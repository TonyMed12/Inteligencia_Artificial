# Proyecto 2: CNN de catástrofes naturales

**Autor:** José Antonio Medina Ayala

**Número de control:** 22121289

Red neuronal convolucional (CNN) que reconoce 5 catástrofes naturales: incendio, inundación, terremoto, tornado y tsunami. Se entrena en un notebook y luego se usa en tiempo real con un video o la cámara.

La red es la misma de la CNN de deportes que vimos en clase. El dataset y la configuración del entrenamiento se basan en el proyecto de mi compañero César, como pidió el profe.

## Archivos

| Archivo | Qué es |
|---|---|
| `22121289_CNN_catastrofes.ipynb` | Lee las imágenes, separa los datos, arma la red, la entrena, la guarda y la evalúa |
| `modelo_catastrofes.keras` | El modelo entrenado (capas y pesos) |
| `clases.json` | Los nombres de las clases y el tamaño de imagen que espera el modelo |
| `tiempo_real.py` | Usa el modelo con un video o la cámara |
| `extraer_frames.py` | Saca imágenes chiquitas de videos para armar un dataset |

## Dataset

48,333 imágenes de 28×21 pixeles a color, sacadas de videos de YouTube. Son 10,000 por clase, menos tsunami, que tiene 8,333. El notebook las lee de la carpeta `Datasetlocal/`, con una subcarpeta por clase. El dataset no se sube al repositorio por su tamaño.

Las imágenes son de 28×21 porque es el mismo tamaño que las del dataset de deportes de clase.

## La red

| Capa | Qué hace | Sale | Pesos |
|---|---|---|---|
| Entrada | Imagen de 21×28 a color | 21×28×3 | 0 |
| Convolucional | 32 filtros de 3×3, LeakyReLU, MaxPooling 2×2 y Dropout 0.2 | 11×14×32 | 896 |
| Densa | 32 neuronas, LeakyReLU y Dropout 0.2 | 32 | 157,728 |
| Salida | 5 neuronas con softmax, una por clase | 5 | 165 |
| **Total** | | | **158,789** |

## Entrenamiento

- Separación estratificada: 64% entrenamiento (30,932), 16% validación (7,734) y 20% prueba (9,667).
- Normalización: cada pixel se divide entre 255.
- Respuestas en one-hot.
- SGD con learning rate fijo de 0.1, 80 épocas, lotes de 64 y pérdida `categorical_crossentropy`.

## Resultado

**78.85% de exactitud en prueba.**

## Cómo correrlo

```
pip install tensorflow scikit-learn matplotlib pillow opencv-python
```

1. Poner el dataset en `Datasetlocal/` y correr el notebook de arriba a abajo. Genera `modelo_catastrofes.keras` y `clases.json`.
2. Probar en tiempo real:

```
python tiempo_real.py --video "ruta/del/video.mp4"
python tiempo_real.py
```

Sin `--video` usa la cámara. Esc para salir.
