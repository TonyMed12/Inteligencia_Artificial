# Proyecto 1: Esquivar pelotas con árbol de decisión y red neuronal

**Autor:** José Antonio Medina Ayala

**Número de control:** 22121289

Juego en Pygame donde un muñeco tiene que esquivar dos pelotas que rebotan y una tercera que lo persigue. Primero juego yo y, en cada frame, se guarda lo que ve el juego y la tecla que presioné. Con esos datos se entrenan un árbol de decisión y una red neuronal (MLP) para que jueguen solos.

## Archivos

| Archivo | Qué es |
|---|---|
| `juego_pygame_esquivar_centro.py` | El juego, el registro de datos y el entrenamiento de los dos modelos |
| `datos_esquivar.csv` | Mis datos: 48,212 filas, una por frame (45 por segundo) |
| `modelos_esquivar.joblib` | El árbol, la red y el escalador ya entrenados |
| `assets/` | Imágenes del muñeco, la pelota y el fondo |

## Cómo correrlo

```
pip install pygame scikit-learn joblib
python juego_pygame_esquivar_centro.py
```

## Controles

En el menú:

| Tecla | Qué hace |
|---|---|
| M | Jugar en manual (borra los datos en memoria para grabar nuevos) |
| C | Cargar `datos_esquivar.csv` y los modelos guardados |
| E | Entrenar el árbol y la red |
| 1 | Que juegue el árbol |
| 2 | Que juegue la red |
| G | Guardar los datos en el CSV y los modelos en el `.joblib` |
| F | Pantalla completa |
| Esc | Salir |

Jugando: flechas o WASD para moverse, Esc o P para regresar al menú, Q para salir. En modo automático, 1 y 2 cambian de modelo sin salir.

## Qué ve el modelo

- **12 entradas:** para cada pelota, a qué distancia está del muñeco en x y en y, y su velocidad en x y en y (8 datos); la distancia en x y en y a la pelota que lo persigue (2 datos); y la posición del muñeco (2 datos).
- **9 salidas (acciones):** quieto, arriba, abajo, izquierda, derecha y las cuatro diagonales.

## Modelos

Los datos se dividen 80 % para entrenar (38,569 filas) y 20 % para probar (9,643 filas), y se escalan con `StandardScaler`.

| Modelo | Configuración | Acierto en prueba |
|---|---|---|
| Árbol de decisión | Profundidad máxima 10, `class_weight="balanced"`, 633 hojas | 65.5 % |
| Red neuronal (MLP) | 3 capas ocultas de 16, 12 y 8 neuronas, ReLU, Adam con learning rate 0.001, paró en 368 épocas | 64.3 % |
