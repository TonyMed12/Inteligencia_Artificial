#!/usr/bin/env python3
"""
Cascarón: esquivar con movimiento en 8 direcciones + registro de datos.

"""

from __future__ import annotations

import csv
import math
import os
import random
from dataclasses import asdict, dataclass
from typing import List, Optional, Tuple

import joblib
import pygame
# Mismos imports que juego_pygame_mlp1.py + el árbol de decisión
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

BASE_W, BASE_H = 1280, 800
WINDOW_FRACTION = 0.90
N_PELOTAS = 2
CSV_NAME = "datos_esquivar.csv"
MODELOS_NAME = "modelos_esquivar.joblib"  # árbol, red y escalador guardados con G
FPS = 45  # cuadros por segundo: también son las filas que se guardan por segundo

ACCION_QUIETO = 0
ACCION_ARR = 1
ACCION_ABA = 2
ACCION_IZQ = 3
ACCION_DER = 4
ACCION_ARR_IZQ = 5
ACCION_ARR_DER = 6
ACCION_ABA_IZQ = 7
ACCION_ABA_DER = 8

ACCION_NOMBRES = {
    ACCION_QUIETO: "quieto",
    ACCION_ARR: "arriba",
    ACCION_ABA: "abajo",
    ACCION_IZQ: "izq",
    ACCION_DER: "der",
    ACCION_ARR_IZQ: "arr-izq",
    ACCION_ARR_DER: "arr-der",
    ACCION_ABA_IZQ: "aba-izq",
    ACCION_ABA_DER: "aba-der",
}


def dirs_a_accion(dx: int, dy: int) -> int:
    return {
        (0, 0): ACCION_QUIETO,
        (0, -1): ACCION_ARR,
        (0, 1): ACCION_ABA,
        (-1, 0): ACCION_IZQ,
        (1, 0): ACCION_DER,
        (-1, -1): ACCION_ARR_IZQ,
        (1, -1): ACCION_ARR_DER,
        (-1, 1): ACCION_ABA_IZQ,
        (1, 1): ACCION_ABA_DER,
    }.get((dx, dy), ACCION_QUIETO)


def accion_a_dirs(accion: int) -> Tuple[int, int]:
    return {
        ACCION_QUIETO: (0, 0),
        ACCION_ARR: (0, -1),
        ACCION_ABA: (0, 1),
        ACCION_IZQ: (-1, 0),
        ACCION_DER: (1, 0),
        ACCION_ARR_IZQ: (-1, -1),
        ACCION_ARR_DER: (1, -1),
        ACCION_ABA_IZQ: (-1, 1),
        ACCION_ABA_DER: (1, 1),
    }.get(accion, (0, 0))


def tamano_ventana() -> Tuple[int, int]:
    pygame.display.init()
    info = pygame.display.Info()
    sw = info.current_w or BASE_W
    sh = info.current_h or BASE_H
    w = min(max(BASE_W, int(sw * WINDOW_FRACTION)), max(640, sw - 40))
    h = min(max(BASE_H, int(sh * WINDOW_FRACTION)), max(480, sh - 80))
    return w, h


@dataclass
class Sample:
    ball1_dx: float
    ball1_dy: float
    ball1_vx: float
    ball1_vy: float
    ball2_dx: float
    ball2_dy: float
    ball2_vx: float
    ball2_vy: float
    chase_dx: float
    chase_dy: float
    player_x: float
    player_y: float
    move_dx: int
    move_dy: int
    accion: int


FEATURE_NAMES = [
    "ball1_dx",
    "ball1_dy",
    "ball1_vx",
    "ball1_vy",
    "ball2_dx",
    "ball2_dy",
    "ball2_vx",
    "ball2_vy",
    "chase_dx",
    "chase_dy",
    "player_x",
    "player_y",
    "move_dx",
    "move_dy",
    "accion",
]

# Entradas del modelo: las 12 primeras columnas.
# move_dx, move_dy y accion NO entran porque son la respuesta.
ENTRADAS = FEATURE_NAMES[:12]


@dataclass
class Pelota:
    rect: pygame.Rect
    vx: float
    vy: float


@dataclass
class Perseguidor:
    x: float
    y: float
    radio: float
    velocidad: float

    def hitbox(self) -> pygame.Rect:
        r = int(self.radio)
        return pygame.Rect(int(self.x) - r, int(self.y) - r, r * 2, r * 2)


class Juego:
    def __init__(self) -> None:
        pygame.init()
        self.w, self.h = tamano_ventana()
        self._ventana = (self.w, self.h)
        self.pantalla = pygame.display.set_mode(self._ventana)
        pygame.display.set_caption("Esquivar pelotas")
        self._fullscreen = False

        self.BLANCO = (255, 255, 255)
        self.NEGRO = (0, 0, 0)
        self.GRIS = (200, 200, 200)
        self.AMARILLO = (255, 220, 120)

        self.scale = max(1.0, min(self.w / BASE_W, self.h / BASE_H) * 1.15)
        self.speed = max(3, int(6 * self.scale))
        self.player_size = (int(36 * self.scale), int(52 * self.scale))
        self.ball_size = (int(22 * self.scale), int(22 * self.scale))

        self.fuente = pygame.font.SysFont("Arial", int(24 * self.scale))
        self.fuente_chica = pygame.font.SysFont("Arial", int(18 * self.scale))
        self._cargar_assets()

        self.corriendo = True
        self.modo_auto = False
        self.datos: List[Sample] = []
        self.colisiones = 0
        self.frames_vivos = 0
        self.frame_i = 0
        self.frame_tick = 0

        # Hueco para el modelo: los alumnos lo conectan
        self.modelo = None
        self.arbol: Optional[DecisionTreeClassifier] = None
        self.mlp: Optional[MLPClassifier] = None
        self.scaler: Optional[StandardScaler] = None
        self.modelo_entrenado = False
        self.usar = "arbol"  # qué modelo juega en AUTO: "arbol" o "mlp"
        self.ultima_accion: Optional[int] = None

        # Para el panel del menú
        self.acc_arbol: Optional[float] = None
        self.acc_mlp: Optional[float] = None
        self.n_train = 0
        self.n_test = 0


        self.jugador = pygame.Rect(0, 0, *self.player_size)
        self.pelotas: List[Pelota] = []
        self.perseguidor: Optional[Perseguidor] = None
        self._reset()

    def _cargar_assets(self) -> None:
        def load(path: str, size: Tuple[int, int], color=(180, 180, 180)) -> pygame.Surface:
            try:
                img = pygame.image.load(path).convert_alpha()
                return pygame.transform.smoothscale(img, size)
            except Exception:
                s = pygame.Surface(size, pygame.SRCALPHA)
                s.fill((*color, 255))
                return s

        base = os.path.dirname(os.path.abspath(__file__))
        sp = os.path.join(base, "assets", "sprites")
        gm = os.path.join(base, "assets", "game")
        self.frames = [
            load(os.path.join(sp, f"mono_frame_{i}.png"), self.player_size) for i in (1, 2, 3, 4)
        ]
        self.ball_img = load(os.path.join(sp, "purple_ball.png"), self.ball_size, (160, 100, 255))
        self.ball_img2 = self.ball_img.copy()
        self.ball_img2.fill((255, 120, 40, 80), special_flags=pygame.BLEND_RGBA_ADD)
        self.fondo = load(os.path.join(gm, "fondo2.png"), (self.w, self.h), (30, 35, 50))

    def _reset(self) -> None:
        self.jugador.center = (self.w // 2, self.h // 2)
        self.frames_vivos = 0
        self.pelotas.clear()
        for i in range(N_PELOTAS):
            side = -1 if i % 2 == 0 else 1
            x = int(self.w * 0.1) if side < 0 else int(self.w * 0.9)
            y = random.randint(40, self.h - 40)
            vx = random.uniform(3.5, 7.5) * self.scale * side
            vy = random.uniform(-5.0, 5.0) * self.scale
            if abs(vy) < 1.5 * self.scale:
                vy = 2.5 * self.scale * (1 if i % 2 == 0 else -1)
            self.pelotas.append(Pelota(pygame.Rect(x, y, *self.ball_size), vx, vy))

        ang = random.uniform(0, math.tau)
        dist = min(self.w, self.h) * 0.35
        self.perseguidor = Perseguidor(
            x=self.w / 2 + math.cos(ang) * dist,
            y=self.h / 2 + math.sin(ang) * dist,
            radio=28 * self.scale,
            velocidad=2.8 * self.scale,
        )

    # ---- movimiento ----
    def _dir_teclado(self, keys) -> Tuple[int, int]:
        dx = dy = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += 1
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy -= 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy += 1
        return max(-1, min(1, dx)), max(-1, min(1, dy))

    def _mover_jugador(self, dx: int, dy: int) -> None:
        self.jugador.x += dx * self.speed
        self.jugador.y += dy * self.speed
        self.jugador.clamp_ip(self.pantalla.get_rect())

    def _mover_pelotas(self) -> None:
        for p in self.pelotas:
            p.rect.x += int(p.vx)
            p.rect.y += int(p.vy)
            if p.rect.left <= 0 or p.rect.right >= self.w:
                p.vx *= -1
                p.rect.x = max(0, min(p.rect.x, self.w - p.rect.w))
            if p.rect.top <= 0 or p.rect.bottom >= self.h:
                p.vy *= -1
                p.rect.y = max(0, min(p.rect.y, self.h - p.rect.h))

    def _mover_perseguidor(self) -> None:
        assert self.perseguidor is not None
        dx = self.jugador.centerx - self.perseguidor.x
        dy = self.jugador.centery - self.perseguidor.y
        dist = math.hypot(dx, dy) or 1.0
        self.perseguidor.x += self.perseguidor.velocidad * dx / dist
        self.perseguidor.y += self.perseguidor.velocidad * dy / dist
        r = self.perseguidor.radio
        self.perseguidor.x = max(r, min(self.w - r, self.perseguidor.x))
        self.perseguidor.y = max(r, min(self.h - r, self.perseguidor.y))

    def _colision(self) -> bool:
        assert self.perseguidor is not None
        if self.jugador.colliderect(self.perseguidor.hitbox()):
            return True
        return any(self.jugador.colliderect(p.rect) for p in self.pelotas)

    # ---- datos ----
    def _feat_pelota(self, p: Pelota) -> Tuple[float, float, float, float]:
        return (
            float(p.rect.centerx - self.jugador.centerx),
            float(p.rect.centery - self.jugador.centery),
            float(p.vx),
            float(p.vy),
        )

    def construir_sample(self, move_dx: int, move_dy: int) -> Sample:
        assert self.perseguidor is not None
        f: List[float] = []
        for i in range(2):
            if i < len(self.pelotas):
                f.extend(self._feat_pelota(self.pelotas[i]))
            else:
                f.extend([0.0, 0.0, 0.0, 0.0])
        return Sample(
            ball1_dx=f[0],
            ball1_dy=f[1],
            ball1_vx=f[2],
            ball1_vy=f[3],
            ball2_dx=f[4],
            ball2_dy=f[5],
            ball2_vx=f[6],
            ball2_vy=f[7],
            chase_dx=float(self.perseguidor.x - self.jugador.centerx),
            chase_dy=float(self.perseguidor.y - self.jugador.centery),
            player_x=float(self.jugador.centerx),
            player_y=float(self.jugador.centery),
            move_dx=int(move_dx),
            move_dy=int(move_dy),
            accion=dirs_a_accion(move_dx, move_dy),
        )

    def registrar(self, move_dx: int, move_dy: int) -> None:
        self.datos.append(self.construir_sample(move_dx, move_dy))

    def exportar_csv(self) -> str:
        if not self.datos:
            return "No hay datos."
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), CSV_NAME)
        with open(ruta, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FEATURE_NAMES)
            w.writeheader()
            for s in self.datos:
                w.writerow(asdict(s))
        return f"Guardado {CSV_NAME} ({len(self.datos)} filas)."

    def cargar_csv(self) -> str:
        """Carga datos_esquivar.csv a memoria (para no tener que volver a jugar)."""
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), CSV_NAME)
        if not os.path.exists(ruta):
            return f"No existe {CSV_NAME}. Juega en manual (M) y guarda con G."
        self.datos.clear()
        with open(ruta, newline="", encoding="utf-8") as f:
            for fila in csv.DictReader(f):
                valores = {c: float(fila[c]) for c in FEATURE_NAMES}
                for c in ("move_dx", "move_dy", "accion"):
                    valores[c] = int(valores[c])
                self.datos.append(Sample(**valores))
        msg = f"Cargado {CSV_NAME} ({len(self.datos)} filas)."
        if self.cargar_modelos():
            msg += " Modelos cargados, ya puedes usar 1 o 2."
        return msg

    def guardar(self) -> str:
        """G: guarda los datos en el CSV y, si ya se entrenó, los modelos en un .joblib."""
        msg = self.exportar_csv()
        if self.modelo_entrenado:
            ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), MODELOS_NAME)
            joblib.dump(
                {
                    "arbol": self.arbol,
                    "mlp": self.mlp,
                    "scaler": self.scaler,
                    "acc_arbol": self.acc_arbol,
                    "acc_mlp": self.acc_mlp,
                    "n_train": self.n_train,
                    "n_test": self.n_test,
                },
                ruta,
                compress=3,
            )
            msg += f" Modelos en {MODELOS_NAME}."
        return msg

    def cargar_modelos(self) -> bool:
        """Carga el árbol, la red y el escalador guardados con G (si existen)."""
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), MODELOS_NAME)
        if not os.path.exists(ruta):
            return False
        d = joblib.load(ruta)
        self.arbol, self.mlp, self.scaler = d["arbol"], d["mlp"], d["scaler"]
        self.acc_arbol, self.acc_mlp = d["acc_arbol"], d["acc_mlp"]
        self.n_train, self.n_test = d["n_train"], d["n_test"]
        self.modelo_entrenado = True
        return True

    # ---- modelos (adaptado de juego_pygame_mlp1.py) ----
    def entrenar_modelo(self) -> str:
        samples = list(self.datos)
        if len(samples) < 80:
            return "Necesitas más datos (>= 80). Juega en manual (M) o carga los datos (C)."

        X = [[getattr(s, c) for c in ENTRADAS] for s in samples]
        y = [s.accion for s in samples]
        if len(set(y)) < 2:
            return "Solo hay una acción en los datos. Muévete en varias direcciones."

        # stratify necesita al menos 2 ejemplos de cada clase
        conteo = {c: y.count(c) for c in set(y)}
        estrat = y if min(conteo.values()) >= 2 else None
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=estrat
        )
        scaler = StandardScaler()
        X_train = scaler.fit_transform(X_train)
        X_test = scaler.transform(X_test)

        # Árbol de decisión
        arbol = DecisionTreeClassifier(max_depth=10, random_state=42, class_weight="balanced")
        arbol.fit(X_train, y_train)
        acc_arbol = arbol.score(X_test, y_test)

        # Red neuronal multicapa
        mlp = MLPClassifier(
            hidden_layer_sizes=(16, 12, 8),  # 3 capas ocultas con pocas neuronas, como sugirió el profe
            activation="relu",
            solver="adam", #Adaptative Moment Estimation, mejora el descenso de gradiente
            max_iter=3000,
            random_state=42,
            learning_rate_init=0.001,  # tamaño del paso de Adam (valor por defecto)
        )
        mlp.fit(X_train, y_train) ## BP
        acc_mlp = mlp.score(X_test, y_test)

        self.arbol = arbol
        self.mlp = mlp
        self.scaler = scaler
        self.modelo_entrenado = True
        self.acc_arbol = acc_arbol
        self.acc_mlp = acc_mlp
        self.n_train = len(y_train)
        self.n_test = len(y_test)

        # Métricas en la terminal
        nombres = [ACCION_NOMBRES[c] for c in sorted(set(y))]
        for titulo, m in (("ÁRBOL DE DECISIÓN", arbol), ("MLP", mlp)):
            pred = m.predict(X_test)
            print(f"\n===== {titulo} =====")
            print(classification_report(y_test, pred, target_names=nombres, zero_division=0))
            print("Matriz de confusión (filas = real, columnas = predicho):")
            print(confusion_matrix(y_test, pred))
        print("\n===== Reglas del árbol (primeros 3 niveles) =====")
        print(export_text(arbol, feature_names=ENTRADAS, max_depth=3))

        return f"Árbol acc≈{acc_arbol:.3f} | MLP acc≈{acc_mlp:.3f}"

    def decision_auto(self) -> Tuple[int, int]:
        """Devuelve (dx, dy) usando el modelo elegido (árbol o MLP)."""
        if not self.modelo_entrenado or self.scaler is None:
            return 0, 0
        modelo = self.arbol if self.usar == "arbol" else self.mlp
        if modelo is None:
            return 0, 0
        s = self.construir_sample(0, 0)  # lo que "ve" el jugador en este frame
        X = [[getattr(s, c) for c in ENTRADAS]]
        Xs = self.scaler.transform(X)
        accion = int(modelo.predict(Xs)[0])
        self.ultima_accion = accion
        return accion_a_dirs(accion)

    # ---- menú ----
    def _texto(self, txt: str, x: int, y: int, color=None, fuente=None) -> None:
        f = fuente or self.fuente_chica
        self.pantalla.blit(f.render(txt, True, color or self.BLANCO), (x, y))

    @staticmethod
    def _tiempo(segundos: float) -> str:
        m, s = divmod(int(segundos), 60)
        return f"{m} min {s} s" if m else f"{s} s"

    def _dibujar_menu(self, msg: str = "") -> None:
        self.pantalla.fill(self.NEGRO)
        renglon = self.fuente_chica.get_linesize() + 4
        titulo = self.fuente.render("MENÚ — Esquivar", True, self.BLANCO)
        self.pantalla.blit(titulo, (self.w // 2 - titulo.get_width() // 2, int(40 * self.scale)))

        # Columna izquierda: las teclas
        x0 = int(60 * self.scale)
        y = int(110 * self.scale)
        for op in (
            "M  -  Modo manual",
            "C  -  Cargar datos",
            "E  -  Entrenar",
            "",
            "1  -  Que juegue el árbol",
            "2  -  Que juegue la red",
            "",
            "G  -  Guardar",
            "",
            "Esc  -  Salir",
        ):
            self._texto(op, x0, y)
            y += renglon
        if msg:
            self._texto(msg, x0, y + renglon, self.AMARILLO)

        # panel
        x1 = int(self.w * 0.42)
        y = int(110 * self.scale)
        n = len(self.datos)

        self._texto("TUS DATOS", x1, y, self.AMARILLO)
        y += renglon
        self._texto(f"Filas guardadas: {n:,}", x1, y)
        y += renglon
        self._texto(f"Tiempo jugado: {self._tiempo(n / FPS)}  ({FPS} filas por segundo)", x1, y)
        y += renglon
        if self.modelo_entrenado and self.n_train:
            reparto = f"Para entrenar / probar: {self.n_train:,} / {self.n_test:,}  (80 / 20)"
        else:
            reparto = "Para entrenar / probar: se separan al entrenar (80 / 20)"
        self._texto(reparto, x1, y)
        y += renglon
        self._texto(f"Qué ve el modelo: {len(ENTRADAS)} entradas  ->  {len(ACCION_NOMBRES)} acciones", x1, y)
        y += renglon
        self._texto("(las 2 pelotas, el perseguidor y la posición del jugador)", x1, y, self.GRIS)
        y += renglon * 2

        self._texto("MODELOS", x1, y, self.AMARILLO)
        y += renglon
        if self.modelo_entrenado and self.acc_arbol is not None:
            capas = self.mlp.hidden_layer_sizes if self.mlp is not None else ()
            capas_txt = " -> ".join(str(c) for c in (len(ENTRADAS), *capas, len(ACCION_NOMBRES)))
            self._texto(f"Árbol: {self.acc_arbol * 100:.1f} %  de aciertos", x1, y)
            y += renglon
            self._texto(f"Red ({capas_txt}): {self.acc_mlp * 100:.1f} %  de aciertos", x1, y)
            y += renglon
        else:
            self._texto("Sin entrenar. Carga datos (C) y entrena (E).", x1, y, self.GRIS)
            y += renglon
        y += renglon

        # mi name
        firma = self.fuente_chica.render("José Antonio Medina Ayala  -  22121289", True, self.GRIS)
        self.pantalla.blit(firma, (self.w // 2 - firma.get_width() // 2, self.h - firma.get_height() - int(24 * self.scale)))

        pygame.display.flip()

    def mostrar_menu(self) -> None:
        msg = ""
        esperando = True
        while esperando and self.corriendo:
            self._dibujar_menu(msg)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.corriendo = False
                    esperando = False
                elif e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_m:
                        self.modo_auto = False
                        self.datos.clear()
                        self.modelo = None
                        self.modelo_entrenado = False
                        self.colisiones = 0
                        self._reset()
                        esperando = False
                    elif e.key in (pygame.K_1, pygame.K_2, pygame.K_KP1, pygame.K_KP2):
                        if not self.modelo_entrenado:
                            msg = "Primero entrena con E."
                        else:
                            if e.key in (pygame.K_1, pygame.K_KP1):
                                self.usar = "arbol"
                            else:
                                self.usar = "mlp"
                            self.modo_auto = True
                            self.colisiones = 0  # contar golpes desde cero para comparar
                            self._reset()
                            esperando = False
                    elif e.key == pygame.K_c:
                        msg = self.cargar_csv()
                    elif e.key == pygame.K_e:
                        msg = "Entrenando..."
                        self._dibujar_menu(msg)
                        msg = self.entrenar_modelo()
                    elif e.key == pygame.K_g:
                        msg = self.guardar()
                    elif e.key == pygame.K_f:
                        self._toggle_fs()
                    elif e.key == pygame.K_ESCAPE:
                        self.corriendo = False
                        esperando = False

    def _toggle_fs(self) -> None:
        self._fullscreen = not self._fullscreen
        if self._fullscreen:
            info = pygame.display.Info()
            self.pantalla = pygame.display.set_mode(
                (info.current_w, info.current_h), pygame.FULLSCREEN
            )
        else:
            self.pantalla = pygame.display.set_mode(self._ventana)
        self.w, self.h = self.pantalla.get_size()
        self.fondo = pygame.transform.smoothscale(self.fondo, (self.w, self.h))
        self._reset()

    def _dibujar(self) -> None:
        self.pantalla.blit(self.fondo, (0, 0))
        pygame.draw.line(
            self.pantalla, (255, 255, 255), (self.w // 2, self.h // 2 - 10), (self.w // 2, self.h // 2 + 10), 1
        )
        pygame.draw.line(
            self.pantalla, (255, 255, 255), (self.w // 2 - 10, self.h // 2), (self.w // 2 + 10, self.h // 2), 1
        )

        self.frame_tick += 1
        if self.frame_tick >= 8:
            self.frame_i = (self.frame_i + 1) % len(self.frames)
            self.frame_tick = 0
        self.pantalla.blit(self.frames[self.frame_i], self.jugador.topleft)

        for i, p in enumerate(self.pelotas):
            self.pantalla.blit(self.ball_img if i % 2 == 0 else self.ball_img2, p.rect.topleft)

        assert self.perseguidor is not None
        pygame.draw.circle(
            self.pantalla,
            (220, 60, 60),
            (int(self.perseguidor.x), int(self.perseguidor.y)),
            int(self.perseguidor.radio),
        )
        pygame.draw.circle(
            self.pantalla,
            (255, 200, 200),
            (int(self.perseguidor.x), int(self.perseguidor.y)),
            int(self.perseguidor.radio),
            3,
        )

        if self.modo_auto:
            nombre = "ÁRBOL" if self.usar == "arbol" else "MLP"
            acc = ACCION_NOMBRES.get(self.ultima_accion, "-") if self.ultima_accion is not None else "-"
            hud = f"[AUTO {nombre}] acción={acc}  golpes={self.colisiones}  (1/2 cambia modelo)"
        else:
            hud = f"[MANUAL] {len(self.datos)}  golpes={self.colisiones}"
        self.pantalla.blit(self.fuente_chica.render(hud, True, self.AMARILLO), (10, 8))

    def jugar(self) -> None:
        reloj = pygame.time.Clock()
        while self.corriendo:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.corriendo = False
                    return
                if e.type == pygame.KEYDOWN:
                    if e.key in (pygame.K_ESCAPE, pygame.K_p):
                        return
                    if e.key == pygame.K_q:
                        self.corriendo = False
                        return
                    if e.key == pygame.K_f:
                        self._toggle_fs()
                    if self.modo_auto and e.key in (pygame.K_1, pygame.K_KP1):
                        self.usar = "arbol"
                        self.colisiones = 0
                    if self.modo_auto and e.key in (pygame.K_2, pygame.K_KP2):
                        self.usar = "mlp"
                        self.colisiones = 0

            keys = pygame.key.get_pressed()
            if self.modo_auto:
                dx, dy = self.decision_auto()
            else:
                dx, dy = self._dir_teclado(keys)
                self.registrar(dx, dy)

            self._mover_jugador(dx, dy)
            self._mover_pelotas()
            self._mover_perseguidor()
            self.frames_vivos += 1

            if self._colision():
                self.colisiones += 1
                self._reset()

            self._dibujar()
            pygame.display.flip()
            reloj.tick(FPS)

    def loop(self) -> None:
        while self.corriendo:
            self.mostrar_menu()
            if self.corriendo:
                self.jugar()
        pygame.quit()


if __name__ == "__main__":
    Juego().loop()
