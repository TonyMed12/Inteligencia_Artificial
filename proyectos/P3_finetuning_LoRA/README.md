# Proyecto 3: Fine-tuning de imágenes con LoRA estilo GTA VI

**Autor:** José Antonio Medina Ayala

**Número de control:** 22121289

Fine-tuning de Stable Diffusion 1.5 con LoRA para que aprenda el estilo de GTA VI / Vice City: atardeceres morados y naranjas, palmeras, neón y autos. El estilo se activa escribiendo la frase llave `vice city style` al inicio del prompt.

La configuración del entrenamiento y la comparación A/B son las que vimos en clase. El dataset, las descripciones y las pruebas son míos.

## Archivos

| Archivo | Qué es |
|---|---|
| `ft_imagen_lora_medina.ipynb` | Notebook de Colab: instala diffusers, sube el dataset, entrena el LoRA y compara el modelo base contra el modelo con LoRA |
| `preparar_dataset.py` | Convierte las imágenes originales a JPG y saca recortes de 512x512, evitando logos y letreros |
| `captions.csv` | La descripción de cada imagen, escrita en tabla |
| `crear_metadata.py` | Convierte `captions.csv` en `dataset/metadata.jsonl` |
| `validar_dataset.py` | Revisa que cada descripción tenga su imagen y que ninguna esté vacía |
| `fuentes_dataset.csv` | De qué imagen original sale cada recorte |
| `dataset/metadata.jsonl` | Las 45 descripciones en el formato que pide diffusers |
| `generar.py` | Hace la misma comparación A/B en la computadora (solo genera imágenes, no entrena) |
| `resultados/` | Las imágenes de la comparación A/B |

## Dataset

45 imágenes de 512x512 con estilo Vice City / synthwave. Cada línea de `metadata.jsonl` tiene la imagen y su descripción:

```json
{"file_name": "vc01.jpg", "text": "vice city style, palm tree silhouettes against a pink sunset sky"}
```

Todas las descripciones empiezan con `vice city style`, para que el modelo relacione esa frase con lo que las imágenes tienen en común. El resto de la descripción dice lo que cambia en cada imagen.

Las imágenes no se suben al repositorio porque son de otros autores; `fuentes_dataset.csv` dice de dónde sale cada una.

## Entrenamiento

Se hizo en Colab con una GPU Tesla T4, usando el script `train_text_to_image_lora.py` de diffusers.

| Parámetro | Valor |
|---|---|
| Modelo base | `stable-diffusion-v1-5/stable-diffusion-v1-5` |
| Resolución | 512 |
| Batch | 1, con acumulación de 4 (ajusta los pesos cada 4 imágenes) |
| Pasos | 500 (unas 44 vueltas al dataset) |
| Learning rate | 1e-4, constante |
| Rank del LoRA | 4 |
| Precisión | fp16 |
| Semilla | 42 |
| Copias | En los pasos 250 y 500 |

Solo se entrenan los pesos del LoRA; el modelo base no cambia.

## Resultado

Mismo prompt y misma semilla en las dos, para que la única diferencia sea el LoRA. Se probaron 3 escenas (muelle, gasolinera y cabaña), cada una con y sin la frase llave.

**A: modelo base**

![Modelo base](resultados/comparacion_A_base.png)

**B: modelo base + LoRA**

![Modelo base + LoRA](resultados/comparacion_B_lora.png)

## Cómo correrlo

1. Correr `preparar_dataset.py`, `crear_metadata.py` y `validar_dataset.py`, y comprimir la carpeta `dataset/` en `dataset.zip`.
2. Abrir el notebook en Colab con GPU, correr las celdas de arriba a abajo y subir `dataset.zip` cuando lo pida.
3. Para probar otras escenas, cambiar `ESCENAS` en la celda de comparación y correr solo esa celda.
