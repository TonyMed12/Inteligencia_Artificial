"""Comparación A/B: Stable Diffusion 1.5 solo vs + LoRA (sección "Inferencia" de los apuntes).

Mismo prompt y misma semilla en las dos, para que la única diferencia sea el LoRA.
Genera una pareja por prompt en la carpeta resultados/.

Funciona en la RTX 3050 de 4 GB (solo inferencia; el entrenamiento va en Colab).

Uso:
    python generar.py
"""

from pathlib import Path

import torch
from diffusers import StableDiffusionPipeline

MODEL = "stable-diffusion-v1-5/stable-diffusion-v1-5"
LORA_DIR = Path(__file__).resolve().parent / "modelo_lora"
SALIDA = Path(__file__).resolve().parent / "resultados"
NEG = "blurry, low quality, watermark, text, logo"
SEED = 42
STEPS = 30
TOKEN = "vice city style, "

# Las mismas escenas con y sin la frase llave: una parecida al dataset y dos nuevas.
ESCENAS = {
    "muelle": "a pier with street lamps at sunset",
    "gasolinera": "a gas station at night",
    "cabana": "a wooden cabin by a mountain lake",
}
PROMPTS = {f"{n}_con_token": TOKEN + e for n, e in ESCENAS.items()}
PROMPTS.update({f"{n}_sin_token": e for n, e in ESCENAS.items()})

if torch.cuda.is_available():
    device, dtype = "cuda", torch.float16
else:
    device, dtype = "cpu", torch.float32


def generar(pipe, prompt):
    gen = torch.Generator(device=device).manual_seed(SEED)
    return pipe(prompt, negative_prompt=NEG, num_inference_steps=STEPS, generator=gen).images[0]


def main():
    SALIDA.mkdir(exist_ok=True)
    pipe = StableDiffusionPipeline.from_pretrained(MODEL, torch_dtype=dtype).to(device)
    pipe.enable_attention_slicing()  # menos VRAM, para que quepa en 4 GB
    pipe.set_progress_bar_config(disable=True)

    for nombre, prompt in PROMPTS.items():
        generar(pipe, prompt).save(SALIDA / f"{nombre}_A_base.png")
        print("A (base):", nombre)

    pipe.load_lora_weights(LORA_DIR)
    for nombre, prompt in PROMPTS.items():
        generar(pipe, prompt).save(SALIDA / f"{nombre}_B_lora.png")
        print("B (LoRA):", nombre)


if __name__ == "__main__":
    main()
