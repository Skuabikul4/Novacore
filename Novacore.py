# -*- coding: utf-8 -*-
"""
NOVA CORE — Expansión .io  v2.4  (Menú principal, IA mejorada, ventana adaptable)
========================================================================
Novedades v2.4: menú principal con batalla en vivo, modos (Campaña/Infinito/Sandbox), guardado, logros,
  resolución adaptable, rutas junto al .exe, IA nueva (posturas V, retirada, kiting, prioridades),
  enemigos (Sanador, Ariete, Bombardero, Titán), Cryo, Ignis, Domo Escudo, Artillería, eventos de oleada.
Novedades v2.3:
• ÁRBOL TECNOLÓGICO: 31 nodos en 6 niveles. Solo las raíces al inicio;
  cada investigación abre sus ramas. Conexiones, candados y detalle.
• 3 materiales nuevos: Plastanio, Fase y Nucleonita.
• Máquinas de mayor nivel: Alto Horno, Autoclave, Cristalizador (MK-II),
  Plastiforja, Telar de Fase y Sintetizador Nova (cadena de nivel 3).
• Taladro de Plasma, Torreta Pulsar, Torreta Singular, Muro de Fase,
  Reparador MK-II, Blindaje Reactivo y Arma MK-III.
• T4/T5 ahora exigen plastanio/fase/nucleonita. Objetivos nuevos.
Novedades v2.2: dificultad, pausa con botones, objetivos, x1/x2/x3 (T),
llamar oleada (N), copiar bloque (F), cámara suave, Arc/Reparador/
Kamikaze/Artillero, estadísticas, F11.
Novedades v2.1: A* por unidad, expulsión de paredes, tooltip flotante,
rediseño Mindustry.

Controles:
WASD mover · Ratón apuntar · Clic izq disparar · E minar
B construir (1-4 categoría, Q/E ítem) · Rueda zoom · Clic der vender
Shift mando de tropas · Clic en puesto: producir · I árbol tecnológico
H ayuda · P pausa · M minimapa · TAB mods · T velocidad · N oleada ya
F copiar bloque · G cuadrícula · J objetivos · F11 pantalla completa

Requisito: pip install pygame
"""
import math, random, sys, os, json, heapq, traceback, importlib.util, time
if sys.stdout is None: sys.stdout = open(os.devnull, "w")      # .exe sin consola
if sys.stderr is None: sys.stderr = open(os.devnull, "w")
import pygame

VERSION = "2.4-menu"
BASE_W, BASE_H = 1280, 720
ANCHO, ALTO = BASE_W, BASE_H     # tamaño LÓGICO: se adapta a la ventana (ver Juego.on_resize)
ESC_X = ESC_Y = 1.0               # factor ventana / lógico (para el ratón)
MODO_DEMO = [False]               # True mientras el menú principal muestra su batalla de fondo
TILE = 32
MAP_W = MAP_H = 96
MUNDO_W, MUNDO_H = MAP_W * TILE, MAP_H * TILE
FPS = 60
TIEMPO_OLEADA = 180.0
MAX_OLEADAS = 10
ZOOM_MIN, ZOOM_MAX = 0.45, 2.4
MAX_UNIDADES = 60
ROCA, PARED = 1, 2
AMBAR = (255, 186, 92)

DIFICULTADES = [("Fácil", 0.75, 1.3), ("Normal", 1.0, 1.0), ("Difícil", 1.35, 0.8)]
DIF_DESC = ["Enemigos con 25% menos de vida · más tiempo entre oleadas",
            "La experiencia equilibrada de siempre",
            "Enemigos 35% más fuertes · oleadas 20% más seguidas"]
STATS = {"partidas": 0, "victorias": 0, "mejor_oleada": 0, "sonido": True, "dificultad": 1,
         "volumen": 0.8, "sacudida": True, "vineta": True, "suave": True, "autoguardado": True,
         "objetivos": True, "pantalla_completa": False, "modo": 0, "muertes_total": 0,
         "tiempo_total": 0.0, "logros": []}
MODOS = [("Campaña", "Sobrevive a 10 oleadas y gana. La experiencia clásica con objetivos guiados."),
         ("Infinito", "Las oleadas no terminan: cada vez más grandes, con jefes y eventos. ¿Hasta dónde llegas?"),
         ("Sandbox", "Recursos infinitos, todo el árbol desbloqueado y núcleo invulnerable. Tú llamas las oleadas (N).")]

# ============================================================ DATOS
RECURSOS = ("cobre", "piedra", "hierro", "carbon", "titanio",
            "acero", "grafito", "silicio", "aleacion",
            "plastanio", "fase", "nucleonita")
RES_INFO = {
    "cobre":      {"nombre": "Cobre",      "color": (217, 140, 80),  "adv": False},
    "piedra":     {"nombre": "Piedra",     "color": (150, 150, 158), "adv": False},
    "hierro":     {"nombre": "Hierro",     "color": (186, 190, 202), "adv": False},
    "carbon":     {"nombre": "Carbón",     "color": (96, 96, 110),   "adv": False},
    "titanio":    {"nombre": "Titanio",    "color": (110, 185, 220), "adv": False},
    "acero":      {"nombre": "Acero",      "color": (130, 152, 184), "adv": True},
    "grafito":    {"nombre": "Grafito",    "color": (136, 120, 162), "adv": True},
    "silicio":    {"nombre": "Silicio",    "color": (226, 216, 168), "adv": True},
    "aleacion":   {"nombre": "Aleación",   "color": (248, 205, 92),  "adv": True},
    "plastanio":  {"nombre": "Plastanio",  "color": (150, 214, 122), "adv": True},
    "fase":       {"nombre": "Fase",       "color": (244, 178, 130), "adv": True},
    "nucleonita": {"nombre": "Nucleonita", "color": (150, 235, 250), "adv": True},
}
MINERAL_TILE = {"cobre": 10, "piedra": 11, "hierro": 12, "carbon": 13, "titanio": 14}
TILE_MINERAL = {v: k for k, v in MINERAL_TILE.items()}
DUREZA = {"cobre": 0, "piedra": 0, "hierro": 1, "carbon": 1, "titanio": 2}

CATEGORIAS = [("rec", "1·Recursos"), ("ind", "2·Industria"),
              ("def", "3·Defensa"), ("uni", "4·Unidades")]
CAT_COL = {"rec": (217, 150, 80), "ind": (170, 140, 235),
           "def": (120, 185, 245), "uni": (125, 225, 160)}

EDIFICIOS = {
    "taladro":  {"nombre": "Taladro", "cat": "rec", "costo": {"cobre": 15}, "hp": 80,
                 "vel": 2.2, "cap": 1, "desc": "Extrae minerales (dureza <=1) al núcleo."},
    "taladro2": {"nombre": "Taladro Avanzado", "cat": "rec", "costo": {"cobre": 20, "hierro": 15},
                 "hp": 130, "vel": 1.1, "cap": 2, "req": "taladro2",
                 "desc": "Mina todo, al doble de velocidad."},
    "taladro3": {"nombre": "Taladro de Plasma", "cat": "rec", "costo": {"acero": 20, "fase": 5},
                 "hp": 180, "vel": 0.55, "cap": 2, "req": "taladro3",
                 "desc": "Corte por plasma: 4x la velocidad de un taladro normal."},
    "fundidora": {"nombre": "Fundidora", "cat": "ind", "costo": {"cobre": 25, "piedra": 15},
                  "hp": 120, "req": "metalurgia", "entrada": {"hierro": 2, "carbon": 1},
                  "salida": ("acero", 1), "tproc": 2.0, "desc": "Hierro+carbón -> acero."},
    "prensa":   {"nombre": "Prensa", "cat": "ind", "costo": {"cobre": 20, "piedra": 10},
                 "hp": 100, "req": "metalurgia", "entrada": {"carbon": 2},
                 "salida": ("grafito", 1), "tproc": 1.8, "desc": "Carbón comprimido -> grafito."},
    "hornosil": {"nombre": "Horno de Silicio", "cat": "ind", "costo": {"cobre": 25, "hierro": 10},
                 "hp": 120, "req": "silicio", "entrada": {"piedra": 2, "carbon": 1},
                 "salida": ("silicio", 1), "tproc": 2.2, "desc": "Piedra+carbón -> silicio."},
    "forja":    {"nombre": "Forja de Aleación", "cat": "ind", "costo": {"hierro": 40, "acero": 10},
                 "hp": 160, "req": "aleacion", "entrada": {"acero": 1, "titanio": 2, "grafito": 1},
                 "salida": ("aleacion", 1), "tproc": 3.0, "desc": "Acero+titanio+grafito -> aleación."},
    "altohorno": {"nombre": "Alto Horno", "cat": "ind", "costo": {"acero": 25, "silicio": 15},
                  "hp": 200, "req": "altohorno", "entrada": {"hierro": 3, "carbon": 2},
                  "salida": ("acero", 3), "tproc": 2.0, "desc": "MK-II: 3 aceros por ciclo. Fundidora x3."},
    "autoclave": {"nombre": "Autoclave", "cat": "ind", "costo": {"grafito": 25, "fase": 8},
                  "hp": 180, "req": "autoclave", "entrada": {"carbon": 3},
                  "salida": ("grafito", 3), "tproc": 2.0, "desc": "MK-II: grafito puro a presión. Prensa x3."},
    "cristalizador": {"nombre": "Cristalizador", "cat": "ind", "costo": {"silicio": 25, "plastanio": 10},
                      "hp": 180, "req": "cristalizador", "entrada": {"piedra": 3, "carbon": 1},
                      "salida": ("silicio", 3), "tproc": 2.0, "desc": "MK-II: silicio monocristalino. Horno x3."},
    "plastiforja": {"nombre": "Plastiforja", "cat": "ind", "costo": {"hierro": 35, "grafito": 20},
                    "hp": 170, "req": "plastanio", "entrada": {"titanio": 2, "grafito": 1},
                    "salida": ("plastanio", 1), "tproc": 2.6, "desc": "Titanio+grafito -> plastanio."},
    "telar":    {"nombre": "Telar de Fase", "cat": "ind", "costo": {"plastanio": 15, "silicio": 25},
                 "hp": 170, "req": "fase", "entrada": {"titanio": 1, "silicio": 2},
                 "salida": ("fase", 1), "tproc": 3.0, "desc": "Teje titanio y silicio -> fibra de fase."},
    "sintetizador": {"nombre": "Sintetizador Nova", "cat": "ind",
                     "costo": {"aleacion": 20, "fase": 15, "plastanio": 15},
                     "hp": 220, "req": "nucleonita",
                     "entrada": {"aleacion": 1, "plastanio": 1, "fase": 1},
                     "salida": ("nucleonita", 1), "tproc": 4.0,
                     "desc": "Nivel 3: aleación+plastanio+fase -> nucleonita."},
    "torreta1": {"nombre": "Torreta Bolt", "cat": "def", "costo": {"cobre": 20}, "hp": 130,
                 "municion": "cobre", "dano": 12, "cadencia": 0.55, "rango": 180,
                 "desc": "Torreta básica."},
    "torreta2": {"nombre": "Torreta Scatter", "cat": "def", "costo": {"cobre": 35, "hierro": 20},
                 "hp": 140, "req": "torreta2", "municion": "hierro", "dano": 9,
                 "cadencia": 0.5, "rango": 200, "doble": True, "desc": "Disparo doble rápido."},
    "torreta3": {"nombre": "Torreta Lance", "cat": "def", "costo": {"hierro": 40, "grafito": 15},
                 "hp": 160, "req": "torreta3", "municion": "grafito", "dano": 34,
                 "cadencia": 1.15, "rango": 255, "desc": "Largo alcance, gran daño."},
    "torreta4": {"nombre": "Torreta Nova", "cat": "def", "costo": {"hierro": 60, "titanio": 30, "aleacion": 10},
                 "hp": 180, "req": "torreta4", "municion": "aleacion", "dano": 55,
                 "cadencia": 1.5, "rango": 270, "area": 70, "desc": "Proyectiles explosivos de área."},
    "torreta5": {"nombre": "Torreta Arc", "cat": "def", "costo": {"cobre": 40, "hierro": 25, "silicio": 10},
                 "hp": 150, "req": "torreta5", "municion": "carbon", "dano": 16,
                 "cadencia": 0.7, "rango": 150, "arco": 3,
                 "desc": "Rayo encadenado: hiere hasta a 3 enemigos."},
    "torreta6": {"nombre": "Torreta Pulsar", "cat": "def", "costo": {"plastanio": 20, "grafito": 25},
                 "hp": 190, "req": "torreta6", "municion": "plastanio", "dano": 14,
                 "cadencia": 0.16, "rango": 215, "desc": "Cadencia extrema: 6 disparos por segundo."},
    "torreta7": {"nombre": "Torreta Singular", "cat": "def",
                 "costo": {"nucleonita": 12, "fase": 20, "aleacion": 20},
                 "hp": 260, "req": "torreta7", "municion": "nucleonita", "dano": 120,
                 "cadencia": 2.2, "rango": 320, "area": 90,
                 "desc": "Colapso de singularidad: devastación de área."},
    "torreta8": {"nombre": "Torreta Cryo", "cat": "def", "costo": {"silicio": 30, "hierro": 40, "plastanio": 6},
                 "hp": 170, "req": "torreta8", "municion": "silicio", "dano": 6,
                 "cadencia": 0.9, "rango": 140, "frio": 2.5,
                 "desc": "Pulso gélido: ralentiza y daña a todos en su radio."},
    "torreta9": {"nombre": "Torreta Ignis", "cat": "def", "costo": {"hierro": 35, "silicio": 20},
                 "hp": 190, "req": "torreta9", "municion": "carbon", "dano": 9,
                 "cadencia": 0.14, "rango": 105, "llama": True,
                 "desc": "Lanzallamas: arrasa en cono a corta distancia."},
    "domo":     {"nombre": "Domo Escudo", "cat": "def", "costo": {"plastanio": 20, "silicio": 35},
                 "hp": 300, "req": "domo", "domo": {"radio": 135, "escudo": 600, "regen": 30},
                 "desc": "Absorbe proyectiles enemigos en un radio. Se regenera."},
    "muro":     {"nombre": "Muro", "cat": "def", "costo": {"piedra": 6}, "hp": 420,
                 "desc": "Barrera. Los enemigos la rodean o la rompen."},
    "muro2":    {"nombre": "Muro Blindado", "cat": "def", "costo": {"piedra": 20, "acero": 4},
                 "hp": 1500, "req": "metalurgia", "desc": "Barrera de acero, muy resistente."},
    "muro3":    {"nombre": "Muro de Fase", "cat": "def", "costo": {"plastanio": 6, "fase": 4},
                 "hp": 4200, "req": "fase", "desc": "Blindaje de fase: casi indestructible."},
    "reparador": {"nombre": "Reparador", "cat": "def", "costo": {"cobre": 30, "hierro": 15},
                  "hp": 110, "req": "reparador", "reparar": {"radio": 110, "hps": 5.0},
                  "desc": "Repara las estructuras y el núcleo cercanos."},
    "reparador2": {"nombre": "Reparador MK-II", "cat": "def", "costo": {"plastanio": 15, "silicio": 30},
                   "hp": 160, "req": "reparador2", "reparar": {"radio": 170, "hps": 12.0},
                   "desc": "Nanorrepairadores: 12 HP/s en gran radio."},
    "puesto_t": {"nombre": "Puesto Terrestre", "cat": "uni", "costo": {"cobre": 60, "hierro": 40},
                 "hp": 240, "req": "puesto_t", "lineas": ["gt", "gs"],
                 "desc": "Fabrica unidades terrestres T1. Clic para producir."},
    "puesto_a": {"nombre": "Puesto Aéreo", "cat": "uni", "costo": {"hierro": 60, "silicio": 30},
                 "hp": 240, "req": "puesto_a", "lineas": ["at", "as"],
                 "desc": "Fabrica unidades aéreas T1. Clic para producir."},
    "puesto_c": {"nombre": "Puesto de Artillería", "cat": "uni", "costo": {"hierro": 70, "grafito": 40},
                 "hp": 260, "req": "puesto_c", "lineas": ["gc"],
                 "desc": "Fabrica artillería móvil: daño de área a gran distancia."},
    "mejora2":  {"nombre": "Reconstructor T2", "cat": "uni", "costo": {"hierro": 50, "acero": 25},
                 "hp": 200, "req": "mejora2", "tier": 2, "desc": "Mejora unidades T1 cercanas a T2."},
    "mejora3":  {"nombre": "Reconstructor T3", "cat": "uni", "costo": {"acero": 60, "silicio": 40},
                 "hp": 220, "req": "mejora3", "tier": 3, "desc": "Mejora unidades T2 cercanas a T3."},
    "mejora4":  {"nombre": "Reconstructor T4", "cat": "uni", "costo": {"silicio": 80, "grafito": 60},
                 "hp": 240, "req": "mejora4", "tier": 4, "desc": "T3 -> T4. Ahora exige plastanio."},
    "mejora5":  {"nombre": "Reconstructor T5", "cat": "uni",
                 "costo": {"aleacion": 90, "titanio": 60, "fase": 20},
                 "hp": 260, "req": "mejora5", "tier": 5,
                 "desc": "T4 -> T5: titanes. Exige fase y nucleonita."},
}

# ---------------- ÁRBOL TECNOLÓGICO (col = nivel, fila = posición) ----------------
TECNOLOGIAS = [
    # --- Nivel 0: RAÍCES (únicas disponibles al empezar) ---
    {"id": "taladro2", "nombre": "Taladro avanzado", "col": 0, "fila": 0, "reqs": [],
     "costo": {"cobre": 30, "hierro": 20}, "desc": "Mina titanio y al doble de velocidad."},
    {"id": "metalurgia", "nombre": "Metalurgia", "col": 0, "fila": 2, "reqs": [],
     "costo": {"cobre": 40, "piedra": 30}, "desc": "Fundidora, Prensa y Muro Blindado."},
    {"id": "torreta2", "nombre": "Torreta Scatter", "col": 0, "fila": 5, "reqs": [],
     "costo": {"cobre": 40, "hierro": 30}, "desc": "Doble disparo, munición: hierro."},
    {"id": "puesto_t", "nombre": "Puesto Terrestre", "col": 0, "fila": 7, "reqs": [],
     "costo": {"cobre": 60, "hierro": 40}, "desc": "Unidades terrestres de asalto y apoyo."},
    # --- Nivel 1 ---
    {"id": "minado2", "nombre": "Minería MK-II", "col": 1, "fila": 0, "reqs": ["taladro2"],
     "costo": {"cobre": 60, "hierro": 20}, "desc": "Minas a mano el doble de rápido."},
    {"id": "propulsores", "nombre": "Propulsores", "col": 1, "fila": 1, "reqs": ["taladro2"],
     "costo": {"hierro": 30, "titanio": 10}, "desc": "Tu unidad se mueve un 25% más rápido."},
    {"id": "silicio", "nombre": "Silicio", "col": 1, "fila": 2, "reqs": ["metalurgia"],
     "costo": {"hierro": 30, "grafito": 20}, "desc": "Horno de Silicio (piedra+carbón)."},
    {"id": "reparador", "nombre": "Reparador", "col": 1, "fila": 3, "reqs": ["metalurgia"],
     "costo": {"cobre": 50, "hierro": 25}, "desc": "Repara estructuras cercanas."},
    {"id": "nucleo2", "nombre": "Núcleo reforzado", "col": 1, "fila": 4, "reqs": ["metalurgia"],
     "costo": {"hierro": 80, "piedra": 60}, "desc": "+600 de vida máxima para el núcleo."},
    {"id": "torreta3", "nombre": "Torreta Lance", "col": 1, "fila": 5, "reqs": ["torreta2"],
     "costo": {"hierro": 50, "grafito": 25}, "desc": "Francotiradora, munición: grafito."},
    {"id": "mejora_disparo", "nombre": "Arma MK-II", "col": 1, "fila": 6, "reqs": ["torreta2"],
     "costo": {"hierro": 50, "titanio": 20}, "desc": "Tu unidad dispara con el doble de daño."},
    {"id": "mejora2", "nombre": "Reconstructor T2", "col": 1, "fila": 7, "reqs": ["puesto_t"],
     "costo": {"hierro": 40, "acero": 20}, "desc": "Primer escalón de mejora de unidades."},
    # --- Nivel 2 ---
    {"id": "aleacion", "nombre": "Aleación", "col": 2, "fila": 2, "reqs": ["silicio"],
     "costo": {"acero": 40, "silicio": 30}, "desc": "Forja de Aleación: el material dorado."},
    {"id": "plastanio", "nombre": "Plastiforja", "col": 2, "fila": 3, "reqs": ["silicio"],
     "costo": {"grafito": 30, "titanio": 25}, "desc": "Plastanio: polímero blindado verde."},
    {"id": "blindaje", "nombre": "Blindaje Reactivo", "col": 2, "fila": 4, "reqs": ["nucleo2"],
     "costo": {"acero": 30, "piedra": 40}, "desc": "+60 de vida máxima para tu unidad."},
    {"id": "torreta5", "nombre": "Torreta Arc", "col": 2, "fila": 5, "reqs": ["torreta3"],
     "costo": {"hierro": 40, "silicio": 20}, "desc": "Rayos que saltan entre enemigos."},
    {"id": "puesto_a", "nombre": "Puesto Aéreo", "col": 2, "fila": 6, "reqs": ["puesto_t", "silicio"],
     "costo": {"hierro": 50, "silicio": 30}, "desc": "Unidades aéreas: vuelan sobre paredes."},
    {"id": "mejora3", "nombre": "Reconstructor T3", "col": 2, "fila": 7, "reqs": ["mejora2"],
     "costo": {"acero": 50, "silicio": 35}, "desc": "Unidades medianas con más blindaje."},
    # --- Nivel 3 ---
    {"id": "altohorno", "nombre": "Alto Horno", "col": 3, "fila": 1, "reqs": ["aleacion"],
     "costo": {"acero": 30, "silicio": 20}, "desc": "MK-II del acero: 3 por ciclo."},
    {"id": "torreta4", "nombre": "Torreta Nova", "col": 3, "fila": 2, "reqs": ["aleacion"],
     "costo": {"hierro": 60, "aleacion": 20, "silicio": 25},
     "desc": "Explosiva de área, munición: aleación."},
    {"id": "fase", "nombre": "Telar de Fase", "col": 3, "fila": 3, "reqs": ["plastanio"],
     "costo": {"plastanio": 20, "silicio": 40}, "desc": "Fibra de fase + Muro de Fase."},
    {"id": "torreta6", "nombre": "Torreta Pulsar", "col": 3, "fila": 4, "reqs": ["plastanio"],
     "costo": {"plastanio": 15, "grafito": 30}, "desc": "6 disparos/s, munición: plastanio."},
    {"id": "cristalizador", "nombre": "Cristalizador", "col": 3, "fila": 5, "reqs": ["plastanio"],
     "costo": {"plastanio": 10, "silicio": 25}, "desc": "MK-II del silicio: 3 por ciclo."},
    {"id": "mejora4", "nombre": "Reconstructor T4", "col": 3, "fila": 7, "reqs": ["mejora3"],
     "costo": {"silicio": 70, "grafito": 50}, "desc": "Colosos con proyectiles explosivos."},
    # --- Nivel 4 ---
    {"id": "taladro3", "nombre": "Taladro de Plasma", "col": 4, "fila": 0, "reqs": ["fase"],
     "costo": {"plastanio": 20, "fase": 10}, "desc": "Extracción 4x: corte por plasma."},
    {"id": "nucleonita", "nombre": "Sintetizador Nova", "col": 4, "fila": 3, "reqs": ["aleacion", "fase"],
     "costo": {"fase": 15, "plastanio": 25, "aleacion": 20},
     "desc": "Nivel 3: fusiona los 3 avanzados en nucleonita."},
    {"id": "autoclave", "nombre": "Autoclave", "col": 4, "fila": 4, "reqs": ["fase"],
     "costo": {"fase": 10, "grafito": 40}, "desc": "MK-II del grafito: 3 por ciclo."},
    {"id": "reparador2", "nombre": "Reparador MK-II", "col": 4, "fila": 5, "reqs": ["fase"],
     "costo": {"plastanio": 15, "silicio": 30}, "desc": "12 HP/s en 170 px de radio."},
    {"id": "mejora5", "nombre": "Reconstructor T5", "col": 4, "fila": 7, "reqs": ["mejora4"],
     "costo": {"aleacion": 60, "plastanio": 30}, "desc": "La cúspide: titanes de tier 5."},
    # --- Nivel 5 ---
    {"id": "torreta7", "nombre": "Torreta Singular", "col": 5, "fila": 3, "reqs": ["nucleonita"],
     "costo": {"nucleonita": 10, "fase": 20}, "desc": "Daño 120 de área. El fin de todo."},
    {"id": "torreta9", "nombre": "Torreta Ignis", "col": 2, "fila": 1, "reqs": ["silicio"],
     "costo": {"hierro": 40, "silicio": 20}, "desc": "Lanzallamas de corto alcance (carbón)."},
    {"id": "torreta8", "nombre": "Torreta Cryo", "col": 4, "fila": 1, "reqs": ["altohorno"],
     "costo": {"plastanio": 15, "silicio": 40}, "desc": "Ralentiza a todos los enemigos cercanos."},
    {"id": "domo", "nombre": "Domo Escudo", "col": 4, "fila": 2, "reqs": ["fase"],
     "costo": {"plastanio": 20, "silicio": 40}, "desc": "Escudo regenerable contra proyectiles."},
    {"id": "puesto_c", "nombre": "Artillería", "col": 3, "fila": 6, "reqs": ["puesto_a"],
     "costo": {"hierro": 60, "grafito": 35}, "desc": "Unidades de artillería de área."},
    {"id": "mejora_disparo2", "nombre": "Arma MK-III", "col": 5, "fila": 4, "reqs": ["nucleonita"],
     "costo": {"nucleonita": 8, "titanio": 40}, "desc": "Tu unidad dispara con daño x4 (48)."},
]

LINEAS = {
    "gt": {"nombre": "Terrestre · Asalto", "clase": "ataque", "aire": False,
           "nombres": ["Piquero", "Guerrero", "Caballero", "Verdugo", "Coloso"],
           "base": {"hp": 70, "dano": 7, "cad": 0.5, "rango": 150, "vel": 85},
           "costo": {"cobre": 25, "hierro": 10}, "tprod": 6},
    "gs": {"nombre": "Terrestre · Apoyo", "clase": "apoyo", "aire": False,
           "nombres": ["Auxiliar", "Sanador", "Cirujano", "Bastión", "Égida"],
           "base": {"hp": 60, "cura": 6, "rango": 130, "vel": 95},
           "costo": {"cobre": 20, "piedra": 10}, "tprod": 7},
    "at": {"nombre": "Aéreo · Asalto", "clase": "ataque", "aire": True,
           "nombres": ["Chispa", "Halcón", "Cóndor", "Tempestad", "Supernova"],
           "base": {"hp": 50, "dano": 6, "cad": 0.42, "rango": 165, "vel": 125},
           "costo": {"cobre": 30, "hierro": 15}, "tprod": 8},
    "as": {"nombre": "Aéreo · Apoyo", "clase": "apoyo", "aire": True,
           "nombres": ["Brote", "Aura", "Nimbo", "Céfiro", "Génesis"],
           "base": {"hp": 45, "cura": 5, "rango": 140, "vel": 135},
           "costo": {"cobre": 25, "piedra": 12}, "tprod": 8},
}
LINEAS["gc"] = {"nombre": "Terrestre · Artillería", "clase": "ataque", "aire": False,
                "nombres": ["Mortero", "Obús", "Cañón", "Coloso de asedio", "Devastador"],
                "base": {"hp": 75, "dano": 14, "cad": 1.7, "rango": 230, "vel": 58},
                "costo": {"hierro": 30, "grafito": 15}, "tprod": 10}
TIER_HP    = [1, 2.1, 4.2, 7.5, 12.0]
TIER_DMG   = [1, 1.9, 3.4, 5.6, 9.0]
TIER_VEL   = [1, 1.04, 1.08, 1.06, 1.02]
TIER_RAD_G = [9, 11, 14, 18, 23]
TIER_RAD_A = [8, 10, 12, 15, 19]
TIER_COL   = [(158, 164, 176), (100, 205, 190), (100, 165, 245), (188, 128, 245), (250, 178, 74)]
MEJORA_MULT  = {2: 2.5, 3: 5.0, 4: 9.0, 5: 15.0}
MEJORA_EXTRA = {2: {"acero": 8}, 3: {"silicio": 12},
                4: {"grafito": 15, "aleacion": 6, "plastanio": 8},
                5: {"aleacion": 20, "fase": 10, "nucleonita": 6}}

def stats_unidad(linea, tier):
    L = LINEAS[linea]; b = L["base"]; i = tier - 1
    s = {"hp": int(b["hp"] * TIER_HP[i]), "vel": b["vel"] * TIER_VEL[i],
         "rango": b["rango"] + 14 * i,
         "radio": (TIER_RAD_A if L["aire"] else TIER_RAD_G)[i],
         "nombre": L["nombres"][i], "color": TIER_COL[i]}
    if L["clase"] == "ataque":
        s["dano"] = round(b["dano"] * TIER_DMG[i], 1); s["cad"] = b["cad"]; s["cura"] = 0
    else:
        s["cura"] = b["cura"] * TIER_DMG[i]; s["dano"] = 0; s["cad"] = 0
    return s

def costo_mejora(linea, tier):
    c = {r: int(round(v * MEJORA_MULT[tier])) for r, v in LINEAS[linea]["costo"].items()}
    for r, v in MEJORA_EXTRA[tier].items():
        c[r] = c.get(r, 0) + v
    return c

def tiempo_mejora(tier): return 4 + 2 * tier

ENEMIGO_TIPO = {
    "drone":     {"hp": 34, "vel": 56, "dano": 8, "radio": 10, "color": (226, 84, 70),
                  "botin": {"cobre": 2}, "comp": "nucleo"},
    "veloz":     {"hp": 22, "vel": 108, "dano": 6, "radio": 8, "color": (235, 200, 76),
                  "botin": {"hierro": 2}, "comp": "economia"},
    "escupidor": {"hp": 45, "vel": 44, "dano": 7, "radio": 11, "color": (248, 140, 92),
                  "botin": {"cobre": 2, "carbon": 1}, "comp": "ranged", "rango": 150, "cad": 1.6},
    "tanque":    {"hp": 135, "vel": 34, "dano": 18, "radio": 14, "color": (172, 94, 218),
                  "botin": {"hierro": 2, "titanio": 2}, "comp": "nucleo"},
    "avispa":    {"hp": 26, "vel": 130, "dano": 7, "radio": 8, "color": (248, 162, 64),
                  "botin": {"hierro": 1, "grafito": 1}, "comp": "caza", "aire": True},
    "kamikaze":  {"hp": 40, "vel": 78, "dano": 30, "radio": 9, "color": (255, 96, 56),
                  "botin": {"carbon": 2}, "comp": "nucleo", "kamikaze": True},
    "artillero": {"hp": 70, "vel": 30, "dano": 22, "radio": 13, "color": (232, 112, 170),
                  "botin": {"hierro": 3, "grafito": 1}, "comp": "ranged", "rango": 260, "cad": 2.4},
    "bruto":     {"hp": 900, "vel": 26, "dano": 40, "radio": 24, "color": (248, 74, 112),
                  "botin": {"titanio": 15, "aleacion": 5}, "comp": "nucleo", "boss": True},
    "sanador":   {"hp": 70, "vel": 40, "dano": 0, "radio": 11, "color": (120, 232, 160),
                  "botin": {"cobre": 3, "grafito": 1}, "comp": "apoyo", "cura": 9.0},
    "ariete":    {"hp": 420, "vel": 30, "dano": 26, "radio": 17, "color": (214, 150, 80),
                  "botin": {"hierro": 4, "acero": 2}, "comp": "nucleo", "asedio": 2.4},
    "bombardero": {"hp": 95, "vel": 66, "dano": 34, "radio": 12, "color": (190, 120, 240),
                  "botin": {"hierro": 2, "silicio": 2}, "comp": "bomber", "aire": True},
    "titan":     {"hp": 1900, "vel": 22, "dano": 58, "radio": 30, "color": (250, 96, 60),
                  "botin": {"titanio": 30, "aleacion": 12, "plastanio": 8}, "comp": "nucleo",
                  "boss": True, "onda": 130},
}
COMP_DESC = {"nucleo": "Avanza hacia el núcleo", "economia": "Caza tu economía",
             "ranged": "Dispara a distancia", "caza": "Caza torretas y tropas",
             "apoyo": "Cura a los demás enemigos", "bomber": "Bombardea tu base desde el aire"}

# ============================================================ UTILIDADES
def clamp(v, a, b): return a if v < a else b if v > b else v
def dif_ang(a, b): return (b - a + math.pi) % (2 * math.pi) - math.pi

def raton():
    """Posición del ratón en coordenadas LÓGICAS (ya corregida por el escalado de la ventana)."""
    x, y = pygame.mouse.get_pos()
    return (x / ESC_X, y / ESC_Y)

def a_logico(p):
    return (p[0] / ESC_X, p[1] / ESC_Y)

def calcular_logico(w, h):
    """Tamaño lógico para una ventana w×h: nunca menor que 1280×720 (nada se corta) y
    sin barras negras: la dimensión sobrante enseña más mundo y la interfaz se ancla a los bordes."""
    s = max(0.35, min(w / BASE_W, h / BASE_H))
    return max(BASE_W, int(round(w / s))), max(BASE_H, int(round(h / s)))

_fuentes = {}
def fuente(tam, mono=False, bold=False):
    k = (tam, mono, bold)
    f = _fuentes.get(k)
    if f is None:
        noms = ["consolas", "dejavusansmono", "monospace"] if mono else \
               ["segoeui", "roboto", "dejavusans", "arial"]
        try:
            f = pygame.font.SysFont(noms, tam, bold=bold)
        except Exception:
            f = pygame.font.Font(None, tam); f.set_bold(bold)
        _fuentes[k] = f
    return f

def recortar(s, tam, ancho, mono=False, bold=False):
    f = fuente(tam, mono, bold)
    if f.size(s)[0] <= ancho: return s
    while len(s) > 1 and f.size(s + "…")[0] > ancho: s = s[:-1]
    return s + "…"

def crear_vineta(color, fuerza):
    w, h = 64, 36
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        for x in range(w):
            dx = (x / (w - 1) - 0.5) * 2; dy = (y / (h - 1) - 0.5) * 2
            d = min(1.0, math.hypot(dx * 0.9, dy))
            a = int((max(0.0, d - 0.55) / 0.45) ** 1.6 * fuerza)
            s.set_at((x, y), (color[0], color[1], color[2], min(255, a)))
    return pygame.transform.smoothscale(s, (ANCHO, ALTO))

def txt(surf, s, x, y, tam, color=(222, 228, 238), align="topleft", bold=False, mono=False):
    im = fuente(tam, mono, bold).render(s, True, color)
    r = im.get_rect(**{align: (int(x), int(y))})
    surf.blit(im, r)
    return r

_CAJAS = {}
def caja(surf, x, y, w, h, alfa=205):
    w, h = max(8, int(w)), max(8, int(h))
    k = (w, h, alfa)
    sp = _CAJAS.get(k)
    if sp is None:
        if len(_CAJAS) > 160: _CAJAS.clear()
        sp = pygame.Surface((w, h), pygame.SRCALPHA)
        for yy in range(h):
            t = yy / max(1, h - 1)
            pygame.draw.line(sp, (int(24 - 9 * t), int(26 - 9 * t), int(35 - 12 * t), alfa), (0, yy), (w, yy))
        mask = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=6)
        sp.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        pygame.draw.rect(sp, (98, 104, 124, 240), sp.get_rect(), 1, border_radius=6)
        pygame.draw.line(sp, (160, 168, 190, 70), (7, 1), (w - 7, 1), 1)
        a = (255, 186, 92, 190); L = min(9, w // 4, h // 4)
        for px, py, dx, dy in ((3, 3, 1, 1), (w - 4, 3, -1, 1), (3, h - 4, 1, -1), (w - 4, h - 4, -1, -1)):
            pygame.draw.line(sp, a, (px, py), (px + dx * L, py), 1)
            pygame.draw.line(sp, a, (px, py), (px, py + dy * L), 1)
        _CAJAS[k] = sp
    surf.blit(sp, (int(x), int(y)))

_BRILLOS = {}
def brillo(color, r):
    r = max(3, int(r)); k = (tuple(color), r)
    sp = _BRILLOS.get(k)
    if sp is None:
        if len(_BRILLOS) > 300: _BRILLOS.clear()
        sp = pygame.Surface((r * 2, r * 2)); sp.fill((0, 0, 0))
        for i in range(r, 0, -2):
            f = (1 - i / r) ** 2 * 0.9
            pygame.draw.circle(sp, (int(color[0] * f), int(color[1] * f), int(color[2] * f)), (r, r), i)
        _BRILLOS[k] = sp
    return sp

def dib_brillo(surf, x, y, color, r):
    sp = brillo(color, r)
    surf.blit(sp, (int(x) - sp.get_width() // 2, int(y) - sp.get_height() // 2),
              special_flags=pygame.BLEND_RGB_ADD)

_SOMBRAS = {}
def dib_sombra(surf, x, y, rx, ry=None, alfa=80):
    rx = max(2, int(rx)); ry = max(2, int(ry if ry else rx * 0.55)); k = (rx, ry, alfa)
    sp = _SOMBRAS.get(k)
    if sp is None:
        sp = pygame.Surface((rx * 2 + 2, ry * 2 + 2), pygame.SRCALPHA)
        pygame.draw.ellipse(sp, (0, 0, 0, alfa), sp.get_rect())
        _SOMBRAS[k] = sp
    surf.blit(sp, (int(x) - rx, int(y) - ry))

def parrafo(surf, texto, x, y, ancho, tam=16, color=(205, 210, 220), interl=None, bold=False):
    """Escribe texto con salto de línea automático; devuelve la y final."""
    f = fuente(tam, False, bold); interl = interl or int(tam * 1.35)
    for src in str(texto).split("\n"):
        linea = ""
        for p in src.split(" "):
            prueba = (linea + " " + p).strip()
            if f.size(prueba)[0] <= ancho or not linea: linea = prueba
            else:
                surf.blit(f.render(linea, True, color), (int(x), int(y))); y += interl; linea = p
        surf.blit(f.render(linea, True, color), (int(x), int(y))); y += interl
    return y

def icono_res(surf, res, cx, cy, r=6):
    col = RES_INFO[res]["color"]
    pygame.draw.rect(surf, col, (int(cx - r), int(cy - r), 2 * r, 2 * r), border_radius=1)
    pygame.draw.rect(surf, (14, 15, 19), (int(cx - r), int(cy - r), 2 * r, 2 * r), 1, border_radius=1)
    pygame.draw.line(surf, tuple(min(255, c + 55) for c in col),
                     (int(cx - r + 1), int(cy - r + 1)), (int(cx + r - 2), int(cy - r + 1)), 1)
    if RES_INFO[res]["adv"]:
        pygame.draw.rect(surf, (250, 250, 255), (int(cx - 2), int(cy - 2), 4, 4))

def dib_chips(surf, costo, x, y, nucleo=None):
    dx = 0
    for r, cant in costo.items():
        if r not in RES_INFO: continue
        icono_res(surf, r, x + dx + 6, y + 7, 6)
        tiene = nucleo is None or nucleo.get(r, 0) >= cant
        im = fuente(15).render(str(cant), True, (225, 230, 240) if tiene else (255, 95, 85))
        surf.blit(im, (int(x + dx + 15), int(y)))
        dx += 15 + im.get_width() + 8
    return dx

def dib_icono_ed(surf, tipo, cx, cy):
    cfg = EDIFICIOS[tipo]
    cx, cy = int(cx), int(cy)
    if "vel" in cfg:
        col = (150, 230, 255) if cfg["vel"] <= 0.6 else \
              ((120, 200, 255) if cfg["cap"] >= 2 else (210, 160, 90))
        pygame.draw.rect(surf, (74, 76, 84), (cx - 9, cy - 9, 18, 18), border_radius=2)
        pygame.draw.rect(surf, (20, 22, 27), (cx - 9, cy - 9, 18, 18), 2, border_radius=2)
        pygame.draw.circle(surf, (36, 38, 44), (cx, cy), 5)
        for i in range(3):
            a = i * math.tau / 3 + 0.5
            pygame.draw.line(surf, col, (cx, cy), (cx + math.cos(a) * 8, cy + math.sin(a) * 8), 2)
    elif "entrada" in cfg:
        col = RES_INFO[cfg["salida"][0]]["color"]
        pygame.draw.rect(surf, (62, 64, 74), (cx - 9, cy - 6, 18, 14), border_radius=2)
        pygame.draw.rect(surf, (20, 22, 27), (cx - 9, cy - 6, 18, 14), 2, border_radius=2)
        pygame.draw.rect(surf, (42, 45, 54), (cx - 6, cy - 11, 5, 6))
        pygame.draw.circle(surf, col, (cx + 3, cy + 1), 4)
        pygame.draw.circle(surf, (20, 22, 27), (cx + 3, cy + 1), 4, 1)
    elif "municion" in cfg:
        col = RES_INFO[cfg["municion"]]["color"]
        pygame.draw.circle(surf, (72, 76, 88), (cx, cy), 9)
        pygame.draw.circle(surf, (20, 22, 27), (cx, cy), 9, 2)
        pygame.draw.line(surf, (46, 50, 60), (cx, cy), (cx + 10, cy), 5)
        pygame.draw.circle(surf, col, (cx + 10, cy), 3)
    elif "lineas" in cfg:
        col = (125, 225, 160) if not LINEAS[cfg["lineas"][0]]["aire"] else (140, 205, 245)
        pygame.draw.rect(surf, (56, 62, 72), (cx - 10, cy - 8, 20, 16), border_radius=2)
        pygame.draw.rect(surf, (20, 22, 27), (cx - 10, cy - 8, 20, 16), 2, border_radius=2)
        pygame.draw.polygon(surf, col, [(cx, cy - 5), (cx + 5, cy + 3), (cx - 5, cy + 3)])
    elif "tier" in cfg:
        col = TIER_COL[cfg["tier"] - 1]
        pygame.draw.rect(surf, (54, 58, 70), (cx - 10, cy - 9, 20, 18), border_radius=2)
        pygame.draw.rect(surf, (20, 22, 27), (cx - 10, cy - 9, 20, 18), 2, border_radius=2)
        for i in range(min(4, cfg["tier"] - 1)):
            yy = cy + 5 - i * 4
            pygame.draw.line(surf, col, (cx - 5, yy), (cx, yy - 3), 2)
            pygame.draw.line(surf, col, (cx, yy - 3), (cx + 5, yy), 2)
    elif "domo" in cfg:
        c = (130, 200, 255)
        pygame.draw.rect(surf, (48, 58, 74), (cx - 9, cy - 3, 18, 12), border_radius=2)
        pygame.draw.arc(surf, c, (cx - 10, cy - 12, 20, 20), 0, math.pi, 2)
        pygame.draw.circle(surf, c, (cx, cy + 2), 3)
    elif "reparar" in cfg:
        g = (110, 230, 140)
        pygame.draw.rect(surf, (50, 66, 58), (cx - 9, cy - 9, 18, 18), border_radius=2)
        pygame.draw.rect(surf, (20, 22, 27), (cx - 9, cy - 9, 18, 18), 2, border_radius=2)
        pygame.draw.rect(surf, g, (cx - 2, cy - 6, 4, 12))
        pygame.draw.rect(surf, g, (cx - 6, cy - 2, 12, 4))
    else:
        col = (120, 104, 84) if tipo == "muro" else (100, 112, 132)
        pygame.draw.rect(surf, col, (cx - 9, cy - 9, 18, 18), border_radius=1)
        pygame.draw.rect(surf, (24, 24, 28), (cx - 9, cy - 9, 18, 18), 2, border_radius=1)
        pygame.draw.line(surf, (30, 30, 34), (cx - 9, cy), (cx + 9, cy), 2)

# ---------------- HJSON (subconjunto tolerante) ----------------
class _HJ:
    def __init__(self, t): self.t = t; self.i = 0; self.n = len(t)
    def ws(self):
        while self.i < self.n:
            c = self.t[self.i]
            if c in " \t\r\n,": self.i += 1
            elif c == "#" or self.t.startswith("//", self.i):
                j = self.t.find("\n", self.i); self.i = self.n if j < 0 else j + 1
            elif self.t.startswith("/*", self.i):
                j = self.t.find("*/", self.i + 2); self.i = self.n if j < 0 else j + 2
            else: break
    def peek(self): return self.t[self.i] if self.i < self.n else ""
    def valor(self):
        self.ws(); c = self.peek()
        if c == "{": return self.obj()
        if c == "[": return self.arr()
        if c in "\"'": return self.cadena()
        return self.desnudo()
    def obj(self):
        self.i += 1; d = {}
        while True:
            self.ws()
            if self.peek() == "}": self.i += 1; return d
            if self.i >= self.n: return d
            k = self.cadena() if self.peek() in "\"'" else self.clave()
            if not k: self.i += 1; continue
            self.ws()
            if self.peek() == ":": self.i += 1
            d[k] = self.valor()
    def arr(self):
        self.i += 1; a = []
        while True:
            self.ws()
            if self.peek() == "]": self.i += 1; return a
            if self.i >= self.n: return a
            a.append(self.valor())
    def cadena(self):
        q = self.t[self.i]; self.i += 1; buf = []
        while self.i < self.n:
            c = self.t[self.i]
            if c == "\\" and self.i + 1 < self.n:
                nx = self.t[self.i + 1]
                buf.append({"n": "\n", "t": "\t", "r": "\r"}.get(nx, nx)); self.i += 2; continue
            if c == q: self.i += 1; break
            buf.append(c); self.i += 1
        return "".join(buf)
    def clave(self):
        j = self.i
        while self.i < self.n and self.t[self.i] not in ": \t\r\n{},[]": self.i += 1
        return self.t[j:self.i]
    def desnudo(self):
        j = self.i
        while self.i < self.n and self.t[self.i] not in "\n,}]#": self.i += 1
        raw = self.t[j:self.i]
        if "//" in raw: raw = raw.split("//")[0]
        raw = raw.strip()
        if raw == "true": return True
        if raw == "false": return False
        if raw in ("null", "None"): return None
        try: return int(raw)
        except ValueError: pass
        try: return float(raw)
        except ValueError: pass
        return raw

def hjson_cargar(texto):
    p = _HJ(texto); p.ws()
    if p.peek() == "{": return p.obj()
    d = {}
    while p.i < p.n:
        p.ws()
        if p.i >= p.n: break
        if p.peek() == "}": p.i += 1; continue
        k = p.cadena() if p.peek() in "\"'" else p.clave()
        if not k: p.i += 1; continue
        p.ws()
        if p.peek() == ":": p.i += 1
        d[k] = p.valor()
    return d

# ============================================================ ENTIDADES
class Particula:
    def __init__(self, x, y, vx, vy, vida, color, r=3):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.vida = self.vida0 = vida
        self.color, self.r = color, r

class Flotante:
    def __init__(self, x, y, texto, color):
        self.x, self.y, self.texto, self.color, self.vida = x, y, texto, color, 1.0

class Bala:
    def __init__(self, x, y, ang, vel, dano, color, area=0, r=3):
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(ang) * vel, math.sin(ang) * vel
        self.dano, self.color, self.area, self.r, self.vida = dano, color, area, r, 1.4

class BalaE:
    def __init__(self, x, y, ang, vel, dano):
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(ang) * vel, math.sin(ang) * vel
        self.dano, self.vida = dano, 2.4

class Enemigo:
    def __init__(self, tipo, x, y, oleada, dif=1.0):
        c = ENEMIGO_TIPO[tipo]
        mult = 1 + 0.16 * (oleada - 1)
        self.tipo = tipo
        self.hp = self.hpmax = max(1, int(c["hp"] * mult * dif))
        self.vel = c["vel"] * (1 + 0.02 * (oleada - 1))
        self.dano = int(c["dano"] * (1 + 0.09 * (oleada - 1)) * dif)
        self.kamikaze = c.get("kamikaze", False); self.flash = 0.0
        self.perdido = False; self.d_ref = None; self.t_ref = 0.0
        self.radio, self.color = c["radio"], c["color"]
        self.aire = c.get("aire", False)
        self.comp = c.get("comp", "nucleo")
        self.rango, self.cad = c.get("rango", 0), c.get("cad", 0)
        self.x = self.px = x; self.y = self.py = y
        self.cd = self.cdj = self.cdd = 0.0
        self.fase = random.uniform(0, math.tau)
        self.stuck = 0.0; self.sin_ruta = 0
        self.camino = None; self.camino_dest = None; self.camino_cd = 0.0
        self.en_pared = False
        self.lento = 0.0; self.cura = c.get("cura", 0.0); self.asedio = c.get("asedio", 1.0)
        self.onda = c.get("onda", 0); self.t_onda = 4.0; self.vx = self.vy = 0.0
        self.heal_t = 0.0

class Edificio:
    def __init__(self, tipo, tx, ty):
        self.tipo, self.tx, self.ty = tipo, tx, ty
        self.x, self.y = tx * TILE + TILE / 2, ty * TILE + TILE / 2
        self.hp = self.hpmax = EDIFICIOS[tipo]["hp"]
        self.timer = self.prog = self.tprog = 0.0
        self.ang, self.giro = -math.pi / 2, 0.0
        self.falta = False; self.retro = 0.0
        self.cola = []
        self.almacen = None
        self.activo = True
        self.escudo = float(EDIFICIOS[tipo].get("domo", {}).get("escudo", 0))
        self.flash_esc = 0.0

class Unidad:
    def __init__(self, x, y):
        self.x = self.px = x; self.y = self.py = y
        self.hpmax = self.hp = 120
        self.cd = 0.0
        self.muerto, self.respawn = False, 0.0
        self.radio = 11; self.fase = 0.0; self.moviendo = False
        self.en_pared = False

class Aliado:
    def __init__(self, uid, linea, tier, x, y):
        s = stats_unidad(linea, tier)
        L = LINEAS[linea]
        self.uid, self.linea, self.tier = uid, linea, tier
        self.clase, self.aire = L["clase"], L["aire"]
        self.nombre, self.color = s["nombre"], s["color"]
        self.hp = self.hpmax = s["hp"]
        self.dano, self.cura, self.cad = s["dano"], s["cura"], s["cad"]
        self.rango, self.vel, self.radio = s["rango"], s["vel"], s["radio"]
        self.x = self.px = x; self.y = self.py = y
        self.cd = 0.0; self.ang = 0.0
        self.fase = random.uniform(0, math.tau)
        self.anchor = (x, y)
        self.orden = None
        self.heal_obj = None
        self.idx = uid
        self.stuck = 0.0
        self.camino = None; self.camino_dest = None; self.camino_cd = 0.0
        self.en_pared = False
        self.retira = False

# ============================================================ MAPA
def generar_mapa():
    mapa = [[0] * MAP_W for _ in range(MAP_H)]
    cx0, cy0 = MAP_W // 2, MAP_H // 2

    def pared(x, y):
        if 0 <= x < MAP_W and 0 <= y < MAP_H and math.hypot(x - cx0, y - cy0) > 9:
            mapa[y][x] = PARED
    for _ in range(16):
        x, y = random.randint(4, MAP_W - 5), random.randint(4, MAP_H - 5)
        ang = random.uniform(0, math.tau)
        for _ in range(random.randint(30, 80)):
            xi, yi = int(x), int(y)
            pared(xi, yi); pared(xi + 1, yi); pared(xi, yi + 1)
            ang += random.uniform(-0.5, 0.5)
            x = clamp(x + math.cos(ang) * 1.4, 2, MAP_W - 3)
            y = clamp(y + math.sin(ang) * 1.4, 2, MAP_H - 3)
    for _ in range(40):
        x, y = random.randint(2, MAP_W - 3), random.randint(2, MAP_H - 3)
        pared(x, y); pared(x + 1, y)
    for y in range(MAP_H):
        for x in range(MAP_W):
            if math.hypot(x - cx0, y - cy0) <= 8: mapa[y][x] = 0

    def veta(x, y, tam, val):
        for _ in range(tam):
            if 0 <= x < MAP_W and 0 <= y < MAP_H and mapa[y][x] != PARED:
                mapa[y][x] = val
            x += random.randint(-1, 1); y += random.randint(-1, 1)

    def sembrar(n, tam, val, rmin, rmax):
        for _ in range(n):
            for _intento in range(60):
                x = random.randint(1, MAP_W - 2); y = random.randint(1, MAP_H - 2)
                if rmin <= math.hypot(x - cx0, y - cy0) <= rmax:
                    veta(x, y, tam, val); break
    sembrar(4, 20, MINERAL_TILE["cobre"], 4, 10)
    sembrar(12, 14, MINERAL_TILE["cobre"], 8, 40)
    sembrar(4, 18, MINERAL_TILE["piedra"], 3, 9)
    sembrar(14, 16, MINERAL_TILE["piedra"], 6, 42)
    sembrar(13, 14, MINERAL_TILE["hierro"], 10, 40)
    sembrar(12, 13, MINERAL_TILE["carbon"], 12, 42)
    sembrar(10, 10, MINERAL_TILE["titanio"], 18, 44)
    sembrar(18, 8, ROCA, 6, 44)

    def carve(x0, y0, x1, y1):
        pasos = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(pasos + 1):
            x = int(x0 + (x1 - x0) * i / pasos); y = int(y0 + (y1 - y0) * i / pasos)
            for dx in (0, 1):
                for dy in (0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < MAP_W and 0 <= ny < MAP_H and mapa[ny][nx] == PARED:
                        mapa[ny][nx] = 0
    for ex, ey in ((0, cy0), (MAP_W - 1, cy0), (cx0, 0), (cx0, MAP_H - 1)):
        carve(cx0, cy0, ex, ey)
    visto = [[False] * MAP_W for _ in range(MAP_H)]
    pila = [(cx0, cy0)]; visto[cy0][cx0] = True
    while pila:
        x, y = pila.pop()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < MAP_W and 0 <= ny < MAP_H and not visto[ny][nx] and mapa[ny][nx] != PARED:
                visto[ny][nx] = True; pila.append((nx, ny))
    for y in range(MAP_H):
        for x in range(MAP_W):
            if mapa[y][x] in TILE_MINERAL and not visto[y][x]:
                carve(cx0, cy0, x, y)
    return mapa

def _cristal(surf, col, cx, cy, s):
    pts = [(cx, cy - s), (cx + s, cy), (cx, cy + s), (cx - s, cy)]
    pygame.draw.polygon(surf, col, pts)
    pygame.draw.polygon(surf, (20, 21, 26), pts, 1)
    pygame.draw.line(surf, tuple(min(255, c + 60) for c in col), (cx, cy - s + 1), (cx - s + 1, cy), 1)

def crear_terreno(mapa):
    s = pygame.Surface((MUNDO_W, MUNDO_H))
    s.fill((28, 29, 35))
    for y in range(MAP_H):
        for x in range(MAP_W):
            px, py = x * TILE, y * TILE
            h = (x * 31 + y * 17) % 97
            v = (x * 7 + y * 13) % 4
            r = pygame.Rect(px, py, TILE, TILE)
            t = mapa[y][x]
            if t == PARED:
                pygame.draw.rect(s, (54, 56, 66), r)
                pygame.draw.rect(s, (66, 69, 81), r.inflate(-6, -6))
                pygame.draw.line(s, (90, 94, 110), (px + 2, py + 2), (px + TILE - 3, py + 2), 2)
                pygame.draw.line(s, (90, 94, 110), (px + 2, py + 2), (px + 2, py + TILE - 3), 1)
                pygame.draw.line(s, (24, 25, 31), (px + 2, py + TILE - 2), (px + TILE - 2, py + TILE - 2), 2)
                pygame.draw.line(s, (24, 25, 31), (px + TILE - 2, py + 2), (px + TILE - 2, py + TILE - 2), 2)
                if h % 3 == 0:
                    pygame.draw.line(s, (40, 42, 50), (px + 8, py + 9), (px + 17, py + 20), 2)
                    pygame.draw.line(s, (40, 42, 50), (px + 17, py + 20), (px + 25, py + 16), 1)
                if h % 5 == 0:
                    pygame.draw.rect(s, (48, 50, 60), (px + 18, py + 18, 7, 7))
            else:
                pygame.draw.rect(s, (30 + v * 2, 31 + v * 2, 37 + v * 2), r)
                pygame.draw.rect(s, (23, 24, 29), r, 1)
                if h % 7 == 0:
                    pygame.draw.circle(s, (42, 44, 52), (px + 6 + h % 18, py + 8 + h % 14), 2)
                if h % 11 == 0:
                    pygame.draw.line(s, (26, 27, 33), (px + 4, py + 24), (px + 14, py + 27), 1)
                if t == ROCA:
                    for ox, oy, rr in ((12, 14, 7), (21, 19, 5)):
                        pygame.draw.circle(s, (58, 60, 68), (px + ox, py + oy), rr)
                        pygame.draw.circle(s, (24, 25, 31), (px + ox, py + oy), rr, 1)
                        pygame.draw.circle(s, (78, 81, 92), (px + ox - 2, py + oy - 2), max(1, rr - 4))
                elif t in TILE_MINERAL:
                    col = RES_INFO[TILE_MINERAL[t]]["color"]
                    pygame.draw.rect(s, (37, 38, 44), r.inflate(-6, -6), border_radius=3)
                    pygame.draw.rect(s, (25, 26, 31), r.inflate(-6, -6), 1, border_radius=3)
                    for ox, oy, ss in ((9, 10, 4), (21, 8, 3), (13, 21, 4), (23, 20, 3), (17, 14, 2)):
                        _cristal(s, col, px + ox, py + oy, ss)
    return s

def zonas_alcanzables(mapa, cx, cy):
    visto = [[False] * MAP_W for _ in range(MAP_H)]
    pila = [(cx, cy)]; visto[cy][cx] = True
    while pila:
        x, y = pila.pop()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < MAP_W and 0 <= ny < MAP_H and not visto[ny][nx] and mapa[ny][nx] != PARED:
                visto[ny][nx] = True; pila.append((nx, ny))
    return visto

def crear_minimapa(mapa):
    s = pygame.Surface((MAP_W * 2, MAP_H * 2))
    s.fill((25, 26, 31))
    for y in range(MAP_H):
        for x in range(MAP_W):
            t = mapa[y][x]
            if t == PARED:
                pygame.draw.rect(s, (74, 77, 90), (x * 2, y * 2, 2, 2))
            elif t in TILE_MINERAL:
                pygame.draw.rect(s, RES_INFO[TILE_MINERAL[t]]["color"], (x * 2, y * 2, 2, 2))
            elif t == ROCA:
                pygame.draw.rect(s, (44, 46, 52), (x * 2, y * 2, 2, 2))
    return s

NB8 = ((1, 0, 10), (-1, 0, 10), (0, 1, 10), (0, -1, 10),
       (1, 1, 14), (1, -1, 14), (-1, 1, 14), (-1, -1, 14))

def calcular_campo(mapa, edificios, tx0, ty0, costo_ed):
    tx0 = int(clamp(tx0, 0, MAP_W - 1)); ty0 = int(clamp(ty0, 0, MAP_H - 1))
    if mapa[ty0][tx0] == PARED:
        enc = None
        for rad in range(1, 7):
            for dy in range(-rad, rad + 1):
                for dx in range(-rad, rad + 1):
                    nx, ny = tx0 + dx, ty0 + dy
                    if 0 <= nx < MAP_W and 0 <= ny < MAP_H and mapa[ny][nx] != PARED:
                        enc = (nx, ny); break
                if enc: break
            if enc: break
        if not enc: return None
        tx0, ty0 = enc
    INF = float("inf")
    dist = [[INF] * MAP_W for _ in range(MAP_H)]
    dirs = [[None] * MAP_W for _ in range(MAP_H)]
    dist[ty0][tx0] = 0
    heap = [(0, tx0, ty0)]
    while heap:
        d, x, y = heapq.heappop(heap)
        if d > dist[y][x]: continue
        for dx, dy, c in NB8:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < MAP_W and 0 <= ny < MAP_H): continue
            if mapa[ny][nx] == PARED: continue
            if dx and dy and (mapa[y][nx] == PARED or mapa[ny][x] == PARED): continue
            nd = d + c
            ed = edificios.get((nx, ny))
            if ed: nd += costo_ed(ed)
            if nd < dist[ny][nx]:
                dist[ny][nx] = nd
                dirs[ny][nx] = (x - nx, y - ny)
                heapq.heappush(heap, (nd, nx, ny))
    return dirs

# ============================================================ SONIDO
SND = {}
def init_sonidos():
    if pygame.mixer.get_init() is None: return
    def beep(freq, dur, vol, forma):
        try:
            import array
            sr = 22050; n = int(sr * dur); buf = array.array("h")
            for i in range(n):
                t = i / sr; env = 1 - i / n
                if forma == "sq":
                    v = 1.0 if math.sin(math.tau * freq * t) >= 0 else -1.0
                elif forma == "noise":
                    v = random.uniform(-1, 1)
                else:
                    v = math.sin(math.tau * freq * t)
                buf.append(int(v * env * vol * 32767))
            return pygame.mixer.Sound(buffer=buf.tobytes())
        except Exception:
            return None
    for k, args in {"disparo": (740, .06, .05, "sq"), "minar": (520, .05, .06, "sq"),
                    "construir": (330, .12, .12, "sen"), "vender": (220, .12, .12, "sen"),
                    "boom": (100, .30, .15, "noise"), "oleada": (160, .55, .18, "sen"),
                    "ok": (660, .16, .12, "sen"), "error": (140, .15, .10, "sq"),
                    "unidad": (440, .18, .11, "sen"), "mejora": (880, .25, .12, "sen"),
                    "mando": (560, .08, .08, "sen")}.items():
        SND[k] = beep(*args)

def tocar(nombre):
    if not STATS.get("sonido", True) or MODO_DEMO[0]: return
    s = SND.get(nombre)
    if s:
        try:
            s.set_volume(clamp(float(STATS.get("volumen", 0.8)), 0.0, 1.0)); s.play()
        except Exception: pass

# ============================================================ MODS / DATOS
def _dir_base():
    """Carpeta donde viven los datos del juego: la del .exe si está compilado (NO la carpeta
    temporal de PyInstaller), o la del script. Si no se puede escribir ahí, usa ~/NovaCore."""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(os.path.abspath(sys.executable))
    elif "__compiled__" in globals():
        base = os.path.dirname(os.path.abspath(sys.argv[0]))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    try:
        prueba = os.path.join(base, ".nc_escritura")
        with open(prueba, "w") as f: f.write("ok")
        os.remove(prueba)
        return base
    except Exception:
        alt = os.path.join(os.path.expanduser("~"), "NovaCore")
        try: os.makedirs(alt, exist_ok=True)
        except Exception: pass
        return alt

BASE_DIR = _dir_base()
MODS_DIR = os.path.join(BASE_DIR, "mods")
RUTA_PARTIDA = os.path.join(BASE_DIR, "novacore_partida.json")
RUTA_DATOS = os.path.join(BASE_DIR, "novacore_datos.json")

def cargar_stats():
    try:
        with open(RUTA_DATOS, "r", encoding="utf-8") as f:
            d = json.load(f)
        for k in STATS:
            if k in d and type(d[k]) == type(STATS[k]): STATS[k] = d[k]
    except Exception:
        pass
    STATS["dificultad"] = int(clamp(STATS["dificultad"], 0, len(DIFICULTADES) - 1))

def guardar_stats():
    try:
        with open(RUTA_DATOS, "w", encoding="utf-8") as f:
            json.dump(STATS, f, indent=2)
    except Exception:
        pass

API_DOC = """NOVA CORE — API DE MODS (v2.4)
================================
Los mods son carpetas en mods/<tu_mod>/ con info.hjson, mod.py y
settings.json. mod.py define funciones-hook; el juego las llama con
un objeto `api`. Todo es Python real: ten cuidado (no hay sandbox).

HOOKS (todos opcionales):
  al_cargar(api)            al cargar/recargar el mod
  al_iniciar(api)           al empezar cada partida (o reiniciar)
  por_tick(api, dt)         cada frame de simulación (dt en segundos)
  al_oleada(api, n)         cuando se lanza la oleada n
  al_construir(api, tipo, tx, ty)   edificio colocado por el jugador
  al_destruir(api, tipo, tx, ty)    edificio destruido o vendido
  al_muerte(api, tipo, x, y)        enemigo abatido
  al_fin(api, victoria)     fin de partida (True/False)

MÉTODOS DE api:
  api.version               str, versión del juego
  api.juego                 instancia de Juego (acceso total, úsalo con cuidado)
  api.ajustes               dict con tu settings.json (mutable)
  api.guardar_ajustes()     persiste api.ajustes a settings.json
  api.log(txt)              escribe en la pestaña Registro (TAB)
  api.mensaje(txt, color=(r,g,b))   mensaje en el HUD del jugador
  api.tiempo() -> float     segundos de partida
  api.oleada() -> int       oleada actual (0 antes de la primera)
  api.recursos() -> dict    copia del almacén del núcleo
  api.dar(res, n)           añade n unidades del recurso res
  api.quitar(res, n) -> bool  resta si hay suficiente; True si lo hizo
  api.nucleo_hp() / api.nucleo_hpmax() -> int
  api.curar_nucleo(n) / api.danar_nucleo(n)
  api.unidad() -> Unidad    tu avatar (.x .y .hp .hpmax .muerto)
  api.edificios() -> list   dicts {tipo,tx,ty,x,y,hp,hpmax}
  api.enemigos() -> list    dicts {tipo,x,y,hp,hpmax,aire}
  api.aliados() -> list     dicts {uid,linea,tier,nombre,x,y,hp,hpmax}
  api.spawn_enemigo(tipo, x=None, y=None)
  api.crear_unidad(linea, tier=1, x=None, y=None) -> bool
  api.chispas(x, y, color=(255,200,120), n=8)
  api.explosion(x, y, radio=40, dano=0)

DATOS MUTABLES (api.datos) — cámbialos en al_cargar:
  api.datos["EDIFICIOS"]     edificios. Esquema por claves:
      nombre, cat("rec"/"ind"/"def"/"uni"), costo{res:n}, hp, desc, req(id de tech)
      "vel"+"cap" -> taladro · "entrada"+"salida"(res,n)+"tproc" -> máquina
      "municion"+"dano"+"cadencia"+"rango" (+"area","doble","arco") -> torreta
      "lineas"[ids] -> puesto · "tier"n -> reconstructor
      "reparar"{radio,hps} -> reparador
      Las máquinas MK-II y de nivel 3 usan el MISMO esquema "entrada/salida":
      basta cambiar cantidades y tproc. Añade entradas nuevas libremente.
  api.datos["TECNOLOGIAS"]   ÁRBOL: lista de nodos
      {id, nombre, costo, desc, reqs:[ids padre], col:nivel, fila:posición}
      reqs=[] -> raíz (disponible al inicio). Un nodo solo puede
      investigarse si TODOS sus padres están hechos. col/fila opcionales
      (si faltan, el juego calcula profundidad y fila automáticamente).
      Puedes AÑADIR nodos nuevos y colgarlos de cualquier rama.
  api.datos["LINEAS"], ["ENEMIGO_TIPO"], ["RES_INFO"],
  api.datos["TIER_HP"], ["TIER_DMG"], ["TIER_VEL"], ["TIER_RAD_G"],
  api.datos["TIER_RAD_A"], ["TIER_COL"], ["MEJORA_MULT"], ["MEJORA_EXTRA"]
  api.datos["CONST"]         {TILE, MAP_W, MAP_H, MAX_OLEADAS, TIEMPO_OLEADA}

IDs de tecnología con efecto especial en el jugador/núcleo:
  nucleo2 (+600 núcleo), blindaje (+60 HP jugador), mejora_disparo (daño 24),
  mejora_disparo2 (daño 48), minado2 (minado x2), propulsores (vel x1.25).

EJEMPLO (mod.py) — añadir una rama nueva al árbol:
  def al_cargar(api):
      api.datos["TECNOLOGIAS"].append({
          "id": "mi_tech", "nombre": "Sobrecarga", "reqs": ["nucleonita"],
          "col": 6, "fila": 3, "costo": {"nucleonita": 20},
          "desc": "Desbloquea la Torreta Omega."})
      api.datos["EDIFICIOS"]["omega"] = {
          "nombre": "Torreta Omega", "cat": "def", "req": "mi_tech",
          "costo": {"nucleonita": 30}, "hp": 400, "municion": "nucleonita",
          "dano": 300, "cadencia": 3.0, "rango": 400, "area": 120,
          "desc": "El apocalipsis portátil."}

GESTIÓN: TAB -> pestaña Mods (activar, recargar, editar settings),
pestaña API (este texto, botón Copiar), pestaña Registro (logs).
Estado en mods/_estado.json. Un hook que falle marca el mod en rojo
y lo pausa hasta recargarlo.
"""

MOD_INFO_MD = """# MOD-INFO — Guía de mods para NOVA CORE

## 1. Estructura
Cada mod es una carpeta dentro de `mods/`:
mods/
MOD-INFO.md <- esta guía
_estado.json <- mods activados (lo gestiona el juego)
ejemplo/
info.hjson <- metadatos (obligatorio)
mod.py <- código (obligatorio)
settings.json <- ajustes editables desde TAB (opcional)
icon.svg / icon.png<- icono decorativo (opcional)

## 2. info.hjson
HJSON tolerante: comillas y comas opcionales, comentarios `//`, `#`,
`/* */`. Campos: id, name, version, author, description, entry.

## 3. Ciclo de vida
1. El juego escanea `mods/` al arrancar y lee cada `info.hjson`.
2. Si el mod está activado, importa `mod.py` y llama `al_cargar(api)`.
3. Durante la partida se llaman el resto de hooks (ver API abajo).
4. Con TAB puedes activar/desactivar, recargar en caliente y editar
   `settings.json` sin salir del juego.

## 4. El árbol tecnológico
Desde v2.3 las tecnologías tienen `reqs` (lista de padres), `col`
(nivel) y `fila`. Un nodo solo se investiga si todos sus padres están
hechos. Los mods pueden añadir nodos y edificios colgados de cualquier
rama (ver ejemplo en la API).

## 5. Seguridad
Los mods ejecutan Python REAL con acceso total (`api.juego`). No hay
sandbox: instala solo mods de confianza. Un hook que falle desactiva
el mod hasta recargarlo; el error aparece en Registro.

## 6. Consejos
- Cambios de datos en `al_cargar` (antes de la partida).
- `por_tick` corre 60 veces/segundo: manténlo ligero.
- El juego NO tiene editor de mods: edita los archivos con tu editor.

## 7. """ + API_DOC

EJ_INFO = """{
  // Mod de ejemplo para NOVA CORE — no hace nada.
  id: ejemplo
  name: Mod de Ejemplo
  version: 1.0.0
  author: TuNombre
  description: Plantilla vacía con todos los hooks listos para editar.
  entry: mod.py
}
"""
EJ_MOD = '''# -*- coding: utf-8 -*-
"""Mod de ejemplo — no hace nada. Todos los hooks están listos para editar."""

def al_cargar(api):
    if api.ajustes.get("activar_log", False):
        api.log("Mod de ejemplo cargado. Versión del juego: " + api.version)
    # api.datos["EDIFICIOS"]["torreta1"]["dano"] = 20

def al_iniciar(api):
    pass

def por_tick(api, dt):
    pass

def al_oleada(api, n):
    pass

def al_construir(api, tipo, tx, ty):
    pass

def al_destruir(api, tipo, tx, ty):
    pass

def al_muerte(api, tipo, x, y):
    pass

def al_fin(api, victoria):
    pass
'''
EJ_SETTINGS = '{\n  "activar_log": false,\n  "multiplicador_ejemplo": 1.0,\n  "nota": "edita estos valores con TAB"\n}\n'
EJ_ICON = '''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">
<rect width="64" height="64" rx="6" fill="#101116"/>
<polygon points="32,8 54,20 54,44 32,56 10,44 10,20" fill="none" stroke="#ffba5c" stroke-width="3"/>
<circle cx="32" cy="32" r="7" fill="#ffba5c"/></svg>
'''

class Mod:
    def __init__(self, carpeta, info):
        self.carpeta = carpeta
        self.id = str(info.get("id", os.path.basename(carpeta)))
        self.nombre = str(info.get("name", self.id))
        self.version = str(info.get("version", "?"))
        self.autor = str(info.get("author", "?"))
        self.desc = str(info.get("description", ""))
        self.entry = str(info.get("entry", "mod.py"))
        self.habilitado = True
        self.modulo = None
        self.api = None
        self.error = None
        self.ajustes = {}
        self.ruta_ajustes = os.path.join(carpeta, "settings.json")
        try:
            with open(self.ruta_ajustes, "r", encoding="utf-8") as f:
                self.ajustes = json.load(f)
        except Exception:
            self.ajustes = {}

class Api:
    def __init__(self, juego, mod):
        self.juego = juego
        self._mod = mod
        self.ajustes = mod.ajustes
        self.version = VERSION
        self.datos = {"EDIFICIOS": EDIFICIOS, "LINEAS": LINEAS,
                      "ENEMIGO_TIPO": ENEMIGO_TIPO, "TECNOLOGIAS": TECNOLOGIAS,
                      "RES_INFO": RES_INFO, "TIER_HP": TIER_HP, "TIER_DMG": TIER_DMG,
                      "TIER_VEL": TIER_VEL, "TIER_RAD_G": TIER_RAD_G,
                      "TIER_RAD_A": TIER_RAD_A, "TIER_COL": TIER_COL,
                      "MEJORA_MULT": MEJORA_MULT, "MEJORA_EXTRA": MEJORA_EXTRA,
                      "CONST": {"TILE": TILE, "MAP_W": MAP_W, "MAP_H": MAP_H,
                                "MAX_OLEADAS": MAX_OLEADAS, "TIEMPO_OLEADA": TIEMPO_OLEADA}}
    def guardar_ajustes(self): GESTOR.guardar_ajustes(self._mod)
    def log(self, t): self.juego.dev_log("[%s] %s" % (self._mod.id, t), (150, 200, 255))
    def mensaje(self, t, color=(225, 230, 240)): self.juego.mensaje(t, color)
    def tiempo(self): return self.juego.tiempo
    def oleada(self): return self.juego.oleada
    def recursos(self): return dict(self.juego.nucleo)
    def dar(self, res, n):
        if res in self.juego.nucleo: self.juego.nucleo[res] += int(n)
    def quitar(self, res, n):
        if self.juego.nucleo.get(res, 0) >= n:
            self.juego.nucleo[res] -= int(n); return True
        return False
    def nucleo_hp(self): return self.juego.nucleo_hp
    def nucleo_hpmax(self): return self.juego.nucleo_hpmax
    def curar_nucleo(self, n):
        self.juego.nucleo_hp = min(self.juego.nucleo_hpmax, self.juego.nucleo_hp + int(n))
    def danar_nucleo(self, n): self.juego.nucleo_hp -= int(n)
    def unidad(self): return self.juego.unidad
    def edificios(self):
        return [{"tipo": e.tipo, "tx": e.tx, "ty": e.ty, "x": e.x, "y": e.y,
                 "hp": e.hp, "hpmax": e.hpmax} for e in self.juego.edificios.values()]
    def enemigos(self):
        return [{"tipo": e.tipo, "x": e.x, "y": e.y, "hp": e.hp,
                 "hpmax": e.hpmax, "aire": e.aire} for e in self.juego.enemigos]
    def aliados(self):
        return [{"uid": u.uid, "linea": u.linea, "tier": u.tier, "nombre": u.nombre,
                 "x": u.x, "y": u.y, "hp": u.hp, "hpmax": u.hpmax} for u in self.juego.aliados]
    def spawn_enemigo(self, tipo, x=None, y=None):
        if tipo in ENEMIGO_TIPO: self.juego.spawnear(tipo, x, y)
    def crear_unidad(self, linea, tier=1, x=None, y=None):
        if linea not in LINEAS: return False
        tier = int(clamp(tier, 1, 5))
        if x is None: x = self.juego.nucleo_x + random.uniform(-60, 60)
        if y is None: y = self.juego.nucleo_y + random.uniform(-60, 60)
        return self.juego.crear_unidad(linea, tier, x, y) is not None
    def chispas(self, x, y, color=(255, 200, 120), n=8): self.juego.chispas(x, y, color, n)
    def explosion(self, x, y, radio=40, dano=0): self.juego.explosion(x, y, radio, dano)

GESTOR = None
def mod_ev(nombre, *args):
    if MODO_DEMO[0]: return
    if GESTOR is not None: GESTOR.evento(nombre, *args)

class GestorMods:
    def __init__(self, juego):
        self.juego = juego
        self.mods = []
        self.cargar_todo()

    def crear_archivos(self):
        os.makedirs(MODS_DIR, exist_ok=True)
        ej = os.path.join(MODS_DIR, "ejemplo")
        os.makedirs(ej, exist_ok=True)
        for nom, cont in (("info.hjson", EJ_INFO), ("mod.py", EJ_MOD),
                          ("settings.json", EJ_SETTINGS), ("icon.svg", EJ_ICON)):
            ruta = os.path.join(ej, nom)
            if not os.path.exists(ruta):
                with open(ruta, "w", encoding="utf-8") as f: f.write(cont)
        ruta = os.path.join(MODS_DIR, "MOD-INFO.md")
        if not os.path.exists(ruta):
            with open(ruta, "w", encoding="utf-8") as f: f.write(MOD_INFO_MD)
        self.ruta_estado = os.path.join(MODS_DIR, "_estado.json")

    def cargar_todo(self):
        self.crear_archivos()
        estado = {}
        try:
            with open(self.ruta_estado, "r", encoding="utf-8") as f: estado = json.load(f)
        except Exception: pass
        self.mods = []
        for nom in sorted(os.listdir(MODS_DIR)):
            carp = os.path.join(MODS_DIR, nom)
            info_path = os.path.join(carp, "info.hjson")
            if not os.path.isdir(carp) or not os.path.isfile(info_path): continue
            try:
                with open(info_path, "r", encoding="utf-8") as f:
                    info = hjson_cargar(f.read())
                m = Mod(carp, info)
                m.habilitado = bool(estado.get(m.id, True))
                self.mods.append(m)
                if m.habilitado: self.cargar_modulo(m)
            except Exception:
                self.juego.dev_log("Error leyendo mod '%s': %s" % (nom, traceback.format_exc(limit=1)),
                                   (255, 110, 95))
        self.juego.dev_log("Mods: %d detectados, %d activos" %
                           (len(self.mods), sum(1 for m in self.mods if m.habilitado)), (140, 220, 160))

    def cargar_modulo(self, m):
        ruta = os.path.join(m.carpeta, m.entry)
        if not os.path.isfile(ruta):
            m.error = "Falta el archivo de entrada: " + m.entry; return
        try:
            nom = "novamod_" + m.id
            sys.modules.pop(nom, None)
            spec = importlib.util.spec_from_file_location(nom, ruta)
            mod = importlib.util.module_from_spec(spec)
            sys.modules[nom] = mod
            spec.loader.exec_module(mod)
            m.modulo = mod; m.error = None
            m.api = Api(self.juego, m)
            fn = getattr(mod, "al_cargar", None)
            if callable(fn): fn(m.api)
            self.juego.dev_log("Mod cargado: %s v%s" % (m.nombre, m.version), (140, 220, 160))
        except Exception:
            m.error = traceback.format_exc(limit=3)
            m.modulo = None
            self.juego.dev_log("ERROR en mod %s:\n%s" % (m.id, m.error), (255, 110, 95))

    def evento(self, nombre, *args):
        for m in self.mods:
            if not (m.habilitado and m.modulo and not m.error): continue
            fn = getattr(m.modulo, nombre, None)
            if not callable(fn): continue
            try:
                fn(m.api, *args)
            except Exception:
                m.error = traceback.format_exc(limit=3)
                self.juego.dev_log("ERROR en %s.%s:\n%s" % (m.id, nombre, m.error), (255, 110, 95))

    def toggle(self, m):
        m.habilitado = not m.habilitado
        if m.habilitado: self.cargar_modulo(m)
        else: m.modulo = None; m.error = None
        self.guardar_estado()

    def recargar(self, m):
        if m.habilitado: self.cargar_modulo(m)

    def guardar_estado(self):
        try:
            with open(self.ruta_estado, "w", encoding="utf-8") as f:
                json.dump({m.id: m.habilitado for m in self.mods}, f, indent=2)
        except Exception: pass

    def guardar_ajustes(self, m):
        try:
            with open(m.ruta_ajustes, "w", encoding="utf-8") as f:
                json.dump(m.ajustes, f, indent=2, ensure_ascii=False)
        except Exception:
            self.juego.dev_log("No se pudo guardar settings.json de " + m.id, (255, 110, 95))

# ============================================================ OBJETIVOS
def _cuenta(j, pred):
    return sum(1 for e in j.edificios.values() if pred(EDIFICIOS[e.tipo]))

def _produce(res):
    return lambda j: _cuenta(j, lambda c: c.get("salida", ("", 0))[0] == res)

OBJETIVOS = [
    {"txt": "Mina 10 minerales a mano (mantén E)", "meta": 10,
     "prog": lambda j: j.minado_manual, "rec": {"cobre": 30}},
    {"txt": "Construye 3 taladros sobre una veta (B)", "meta": 3,
     "prog": lambda j: _cuenta(j, lambda c: "vel" in c), "rec": {"cobre": 40, "piedra": 20}},
    {"txt": "Construye una torreta (B, categoría 3)", "meta": 1,
     "prog": lambda j: _cuenta(j, lambda c: "municion" in c), "rec": {"cobre": 40}},
    {"txt": "Investiga Metalurgia (I, raíz del árbol)", "meta": 1,
     "prog": lambda j: 1 if "metalurgia" in j.tecnologias else 0, "rec": {"cobre": 50, "piedra": 30}},
    {"txt": "Construye una Fundidora (B, categoría 2)", "meta": 1,
     "prog": lambda j: _cuenta(j, lambda c: "entrada" in c), "rec": {"hierro": 30, "carbon": 20}},
    {"txt": "Sobrevive a la oleada 2", "meta": 2,
     "prog": lambda j: j.oleada - (1 if j.oleada_activa else 0), "rec": {"hierro": 40}},
    {"txt": "Fabrica 2 unidades (Puesto Terrestre)", "meta": 2,
     "prog": lambda j: j.unidades_creadas, "rec": {"cobre": 80, "hierro": 40}},
    {"txt": "Instala un Reparador junto a tus torretas", "meta": 1,
     "prog": lambda j: _cuenta(j, lambda c: "reparar" in c), "rec": {"hierro": 40, "silicio": 10}},
    {"txt": "Mejora una unidad a T2 (Reconstructor)", "meta": 2,
     "prog": lambda j: j.max_tier, "rec": {"acero": 20, "silicio": 20}},
    {"txt": "Investiga 10 nodos del árbol", "meta": 10,
     "prog": lambda j: len(j.tecnologias), "rec": {"silicio": 25, "grafito": 25}},
    {"txt": "Construye una Plastiforja (rama Plastanio)", "meta": 1,
     "prog": _produce("plastanio"), "rec": {"titanio": 30, "grafito": 20}},
    {"txt": "Sintetiza Nucleonita (Sintetizador Nova)", "meta": 1,
     "prog": _produce("nucleonita"), "rec": {"aleacion": 15, "fase": 10}},
    {"txt": "Derrota a un jefe", "meta": 1,
     "prog": lambda j: j.jefes_muertos, "rec": {"titanio": 25, "aleacion": 8}},
    {"txt": "Mejora una unidad a T5 (titán)", "meta": 5,
     "prog": lambda j: j.max_tier, "rec": {"nucleonita": 5, "aleacion": 20}},
    {"txt": "Sobrevive a las %d oleadas" % MAX_OLEADAS, "meta": MAX_OLEADAS,
     "prog": lambda j: j.oleada - (1 if j.oleada_activa else 0), "rec": {}},
]

TIPS = [
    "Mantén E junto a una veta para minar a mano: es tu primer ingreso de cobre y piedra.",
    "Coloca taladros sobre vetas; los de plasma extraen 4 veces más rápido.",
    "Las torretas gastan munición del núcleo: sin su recurso, dejan de disparar.",
    "Un Reparador junto a tus torretas y muros los mantiene en pie... y también cura a tus tropas.",
    "Pulsa T para acelerar el tiempo (x2, x3) mientras esperas la siguiente oleada.",
    "Pulsa N para llamar la oleada antes y llevarte un bono de recursos.",
    "Tus tropas tienen posturas (V): defensa, escolta y ofensiva.",
    "Los enemigos evitan las zonas muy batidas por torretas: cierra bien sus caminos con muros.",
    "Los Sanadores enemigos curan a su grupo: elimínalos primero.",
    "Mantén Shift para el modo mando: arrastra para seleccionar y haz clic para dar órdenes.",
    "En el árbol tecnológico (I) solo se pueden investigar las ramas ya abiertas.",
    "El juego se guarda solo entre oleadas: puedes continuar desde el menú principal.",
    "Clic derecho sobre una estructura la vende y recuperas la mitad de su coste.",
    "Una Torreta Cryo cerca de los muros frena a los enemigos mientras el resto dispara.",
    "Los Bombarderos aéreos buscan tu economía: protege taladros y fábricas con torretas.",
]

NOVEDADES = [
    "Menú principal: Campaña, Infinito y Sandbox",
    "Interfaz adaptable: se ve completa en cualquier ventana",
    "IA nueva para enemigos, torretas y tropas",
    "Torretas Cryo e Ignis, Domo Escudo, Artillería",
    "Sanador, Ariete, Bombardero y el jefe Titán",
    "Eventos de oleada, guardado y logros",
]

HELP_PAGES = [
    ("LO BÁSICO", [
        "OBJETIVO: protege tu núcleo y sobrevive a las oleadas de enemigos.",
        "WASD mueve tu unidad · el ratón apunta · clic izquierdo dispara.",
        "Mantén E junto a una veta de mineral para minarla a mano.",
        "Rueda del ratón: zoom. M: minimapa. P o Esc: pausa. F11: pantalla completa.",
        "T cambia la velocidad del juego (x1, x2, x3) y N llama la siguiente oleada.",
        "Sigue los OBJETIVOS de la esquina izquierda: te enseñan el juego y dan recursos.",
    ]),
    ("CONSTRUIR Y PRODUCIR", [
        "B abre el modo construcción. 1-4 cambian de categoría; Q/E eligen el bloque.",
        "Los taladros van SOBRE un mineral y mandan lo que extraen directo al núcleo.",
        "Las máquinas (fundidora, forja...) transforman recursos del núcleo en otros mejores.",
        "Las torretas consumen munición del núcleo: vigila que no se acabe.",
        "Clic derecho vende una estructura (recuperas la mitad). F copia el bloque bajo el ratón.",
        "G muestra la cuadrícula. Los Reparadores y el Domo Escudo mantienen la defensa viva.",
    ]),
    ("TROPAS Y COMBATE", [
        "Los Puestos fabrican unidades; los Reconstructores las mejoran hasta T5.",
        "V cambia la postura de las tropas: DEFENSA (guardan la base), ESCOLTA (te siguen)",
        "y OFENSIVA (salen a cazar enemigos). Las heridas se retiran a curarse solas.",
        "Mantén Shift para el modo mando: arrastra para elegir unidades y haz clic para ordenar.",
        "Clic sobre un enemigo da orden de ATACAR; clic en el suelo, de MOVERSE. C libera.",
        "Prioriza a los Sanadores y a los Kamikazes: son los que más daño evitable hacen.",
    ]),
    ("ÁRBOL TECNOLÓGICO Y CONSEJOS", [
        "I abre el árbol: solo las 4 raíces están abiertas, cada nodo abre sus ramas.",
        "Plastanio -> Fase -> Nucleonita es la cadena de materiales avanzados.",
        "Los enemigos esquivan las zonas muy batidas: cierra caminos con muros y torretas.",
        "Los eventos de oleada (enjambre, asalto aéreo, meteoros...) se avisan en el banner.",
        "El juego se guarda entre oleadas; F5 guarda al instante. TAB abre el gestor de mods.",
        "Modo Infinito: sin final. Modo Sandbox: recursos infinitos para probar ideas.",
    ]),
]

LOGROS = [
    ("primera", "Primera baja", "Destruye a tu primer enemigo", lambda j: j.muertes >= 1),
    ("minero", "Minero", "Mina 50 minerales a mano", lambda j: j.minado_manual >= 50),
    ("arquitecto", "Arquitecto", "Construye 40 estructuras", lambda j: j.construidos >= 40),
    ("investigador", "Investigador", "Investiga 20 nodos del árbol", lambda j: len(j.tecnologias) >= 20),
    ("erudito", "Erudito", "Completa todo el árbol tecnológico",
     lambda j: len(j.tecnologias) >= len(TECNOLOGIAS)),
    ("general", "General", "Ten 15 unidades a la vez", lambda j: len(j.aliados) >= 15),
    ("titan", "Titán", "Mejora una unidad a T5", lambda j: j.max_tier >= 5),
    ("jefe", "Cazajefes", "Derrota a un jefe", lambda j: j.jefes_muertos >= 1),
    ("resistencia", "Resistencia", "Supera la oleada 5", lambda j: j.oleada_superada() >= 5),
    ("fusion", "Fusión", "Sintetiza nucleonita", lambda j: j.nucleo.get("nucleonita", 0) >= 1),
    ("victoria", "Superviviente", "Gana la campaña", None),
    ("dificil", "Imparable", "Gana la campaña en Difícil", None),
    ("infinito", "Sin límites", "Supera la oleada 15 en el modo Infinito",
     lambda j: j.modo == 1 and j.oleada_superada() >= 15),
    ("aniquilador", "Aniquilador", "500 bajas en total", lambda j: STATS.get("muertes_total", 0) >= 500),
]
MOTA_COL = [(60, 44, 26), (110, 80, 44), (170, 120, 60)]

# ============================================================ JUEGO
class Juego:
    def __init__(self):
        self.dificultad = int(STATS.get("dificultad", 1))
        self.modo = int(clamp(STATS.get("modo", 0), 0, 2))
        self.vista_cache = {}
        self.zoom = self.zoom_obj = 1.0
        self.zmin = ZOOM_MIN
        self.win_size = (0, 0)
        self.pantalla_completa = bool(STATS.get("pantalla_completa", False))
        self.tam_ventana_prev = (BASE_W, BASE_H)
        self.mm_fondo = None; self.mm_logo = None; self.mm_hits = []
        self.save_info = None
        self.mm = {"pant": "principal", "sel": 0, "anim": {}, "rects": {}, "tip_i": 0, "tip_t": 0.0,
                   "modo": self.modo, "dif": self.dificultad, "semilla": 0, "edit": False,
                   "buf": "", "pag": 0, "conf": None, "t": 0.0, "mp": (0, 0), "motas": []}
        ventana = pygame.display.get_surface()
        self.on_resize(*ventana.get_size())
        self.reiniciar(estado="menu")

    # ------------------------------------------------ ventana / resolución adaptable
    def layout(self):
        A, L = ANCHO, ALTO
        self.rect_oleada = pygame.Rect(10, 10, 236, 96)
        self.rect_res = pygame.Rect(A // 2 - 390, 8, 780, 46)
        self.rect_mini = pygame.Rect(A - 216, 10, 206, 242)
        self.rect_hotbar = pygame.Rect(A // 2 - 330, L - 130, 660, 120)
        self.rect_sel = pygame.Rect(10, L - 96, 252, 86)
        self.rect_menu = pygame.Rect(A // 2 - 240, L // 2 - 185, 480, 370)
        self.rect_inv = pygame.Rect(20, 36, A - 40, L - 64)
        self.rect_dev = pygame.Rect(A // 2 - 490, max(8, (L - 624) // 2), 980, 624)
        self.rect_obj = pygame.Rect(10, 116, 300, 78)
        self.rect_vel = pygame.Rect(self.rect_oleada.right - 74, self.rect_oleada.y + 8, 64, 22)
        self.rect_ya = pygame.Rect(self.rect_oleada.x + 8, self.rect_oleada.y + 28,
                                   self.rect_oleada.w - 16, 22)
        self.rect_tropas = pygame.Rect(10, L - 124, 252, 24)

    def on_resize(self, w, h):
        """Se llama al arrancar y cada vez que cambia el tamaño real de la ventana."""
        global ANCHO, ALTO, ESC_X, ESC_Y
        lw, lh = calcular_logico(w, h)
        ANCHO, ALTO = lw, lh
        ESC_X, ESC_Y = w / lw, h / lh
        self.win_size = (w, h)
        self.lienzo = pygame.Surface((lw, lh))
        try: self.lienzo = self.lienzo.convert()
        except Exception: pass
        self.pant = self.lienzo
        self.layout()
        self.vineta = crear_vineta((6, 8, 14), 150)
        self.vineta_roja = crear_vineta((255, 40, 30), 190)
        self.vista_cache.clear(); self.mm_fondo = None; self.mm_logo = None
        self.zmin = max(ZOOM_MIN, ANCHO / MUNDO_W + 0.002, ALTO / MUNDO_H + 0.002)
        self.zoom_obj = clamp(self.zoom_obj, self.zmin, ZOOM_MAX)
        self.zoom = clamp(self.zoom, self.zmin, ZOOM_MAX)
        self.vw, self.vh = int(ANCHO / self.zoom), int(ALTO / self.zoom)

    def presentar(self):
        """Copia el lienzo lógico a la ventana real (con escalado suave si compensa)."""
        v = pygame.display.get_surface()
        if v is None: return
        if v.get_size() == self.lienzo.get_size():
            v.blit(self.lienzo, (0, 0)); return
        try:
            if STATS.get("suave", True) and v.get_width() * v.get_height() <= 2700000:
                pygame.transform.smoothscale(self.lienzo, v.get_size(), v)
            else:
                pygame.transform.scale(self.lienzo, v.get_size(), v)
        except Exception:
            pygame.transform.scale(self.lienzo, v.get_size(), v)

    def alternar_pantalla_completa(self):
        try:
            if self.pantalla_completa:
                pygame.display.set_mode(self.tam_ventana_prev, pygame.RESIZABLE)
            else:
                self.tam_ventana_prev = pygame.display.get_surface().get_size()
                pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            self.pantalla_completa = not self.pantalla_completa
            STATS["pantalla_completa"] = self.pantalla_completa; guardar_stats()
        except Exception:
            pass

    # ------------------------------------------------ estado
    def reiniciar(self, semilla=None, estado="intro", regenerar=True):
        MODO_DEMO[0] = (estado == "menu")
        self.max_ol = MAX_OLEADAS if self.modo == 0 else 0
        self.sandbox = (self.modo == 2)
        if regenerar or getattr(self, "mapa", None) is None:
            if not semilla: semilla = random.randrange(1, 1000000)
            self.semilla = int(semilla)
            random.seed(self.semilla)
            self.mapa = generar_mapa()
            random.seed()
            self.terreno = crear_terreno(self.mapa)
            self.mini_base = crear_minimapa(self.mapa)
            self.alc = zonas_alcanzables(self.mapa, MAP_W // 2, MAP_H // 2)
            self.zona_spawn = [(x, y) for y in range(MAP_H) for x in range(MAP_W)
                               if self.alc[y][x] and min(x, y, MAP_W - 1 - x, MAP_H - 1 - y) <= 6]
            if len(self.zona_spawn) < 8:
                self.zona_spawn = [(x, y) for y in range(MAP_H) for x in range(MAP_W)
                                   if self.alc[y][x] and math.hypot(x - MAP_W // 2, y - MAP_H // 2) > 30]
        self.txc, self.tyc = MAP_W // 2, MAP_H // 2
        self.nucleo_x = self.txc * TILE + TILE / 2
        self.nucleo_y = self.tyc * TILE + TILE / 2
        self.nucleo = {r: 0 for r in RECURSOS}
        self.nucleo["cobre"] = 90; self.nucleo["piedra"] = 30
        self.nucleo_hp = self.nucleo_hpmax = 1000
        self.unidad = Unidad(self.nucleo_x + 34, self.nucleo_y + 26)
        self.edificios, self.enemigos, self.balas, self.balas_e = {}, [], [], []
        self.aliados, self.particulas, self.flotantes = [], [], []
        self.mensajes, self.marcadores, self.registro = [], [], []
        self.tecnologias = set()
        self.oleada = 0; self.timer_oleada = TIEMPO_OLEADA; self.aplicar_dificultad()
        self.oleada_activa = False; self.pendientes = []; self.t_spawn = 0.0
        self.bordes = []
        self.postura = 0; self.evento = None; self.t_meteoro = 0.0
        self.tiempo = 0.0; self.estado = estado; self.intro_t = 0.0
        self.pausa = self.ayuda = self.inv_abierta = False
        self.dev = {"abierta": False, "tab": 0, "scroll": 0, "scroll_api": 0,
                    "scroll_log": 0, "exp": set(), "edit": None}
        self.build_mode = False; self.cat = 0; self.seleccion = None
        self.sel_unidades = set(); self.arrastre = None
        self.menu_ed = None
        self.minado_tile, self.minado_prog = None, 0.0
        self.cd_cons = 0.0; self.disparando = False
        self.muertes = self.construidos = self.unidades_creadas = 0
        self.zoom_obj = self.zoom = max(1.0, self.zmin)
        self.camx = self.camy = 0; self.vw, self.vh = ANCHO, ALTO
        self.mouse_mundo = (0, 0)
        self.campo = None; self.campo_sucio = True; self.campo_cd = 0.0
        self.astar_budget = 8
        self.uid_seq = 0
        self.vista_cache = {}
        self.banner = None
        self.mini_visible = True
        self.tip_x = self.tip_y = 0.0; self.tip_listo = False
        self.hit_tabs, self.hit_items, self.menu_hits = [], [], []
        self.inv_hits, self.dev_hits = [], []
        self.vel_juego = 1; self.shake = 0.0; self.flash_nucleo = 0.0
        self.decals, self.rayos = [], []
        self.prod_acc = {r: 0 for r in RECURSOS}; self.rate = {r: 0.0 for r in RECURSOS}
        self.rate_t = 0.0
        self.alertas = {"nucleo": 0.0, "municion": 0.0}
        self.listo = (estado == "intro"); self.pausa_hits = []; self.fin_hits = []; self.conf = None
        self.obj_i = 0; self.obj_cd = 0.5; self.obj_flash = 0.0
        self.obj_visible = (not self.sandbox) and bool(STATS.get("objetivos", True))
        self.logro_cd = 2.0
        self.minado_manual = 0; self.jefes_muertos = 0; self.max_tier = 1
        self.cam_fx = self.cam_fy = None
        self.show_grid = False
        self.postura = 0
        self.cam_demo = (self.nucleo_x, self.nucleo_y)
        if self.sandbox:
            self.tecnologias = {t["id"] for t in TECNOLOGIAS}
            for r in RECURSOS: self.nucleo[r] = 9999
        if estado == "menu":
            self.preparar_demo()
        else:
            self.dev_log("Partida iniciada · NOVA CORE %s · %s · semilla %d" %
                         (VERSION, MODOS[self.modo][0], self.semilla), (140, 220, 160))
            mod_ev("al_iniciar")

    def modo_mando(self):
        t = pygame.key.get_pressed()
        return t[pygame.K_LSHIFT] or t[pygame.K_RSHIFT]

    def en_ui(self, pos):
        rects = [self.rect_oleada, self.rect_res]
        if self.mini_visible: rects.append(self.rect_mini)
        if self.build_mode: rects.append(self.rect_hotbar)
        if self.sel_unidades: rects.append(self.rect_sel)
        if self.aliados: rects.append(self.rect_tropas)
        if self.estado == "jugando" and self.obj_visible and self.obj_i < len(OBJETIVOS):
            rects.append(self.rect_obj)
        if self.menu_ed is not None: rects.append(self.rect_menu)
        return any(r.collidepoint(pos) for r in rects)

    def mensaje(self, texto, color=(225, 230, 240)):
        self.mensajes.append([texto, color, 4.0])
        if len(self.mensajes) > 4: self.mensajes.pop(0)

    def dev_log(self, texto, color=(190, 198, 210)):
        for linea in str(texto).splitlines() or [""]:
            self.registro.append((linea, color))
        if len(self.registro) > 300: del self.registro[:len(self.registro) - 300]

    # ------------------------------------------------ utilidades v2.2
    def aplicar_dificultad(self):
        nombre, mult, tmult = DIFICULTADES[self.dificultad]
        self.dif_mult = mult
        self.t_oleada_base = TIEMPO_OLEADA * tmult
        if self.oleada == 0: self.timer_oleada = self.t_oleada_base

    def set_dificultad(self, i):
        self.dificultad = int(clamp(i, 0, len(DIFICULTADES) - 1))
        STATS["dificultad"] = self.dificultad; guardar_stats()
        self.aplicar_dificultad(); tocar("ok")

    def ciclar_vel(self):
        self.vel_juego = self.vel_juego % 3 + 1
        self.mensaje("Velocidad de juego x%d" % self.vel_juego, (255, 225, 130)); tocar("mando")

    def llamar_oleada(self):
        if self.estado != "jugando" or self.oleada_activa: return
        if self.max_ol and self.oleada >= self.max_ol: return
        bono = int(max(0.0, self.timer_oleada) // 6)
        if bono > 0:
            self.nucleo["cobre"] += bono; self.nucleo["hierro"] += bono
            self.mensaje("Oleada adelantada: +%d cobre y +%d hierro" % (bono, bono), (130, 255, 170))
        self.timer_oleada = 0.0

    def oleada_superada(self):
        return self.oleada - (1 if self.oleada_activa else 0)

    def dano_nucleo(self, n):
        if self.sandbox or MODO_DEMO[0]: return
        self.nucleo_hp -= n; self.flash_nucleo = 0.35; self.shake = max(self.shake, 3.0)
        if self.alertas["nucleo"] <= 0:
            self.alertas["nucleo"] = 9.0
            self.mensaje("¡El núcleo está bajo ataque!", (255, 90, 80)); tocar("error")

    def detonar(self, e):
        R_ = 70
        for ed in self.edificios.values():
            if (ed.x - e.x) ** 2 + (ed.y - e.y) ** 2 <= R_ * R_: ed.hp -= e.dano * 3
        if (self.nucleo_x - e.x) ** 2 + (self.nucleo_y - e.y) ** 2 <= (R_ + 28) ** 2:
            self.dano_nucleo(e.dano * 2)
        u = self.unidad
        if not u.muerto and (u.x - e.x) ** 2 + (u.y - e.y) ** 2 <= R_ * R_: u.hp -= e.dano * 1.5
        for a in self.aliados:
            if (a.x - e.x) ** 2 + (a.y - e.y) ** 2 <= R_ * R_: a.hp -= e.dano * 1.5
        self.explosion(e.x, e.y, R_)
        e.hp = 0

    def cerca_edificio(self, e, r):
        t = int(r // TILE) + 1; ex, ey = int(e.x // TILE), int(e.y // TILE)
        for oy in range(-t, t + 1):
            for ox in range(-t, t + 1):
                b = self.edificios.get((ex + ox, ey + oy))
                if b and (b.x - e.x) ** 2 + (b.y - e.y) ** 2 <= r * r: return True
        return False

    def nombre_tec(self, tid):
        for t in TECNOLOGIAS:
            if t["id"] == tid: return t["nombre"]
        return str(tid)

    def registrar_fin(self, victoria):
        if self.sandbox: return
        STATS["partidas"] += 1
        if victoria: STATS["victorias"] += 1
        sup = self.oleada if victoria else max(0, self.oleada - 1)
        STATS["mejor_oleada"] = max(STATS["mejor_oleada"], sup)
        if victoria:
            self.desbloquear("victoria")
            if self.dificultad == 2: self.desbloquear("dificil")
        try: os.remove(RUTA_PARTIDA)
        except Exception: pass
        self.save_info = None
        guardar_stats()

    def act_meta(self, dt):
        for k in self.alertas: self.alertas[k] = max(0.0, self.alertas[k] - dt)
        self.shake = max(0.0, self.shake - 16 * dt)
        self.flash_nucleo = max(0.0, self.flash_nucleo - dt)
        self.obj_flash = max(0.0, self.obj_flash - dt)
        if self.estado != "jugando": return
        self.rate_t += dt
        if self.rate_t >= 1.0:
            for r in RECURSOS:
                self.rate[r] = self.rate[r] * 0.6 + self.prod_acc[r] / self.rate_t * 0.4
                self.prod_acc[r] = 0
            self.rate_t = 0.0
        STATS["tiempo_total"] = STATS.get("tiempo_total", 0.0) + dt
        if self.sandbox:
            for r in RECURSOS:
                if self.nucleo[r] < 5000: self.nucleo[r] = 9999
        self.logro_cd -= dt
        if self.logro_cd <= 0:
            self.logro_cd = 1.5; self.act_logros()
        self.obj_cd -= dt
        if self.obj_cd <= 0 and self.obj_i < len(OBJETIVOS) and not self.sandbox:
            self.obj_cd = 0.4
            ob = OBJETIVOS[self.obj_i]
            if ob["prog"](self) >= ob["meta"]:
                for r, c in ob["rec"].items(): self.nucleo[r] = self.nucleo.get(r, 0) + c
                self.mensaje("Objetivo cumplido: " + ob["txt"], (130, 255, 170))
                if ob["rec"]:
                    self.mensaje("Recompensa: " + " · ".join("+%d %s" % (c, RES_INFO[r]["nombre"])
                                 for r, c in ob["rec"].items()), (255, 225, 130))
                self.obj_i += 1; self.obj_flash = 2.0; tocar("mejora")

    def act_reparador(self, ed, cfg, dt):
        ed.falta = False
        R_ = cfg["reparar"]["radio"]; hps = cfg["reparar"]["hps"]
        curo = False
        for o in self.edificios.values():
            if o is ed or o.hp >= o.hpmax: continue
            if (o.x - ed.x) ** 2 + (o.y - ed.y) ** 2 <= R_ * R_:
                o.hp = min(o.hpmax, o.hp + hps * dt); curo = True
        if (self.nucleo_x - ed.x) ** 2 + (self.nucleo_y - ed.y) ** 2 <= (R_ + 20) ** 2 \
                and self.nucleo_hp < self.nucleo_hpmax:
            self.nucleo_hp = min(self.nucleo_hpmax, self.nucleo_hp + hps * 0.6 * dt); curo = True
        ed.giro += dt * (5 if curo else 1)
        if curo and random.random() < dt * 5: self.chispas(ed.x, ed.y, (110, 230, 140), 1, 45)

    # ------------------------------------------------ campo de flujo (ruta de enemigos)
    def act_campo(self, dt):
        self.campo_cd -= dt
        if self.campo_sucio and self.campo_cd <= 0:
            self.campo = calcular_campo(self.mapa, self.edificios, self.txc, self.tyc,
                                        lambda ed: 10 + ed.hpmax // 8)
            self.campo_sucio = False; self.campo_cd = 0.3

    # ------------------------------------------------ demo del menú (batalla de fondo)
    def colocar_directo(self, tipo, tx, ty):
        if not (0 <= tx < MAP_W and 0 <= ty < MAP_H): return None
        if self.mapa[ty][tx] == PARED or (tx, ty) in self.edificios: return None
        ed = Edificio(tipo, tx, ty); self.edificios[(tx, ty)] = ed; self.campo_sucio = True
        return ed

    def preparar_demo(self):
        self.demo_t = 0.0; self.demo_cd = 0.5
        self.tecnologias = {t["id"] for t in TECNOLOGIAS}
        self.nucleo = {r: 99999 for r in RECURSOS}
        self.unidad.muerto = True
        tipos = ["torreta1", "torreta2", "torreta3", "torreta5", "torreta4", "torreta6"]
        n = 0
        for i in range(12):
            a = i * math.tau / 12 + 0.2
            tx = self.txc + int(round(math.cos(a) * 4)); ty = self.tyc + int(round(math.sin(a) * 4))
            if self.colocar_directo(tipos[n % len(tipos)], tx, ty): n += 1
        for i in range(24):
            a = i * math.tau / 24
            self.colocar_directo("muro2", self.txc + int(round(math.cos(a) * 7)),
                                 self.tyc + int(round(math.sin(a) * 7)))
        self.colocar_directo("reparador", self.txc + 3, self.tyc + 3)
        self.colocar_directo("reparador", self.txc - 3, self.tyc - 3)
        for linea, tier, dx, dy in (("gt", 2, 60, 40), ("gt", 3, -64, 30), ("gs", 2, 20, 62),
                                    ("at", 2, -30, -70), ("gt", 1, 70, -40)):
            self.crear_unidad(linea, tier, self.nucleo_x + dx, self.nucleo_y + dy)
        self.demo_spawns = [(x, y) for (x, y) in self.zona_spawn
                            if 420 < math.hypot(x * TILE - self.nucleo_x, y * TILE - self.nucleo_y) < 800]
        if len(self.demo_spawns) < 4:
            self.demo_spawns = [(x, y) for (x, y) in self.zona_spawn
                                if math.hypot(x * TILE - self.nucleo_x, y * TILE - self.nucleo_y) > 300] \
                               or list(self.zona_spawn)
        self.campo_sucio = True

    def act_demo(self, dt):
        self.demo_t += dt
        self.zoom_obj = 1.0
        self.nucleo_hp = self.nucleo_hpmax
        self.astar_budget = 8
        for r in RECURSOS:
            if self.nucleo[r] < 50000: self.nucleo[r] = 99999
        self.act_campo(dt)
        self.act_edificios(dt)
        self.act_enemigos(dt)
        self.act_aliados(dt)
        self.act_balas(dt); self.act_balas_e(dt)
        for ed in self.edificios.values(): ed.hp = min(ed.hpmax, ed.hp + ed.hpmax * 0.06 * dt)
        for a in self.aliados: a.hp = min(a.hpmax, a.hp + a.hpmax * 0.08 * dt)
        self.demo_cd -= dt
        if self.demo_cd <= 0 and len(self.enemigos) < 16:
            self.demo_cd = random.uniform(1.2, 2.8)
            tipo = random.choice(["drone", "drone", "veloz", "escupidor", "tanque", "avispa",
                                  "kamikaze", "artillero"])
            if self.demo_spawns:
                tx, ty = random.choice(self.demo_spawns)
                self.spawnear(tipo, tx * TILE + 16, ty * TILE + 16)
            else:
                self.spawnear(tipo)
        a = self.demo_t * 0.05
        self.cam_demo = (self.nucleo_x + math.cos(a) * 160 - ANCHO * 0.09,
                         self.nucleo_y + math.sin(a * 1.3) * 110)

    # ------------------------------------------------ flujo de partidas
    def pantalla_carga(self, texto):
        try:
            s = self.pant
            s.fill((10, 12, 18))
            txt(s, "NOVA CORE", ANCHO / 2, ALTO / 2 - 40, 48, AMBAR, "center", bold=True)
            txt(s, texto, ANCHO / 2, ALTO / 2 + 20, 22, (190, 198, 212), "center")
            self.presentar(); pygame.display.flip(); pygame.event.pump()
        except Exception:
            pass

    def nueva_partida(self):
        mm = self.mm
        self.modo = int(mm["modo"]); self.dificultad = int(mm["dif"])
        STATS["modo"] = self.modo; STATS["dificultad"] = self.dificultad; guardar_stats()
        self.pantalla_carga("Generando mundo...")
        self.reiniciar(semilla=mm["semilla"] or None, estado="intro")

    def ir_al_menu(self):
        if self.estado == "jugando" and STATS.get("autoguardado", True):
            self.guardar_partida(auto=True)
        guardar_stats()
        self.reiniciar(estado="menu", regenerar=False)
        self.mm["pant"] = "principal"; self.mm["conf"] = None; self.mm["sel"] = 0
        self.refrescar_save()

    def info_partida(self):
        try:
            with open(RUTA_PARTIDA, "r", encoding="utf-8") as f:
                d = json.load(f)
            return d if d.get("v") == 1 else None
        except Exception:
            return None

    def refrescar_save(self):
        self.save_info = self.info_partida()

    def guardar_partida(self, auto=False):
        if self.estado != "jugando": return False
        try:
            d = {"v": 1, "semilla": self.semilla, "modo": self.modo, "dif": self.dificultad,
                 "oleada": self.oleada_superada(),
                 "timer": 15.0 if self.oleada_activa else float(self.timer_oleada),
                 "nucleo": dict(self.nucleo), "hp": self.nucleo_hp, "hpmax": self.nucleo_hpmax,
                 "tec": sorted(self.tecnologias),
                 "ed": [{"t": e.tipo, "x": e.tx, "y": e.ty, "hp": e.hp, "act": e.activo,
                         "cola": [c["linea"] for c in e.cola],
                         "alm": list(e.almacen) if e.almacen else None}
                        for e in self.edificios.values()],
                 "al": [{"l": a.linea, "t": a.tier, "x": a.x, "y": a.y, "hp": a.hp} for a in self.aliados],
                 "u": [self.unidad.x, self.unidad.y, self.unidad.hp],
                 "st": {"muertes": self.muertes, "construidos": self.construidos,
                        "unidades": self.unidades_creadas, "minado": self.minado_manual,
                        "jefes": self.jefes_muertos, "tier": self.max_tier, "obj": self.obj_i,
                        "tiempo": self.tiempo},
                 "fecha": time.strftime("%d/%m %H:%M")}
            with open(RUTA_PARTIDA, "w", encoding="utf-8") as f:
                json.dump(d, f)
            if not auto: self.mensaje("Partida guardada", (130, 255, 170)); tocar("ok")
            else: self.mensaje("Autoguardado", (140, 170, 200))
            return True
        except Exception:
            self.mensaje("No se pudo guardar la partida", (255, 110, 95))
            return False

    def cargar_partida(self):
        d = self.info_partida()
        if not d: return False
        try:
            self.modo = int(clamp(d.get("modo", 0), 0, 2)); self.dificultad = int(clamp(d.get("dif", 1), 0, 2))
            self.pantalla_carga("Cargando partida...")
            self.reiniciar(semilla=int(d["semilla"]), estado="jugando")
            self.listo = True; self.intro_t = 3.0
            for r in RECURSOS: self.nucleo[r] = int(d.get("nucleo", {}).get(r, 0))
            self.nucleo_hpmax = int(d.get("hpmax", 1000))
            self.nucleo_hp = min(self.nucleo_hpmax, float(d.get("hp", self.nucleo_hpmax)))
            ids = {t["id"] for t in TECNOLOGIAS}
            self.tecnologias = {t for t in d.get("tec", []) if t in ids}
            for e in d.get("ed", []):
                if e.get("t") not in EDIFICIOS: continue
                ed = self.colocar_directo(e["t"], int(e["x"]), int(e["y"]))
                if ed:
                    ed.hp = min(ed.hpmax, float(e.get("hp", ed.hpmax)))
                    ed.activo = bool(e.get("act", True))
                    ed.cola = [{"linea": l} for l in e.get("cola", []) if l in LINEAS]
                    alm = e.get("alm")
                    if alm and alm[0] in LINEAS: ed.almacen = (alm[0], int(alm[1]))
            for a in d.get("al", []):
                if a.get("l") in LINEAS:
                    u = self.crear_unidad(a["l"], int(clamp(a.get("t", 1), 1, 5)), float(a["x"]), float(a["y"]))
                    if u:
                        u.hp = min(u.hpmax, float(a.get("hp", u.hpmax))); u.anchor = (u.x, u.y)
            ux, uy, uh = d.get("u", [self.unidad.x, self.unidad.y, self.unidad.hp])
            self.unidad.x, self.unidad.y, self.unidad.hp = float(ux), float(uy), max(1.0, float(uh))
            st = d.get("st", {})
            self.muertes = int(st.get("muertes", 0)); self.construidos = int(st.get("construidos", 0))
            self.unidades_creadas = int(st.get("unidades", 0)); self.minado_manual = int(st.get("minado", 0))
            self.jefes_muertos = int(st.get("jefes", 0)); self.max_tier = int(st.get("tier", 1))
            self.obj_i = int(st.get("obj", 0)); self.tiempo = float(st.get("tiempo", 0.0))
            self.oleada = int(d.get("oleada", 0)); self.oleada_activa = False
            self.timer_oleada = float(d.get("timer", self.t_oleada_base))
            self.cam_fx, self.cam_fy = self.unidad.x, self.unidad.y
            self.campo_sucio = True
            self.mensaje("Partida cargada · oleada %d" % self.oleada, (140, 220, 255))
            return True
        except Exception:
            traceback.print_exc()
            self.reiniciar(estado="menu", regenerar=False); self.refrescar_save()
            return False

    # ------------------------------------------------ logros
    def desbloquear(self, lid, nom=None):
        if lid in STATS["logros"]: return
        STATS["logros"].append(lid)
        for l in LOGROS:
            if l[0] == lid: nom = l[1]
        self.mensaje("Logro desbloqueado: %s" % (nom or lid), (255, 220, 120)); tocar("mejora")
        guardar_stats()

    def act_logros(self):
        if self.sandbox or MODO_DEMO[0]: return
        for lid, nom, desc, f in LOGROS:
            if f is None or lid in STATS["logros"]: continue
            try: ok = f(self)
            except Exception: ok = False
            if ok: self.desbloquear(lid, nom)

    # ------------------------------------------------ menú principal: lógica
    def mm_items(self):
        it = []
        if self.save_info: it.append(("continuar", "CONTINUAR"))
        it += [("jugar", "JUGAR"), ("opciones", "OPCIONES"), ("ayuda", "CÓMO JUGAR"),
               ("stats", "ESTADÍSTICAS"), ("mods", "MODS"), ("creditos", "CRÉDITOS"), ("salir", "SALIR")]
        return it

    def act_menu(self, dt):
        mm = self.mm
        mm["t"] += dt; mm["tip_t"] += dt
        if mm["tip_t"] > 10: mm["tip_t"] = 0.0; mm["tip_i"] = (mm["tip_i"] + 1) % len(TIPS)
        mp = raton()
        mover = abs(mp[0] - mm["mp"][0]) + abs(mp[1] - mm["mp"][1]) > 0.5
        mm["mp"] = mp
        items = self.mm_items()
        mm["sel"] = int(clamp(mm["sel"], 0, len(items) - 1))
        for i, (acc, _l) in enumerate(items):
            r = mm["rects"].get(acc)
            if r is not None and mover and mm["pant"] == "principal" and r.collidepoint(mp): mm["sel"] = i
            tgt = 1.0 if (i == mm["sel"] and mm["pant"] == "principal") else 0.0
            a = mm["anim"].get(acc, 0.0); mm["anim"][acc] = a + (tgt - a) * min(1.0, 14 * dt)
        motas = mm["motas"]
        while len(motas) < 46:
            motas.append([random.uniform(0, ANCHO), random.uniform(0, ALTO), random.uniform(-6, 6),
                          random.uniform(-16, -4), random.randrange(3)])
        for m in motas:
            m[0] += m[2] * dt; m[1] += m[3] * dt
            if m[1] < -10: m[1] = ALTO + 10; m[0] = random.uniform(0, ANCHO)
            if m[0] < -10 or m[0] > ANCHO + 10: m[0] = random.uniform(0, ANCHO)

    def mm_activar(self, acc, payload=None):
        mm = self.mm
        if acc == "nav": acc, payload = payload, None
        if acc != "salir" and acc != "borrar": mm["conf"] = None
        if acc == "continuar":
            if not self.cargar_partida(): self.mensaje("No se pudo cargar la partida", (255, 110, 95))
        elif acc == "jugar": mm["pant"] = "jugar"; tocar("ok")
        elif acc in ("opciones", "ayuda", "stats", "creditos"): mm["pant"] = acc; mm["pag"] = 0; tocar("ok")
        elif acc == "mods": self.dev["abierta"] = True
        elif acc == "salir":
            if mm["conf"] == "salir": guardar_stats(); pygame.quit(); sys.exit()
            mm["conf"] = "salir"; tocar("error")
        elif acc == "volver": mm["pant"] = "principal"; mm["edit"] = False
        elif acc == "modo": mm["modo"] = int(payload); tocar("ok")
        elif acc == "dif": mm["dif"] = int(payload); tocar("ok")
        elif acc == "sem_azar": mm["semilla"] = 0; mm["edit"] = False
        elif acc == "sem_dado": mm["semilla"] = random.randrange(1, 1000000); mm["edit"] = False
        elif acc == "sem_edit": mm["edit"] = True; mm["buf"] = ""
        elif acc == "comenzar": self.nueva_partida()
        elif acc == "op": self.mm_opcion(payload)
        elif acc == "pag": mm["pag"] = int(clamp(mm["pag"] + payload, 0, len(HELP_PAGES) - 1)); tocar("ok")
        elif acc == "borrar":
            if mm["conf"] == "borrar":
                for k in ("partidas", "victorias", "mejor_oleada", "muertes_total"): STATS[k] = 0
                STATS["tiempo_total"] = 0.0; STATS["logros"] = []; guardar_stats(); mm["conf"] = None
            else: mm["conf"] = "borrar"; tocar("error")

    def mm_opcion(self, k):
        if k in ("sonido", "suave", "sacudida", "vineta", "autoguardado", "objetivos"):
            STATS[k] = not STATS.get(k, True)
        elif k == "vol-": STATS["volumen"] = round(clamp(STATS.get("volumen", 0.8) - 0.1, 0.0, 1.0), 2)
        elif k == "vol+": STATS["volumen"] = round(clamp(STATS.get("volumen", 0.8) + 0.1, 0.0, 1.0), 2)
        elif k == "full": self.alternar_pantalla_completa(); return
        guardar_stats(); tocar("ok")

    def click_menu(self, pos):
        mm = self.mm
        for r, acc, payload in reversed(self.mm_hits):
            if r.collidepoint(pos):
                self.mm_activar(acc, payload); return
        mm["conf"] = None
        if mm["edit"]: mm["edit"] = False

    def tecla_menu(self, k, uni):
        mm = self.mm
        if mm["edit"]:
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                mm["semilla"] = int(mm["buf"]) if mm["buf"] else 0; mm["edit"] = False
            elif k == pygame.K_ESCAPE: mm["edit"] = False
            elif k == pygame.K_BACKSPACE: mm["buf"] = mm["buf"][:-1]
            elif uni and uni.isdigit() and len(mm["buf"]) < 9: mm["buf"] += uni
            return
        if k == pygame.K_TAB: self.dev["abierta"] = True; return
        if mm["pant"] == "principal":
            items = self.mm_items()
            if k in (pygame.K_UP, pygame.K_w): mm["sel"] = (mm["sel"] - 1) % len(items); tocar("mando")
            elif k in (pygame.K_DOWN, pygame.K_s): mm["sel"] = (mm["sel"] + 1) % len(items); tocar("mando")
            elif k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                self.mm_activar("nav", items[int(clamp(mm["sel"], 0, len(items) - 1))][0])
            elif k == pygame.K_ESCAPE: mm["conf"] = None
            return
        if k == pygame.K_ESCAPE: self.mm_activar("volver"); return
        if mm["pant"] == "jugar":
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER): self.nueva_partida()
            elif k in (pygame.K_1, pygame.K_2, pygame.K_3): mm["dif"] = k - pygame.K_1
            elif k in (pygame.K_LEFT, pygame.K_a): mm["modo"] = (mm["modo"] - 1) % 3
            elif k in (pygame.K_RIGHT, pygame.K_d): mm["modo"] = (mm["modo"] + 1) % 3
        elif mm["pant"] == "ayuda":
            if k in (pygame.K_LEFT, pygame.K_a): self.mm_activar("pag", -1)
            elif k in (pygame.K_RIGHT, pygame.K_d): self.mm_activar("pag", 1)

    # ------------------------------------------------ menú principal: dibujo
    def _crear_fondo_menu(self):
        s = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        for x in range(0, 620):
            a = int(232 * (1 - x / 620) ** 1.25)
            pygame.draw.line(s, (8, 10, 16, a), (x, 0), (x, ALTO))
        for y in range(ALTO - 70, ALTO):
            a = int(150 * (y - (ALTO - 70)) / 70)
            pygame.draw.line(s, (6, 8, 12, a), (0, y), (ANCHO, y))
        for y in range(0, 60):
            pygame.draw.line(s, (6, 8, 12, int(110 * (1 - y / 60))), (0, y), (ANCHO, y))
        return s

    def _crear_logo(self):
        f = fuente(76, False, True)
        a = f.render("NOVA", True, (240, 244, 252)); b = f.render("CORE", True, AMBAR)
        w = a.get_width() + 20 + b.get_width(); h = a.get_height()
        s = pygame.Surface((w + 60, h + 60), pygame.SRCALPHA)
        s.blit(a, (30, 30)); s.blit(b, (30 + a.get_width() + 20, 30))
        peq = pygame.transform.smoothscale(s, (max(1, s.get_width() // 6), max(1, s.get_height() // 6)))
        glow = pygame.transform.smoothscale(peq, s.get_size())
        base = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        glow.set_alpha(110)
        base.blit(glow, (0, 0))
        base.blit(s, (0, 0))
        return base

    def _icono_menu(self, surf, acc, cx, cy, col):
        if acc in ("jugar", "continuar"):
            pygame.draw.polygon(surf, col, [(cx - 5, cy - 8), (cx + 9, cy), (cx - 5, cy + 8)])
            if acc == "continuar": pygame.draw.line(surf, col, (cx - 10, cy - 8), (cx - 10, cy + 8), 2)
        elif acc == "opciones":
            pygame.draw.circle(surf, col, (cx, cy), 6, 2)
            for i in range(8):
                a = i * math.tau / 8
                pygame.draw.line(surf, col, (cx + math.cos(a) * 7, cy + math.sin(a) * 7),
                                 (cx + math.cos(a) * 10, cy + math.sin(a) * 10), 2)
        elif acc == "ayuda":
            txt(surf, "?", cx, cy, 22, col, "center", bold=True)
        elif acc == "stats":
            for i, hh in enumerate((6, 11, 16)):
                pygame.draw.rect(surf, col, (cx - 10 + i * 7, cy + 8 - hh, 5, hh))
        elif acc == "mods":
            pygame.draw.rect(surf, col, (cx - 8, cy - 8, 16, 16), 2, border_radius=3)
            pygame.draw.line(surf, col, (cx - 4, cy), (cx + 4, cy), 2)
            pygame.draw.line(surf, col, (cx, cy - 4), (cx, cy + 4), 2)
        elif acc == "creditos":
            pygame.draw.circle(surf, col, (cx, cy), 9, 2)
            pygame.draw.line(surf, col, (cx, cy - 1), (cx, cy + 5), 2)
            pygame.draw.circle(surf, col, (cx, cy - 4), 1)
        elif acc == "salir":
            pygame.draw.arc(surf, col, (cx - 8, cy - 7, 16, 16), math.pi / 2 + 0.6,
                            math.pi / 2 - 0.6 + math.tau, 2)
            pygame.draw.line(surf, col, (cx, cy - 10), (cx, cy), 2)

    def mm_boton(self, surf, rect, texto, acc, payload=None, activo=False, peligro=False,
                 tam=18, desactivado=False):
        mp = raton()
        hover = rect.collidepoint(mp) and not desactivado
        if desactivado: fondo, borde, col = (24, 26, 32), (52, 56, 66), (90, 96, 110)
        elif activo: fondo, borde, col = (72, 62, 38), AMBAR, (255, 240, 215)
        elif peligro and hover: fondo, borde, col = (90, 42, 42), (255, 120, 100), (255, 230, 225)
        elif hover: fondo, borde, col = (52, 58, 76), (150, 160, 190), (245, 248, 255)
        else: fondo, borde, col = (30, 34, 44), (80, 88, 104), (200, 206, 218)
        pygame.draw.rect(surf, fondo, rect, border_radius=5)
        pygame.draw.rect(surf, borde, rect, 2 if activo else 1, border_radius=5)
        txt(surf, texto, rect.centerx, rect.centery, tam, col, "center", bold=activo or hover)
        if not desactivado: self.mm_hits.append((rect, acc, payload))

    def dibujar_menu_principal(self, surf):
        mm = self.mm; self.mm_hits = []; mp = raton()
        if self.mm_fondo is None: self.mm_fondo = self._crear_fondo_menu()
        if self.mm_logo is None: self.mm_logo = self._crear_logo()
        surf.blit(self.mm_fondo, (0, 0))
        for m in mm["motas"]: dib_brillo(surf, m[0], m[1], MOTA_COL[m[4]], 7)
        surf.blit(self.mm_logo, (10, 14))
        txt(surf, "EXPANSIÓN .IO  ·  v" + VERSION.split("-")[0], 44, 132, 17, (176, 154, 120))
        pygame.draw.line(surf, AMBAR, (44, 160), (336, 160), 2)
        items = self.mm_items(); mm["rects"] = {}
        y0 = 184
        paso = int(clamp((ALTO - 90 - y0) // max(1, len(items)), 40, 58))
        for i, (acc, lab) in enumerate(items):
            a = mm["anim"].get(acc, 0.0)
            r = pygame.Rect(40 + int(14 * a), y0 + i * paso, 312, paso - 8)
            mm["rects"][acc] = r
            activo = (mm["pant"] == acc) or (mm["pant"] == "principal" and False)
            fondo = (int(20 + 62 * a), int(22 + 46 * a), int(30 + 4 * a))
            pygame.draw.rect(surf, fondo, r, border_radius=5)
            borde = (int(66 + 189 * a), int(72 + 114 * a), int(88 + 4 * a))
            if activo: borde = AMBAR
            pygame.draw.rect(surf, borde, r, 1, border_radius=5)
            if a > 0.03 or activo:
                pygame.draw.rect(surf, AMBAR, (r.x, r.y + 3, 4, r.h - 6), border_radius=2)
            col = (int(170 + 85 * a), int(176 + 70 * a), int(190 + 30 * a)) if not activo else (255, 235, 200)
            self._icono_menu(surf, acc, r.x + 28, r.centery, col)
            if acc == "salir" and mm["conf"] == "salir":
                lab = "¿SALIR? CLIC DE NUEVO"; col = (255, 140, 120)
            if acc == "continuar" and self.save_info:
                txt(surf, "oleada %d · %s" % (self.save_info.get("oleada", 0), self.save_info.get("fecha", "")),
                    r.right - 10, r.centery, 13, (150, 158, 172), "midright")
            txt(surf, lab, r.x + 54, r.centery, 20, col, "midleft", bold=(a > 0.5 or activo))
            self.mm_hits.append((r, "nav", acc))
        nmods = sum(1 for m in (GESTOR.mods if GESTOR else []) if m.habilitado)
        txt(surf, "F11 pantalla completa · TAB mods (%d activos) · Esc: volver" % nmods,
            44, ALTO - 28, 14, (130, 140, 158))
        if mm["pant"] == "principal": self._mm_cards(surf)
        else:
            P = pygame.Rect(410, 44, ANCHO - 450, ALTO - 88)
            caja(surf, P.x, P.y, P.w, P.h, alfa=232)
            self.mm_boton(surf, pygame.Rect(P.right - 170, P.y + 14, 154, 34), "< VOLVER  [Esc]", "volver", tam=15)
            {"jugar": self._mm_jugar, "opciones": self._mm_opciones, "ayuda": self._mm_ayuda,
             "stats": self._mm_stats, "creditos": self._mm_creditos}[mm["pant"]](surf, P)

    def _mm_cards(self, surf):
        mm = self.mm
        x = ANCHO - 444; w = 404; y = 44
        caja(surf, x, y, w, 118, alfa=215)
        txt(surf, "CONSEJO", x + 14, y + 10, 14, AMBAR, bold=True)
        parrafo(surf, TIPS[mm["tip_i"] % len(TIPS)], x + 14, y + 34, w - 28, 16, (222, 228, 238))
        y += 132
        caja(surf, x, y, w, 150, alfa=215)
        txt(surf, "TU PROGRESO", x + 14, y + 10, 14, AMBAR, bold=True)
        th = int(STATS.get("tiempo_total", 0) // 3600); tm = int(STATS.get("tiempo_total", 0) % 3600 // 60)
        filas = [("Partidas", str(STATS["partidas"])), ("Victorias", str(STATS["victorias"])),
                 ("Mejor oleada", str(STATS["mejor_oleada"])),
                 ("Bajas totales", str(STATS.get("muertes_total", 0))),
                 ("Tiempo jugado", "%dh %02dm" % (th, tm)),
                 ("Logros", "%d/%d" % (len(STATS.get("logros", [])), len(LOGROS)))]
        for i, (k, v) in enumerate(filas):
            yy = y + 36 + i * 17
            txt(surf, k, x + 16, yy, 15, (160, 168, 182))
            txt(surf, v, x + w - 16, yy, 15, (235, 240, 250), "topright", bold=True)
        y += 164
        caja(surf, x, y, w, 34 + len(NOVEDADES) * 22, alfa=215)
        txt(surf, "NOVEDADES v%s" % VERSION.split("-")[0], x + 14, y + 10, 14, AMBAR, bold=True)
        for i, n in enumerate(NOVEDADES):
            pygame.draw.rect(surf, AMBAR, (x + 16, y + 40 + i * 22, 5, 5))
            txt(surf, recortar(n, 14, w - 50), x + 30, y + 35 + i * 22, 14, (205, 210, 220))

    def _mm_jugar(self, surf, P):
        mm = self.mm; mp = raton()
        x0 = P.x + 28; w = P.w - 56
        txt(surf, "NUEVA PARTIDA", x0, P.y + 16, 30, AMBAR, bold=True)
        y = P.y + 70
        txt(surf, "MODO DE JUEGO", x0, y, 14, (150, 158, 172), bold=True); y += 24
        cw = (w - 28) // 3; ch = 126
        for i, (nom, desc) in enumerate(MODOS):
            r = pygame.Rect(x0 + i * (cw + 14), y, cw, ch)
            sel = mm["modo"] == i; hov = r.collidepoint(mp)
            pygame.draw.rect(surf, (66, 58, 36) if sel else (44, 50, 66) if hov else (28, 32, 42), r, border_radius=6)
            pygame.draw.rect(surf, AMBAR if sel else (110, 118, 140) if hov else (70, 76, 92), r,
                             2 if sel else 1, border_radius=6)
            txt(surf, nom.upper(), r.x + 14, r.y + 10, 20, (255, 240, 215) if sel else (214, 220, 232), bold=True)
            parrafo(surf, desc, r.x + 14, r.y + 40, r.w - 28, 14, (176, 184, 198))
            self.mm_hits.append((r, "modo", i))
        y += ch + 22
        txt(surf, "DIFICULTAD", x0, y, 14, (150, 158, 172), bold=True); y += 24
        for i, (nom, _a, _b) in enumerate(DIFICULTADES):
            self.mm_boton(surf, pygame.Rect(x0 + i * 164, y, 150, 38), "%d · %s" % (i + 1, nom), "dif", i,
                          activo=(mm["dif"] == i))
        txt(surf, DIF_DESC[mm["dif"]], x0 + 3 * 164 + 8, y + 19, 14, (176, 184, 198), "midleft")
        y += 62
        txt(surf, "MUNDO", x0, y, 14, (150, 158, 172), bold=True); y += 24
        campo = pygame.Rect(x0, y, 250, 38)
        pygame.draw.rect(surf, (20, 22, 30), campo, border_radius=5)
        pygame.draw.rect(surf, AMBAR if mm["edit"] else (80, 88, 104), campo, 1, border_radius=5)
        if mm["edit"]:
            cur = "|" if int(self.tiempo * 2.5) % 2 == 0 else " "
            txt(surf, "Semilla: " + mm["buf"] + cur, campo.x + 12, campo.centery, 17, (255, 240, 215), "midleft")
        else:
            txt(surf, "Semilla: " + (str(mm["semilla"]) if mm["semilla"] else "ALEATORIA"),
                campo.x + 12, campo.centery, 17, (220, 226, 238), "midleft")
        self.mm_hits.append((campo, "sem_edit", None))
        self.mm_boton(surf, pygame.Rect(campo.right + 12, y, 130, 38), "Aleatoria", "sem_azar", tam=15)
        self.mm_boton(surf, pygame.Rect(campo.right + 150, y, 130, 38), "Dado", "sem_dado", tam=15)
        txt(surf, "Misma semilla = mismo mapa. Haz clic en el campo y escribe números.",
            x0, y + 48, 13, (130, 140, 158))
        self.mm_boton(surf, pygame.Rect(P.centerx - 160, P.bottom - 72, 320, 52), "COMENZAR  [Enter]",
                      "comenzar", activo=True, tam=22)

    def _mm_opciones(self, surf, P):
        x0 = P.x + 28; w = P.w - 56
        txt(surf, "OPCIONES", x0, P.y + 16, 30, AMBAR, bold=True)
        filas = [("Sonido", "sonido", "bool"), ("Volumen", "vol", "vol"),
                 ("Pantalla completa  [F11]", "full", "full"),
                 ("Suavizado de imagen al escalar la ventana", "suave", "bool"),
                 ("Sacudida de cámara", "sacudida", "bool"),
                 ("Viñeta (bordes oscuros)", "vineta", "bool"),
                 ("Autoguardado (entre oleadas y al salir)", "autoguardado", "bool"),
                 ("Mostrar objetivos guiados", "objetivos", "bool")]
        y = P.y + 78
        for lab, key, tipo in filas:
            pygame.draw.line(surf, (50, 56, 70), (x0, y + 40), (x0 + w, y + 40), 1)
            txt(surf, lab, x0 + 6, y + 20, 18, (214, 220, 232), "midleft")
            xr = x0 + w - 6
            if tipo == "vol":
                vol = STATS.get("volumen", 0.8)
                self.mm_boton(surf, pygame.Rect(xr - 40, y + 4, 40, 32), "+", "op", "vol+")
                barra = pygame.Rect(xr - 200, y + 14, 150, 12)
                pygame.draw.rect(surf, (30, 34, 44), barra, border_radius=3)
                pygame.draw.rect(surf, AMBAR, (barra.x, barra.y, int(barra.w * vol), barra.h), border_radius=3)
                pygame.draw.rect(surf, (90, 98, 118), barra, 1, border_radius=3)
                txt(surf, "%d%%" % round(vol * 100), barra.centerx, barra.y - 8, 12, (170, 178, 192), "center")
                self.mm_boton(surf, pygame.Rect(xr - 250, y + 4, 40, 32), "-", "op", "vol-")
            else:
                val = self.pantalla_completa if tipo == "full" else STATS.get(key, True)
                self.mm_boton(surf, pygame.Rect(xr - 110, y + 4, 110, 32), "SÍ" if val else "NO", "op", key,
                              activo=bool(val), tam=16)
            y += 46
        y += 14
        conf = self.mm["conf"] == "borrar"
        self.mm_boton(surf, pygame.Rect(x0, y, 340, 38),
                      "¿Seguro? Clic de nuevo para borrar" if conf else "Reiniciar estadísticas y logros",
                      "borrar", peligro=True, tam=15)
        txt(surf, "Los cambios se guardan al instante.", x0 + 360, y + 19, 13, (130, 140, 158), "midleft")

    def _mm_ayuda(self, surf, P):
        mm = self.mm
        x0 = P.x + 28; w = P.w - 56
        txt(surf, "CÓMO JUGAR", x0, P.y + 16, 30, AMBAR, bold=True)
        tit, lineas = HELP_PAGES[mm["pag"]]
        txt(surf, "%d/%d · %s" % (mm["pag"] + 1, len(HELP_PAGES), tit), x0, P.y + 66, 20, (235, 240, 250), bold=True)
        y = P.y + 104
        for l in lineas:
            pygame.draw.rect(surf, AMBAR, (x0 + 2, y + 8, 6, 6))
            y = parrafo(surf, l, x0 + 20, y, w - 24, 17, (210, 216, 228)) + 10
        self.mm_boton(surf, pygame.Rect(x0, P.bottom - 64, 150, 40), "< Anterior", "pag", -1,
                      desactivado=(mm["pag"] == 0), tam=16)
        self.mm_boton(surf, pygame.Rect(x0 + 164, P.bottom - 64, 150, 40), "Siguiente >", "pag", 1,
                      desactivado=(mm["pag"] == len(HELP_PAGES) - 1), tam=16)
        txt(surf, "Flechas izquierda/derecha para cambiar de página", x0 + 340, P.bottom - 44, 14,
            (130, 140, 158), "midleft")

    def _mm_stats(self, surf, P):
        x0 = P.x + 28; w = P.w - 56
        txt(surf, "ESTADÍSTICAS Y LOGROS", x0, P.y + 16, 30, AMBAR, bold=True)
        th = int(STATS.get("tiempo_total", 0) // 3600); tm = int(STATS.get("tiempo_total", 0) % 3600 // 60)
        filas = [("Partidas jugadas", STATS["partidas"]), ("Victorias", STATS["victorias"]),
                 ("Mejor oleada", STATS["mejor_oleada"]), ("Bajas totales", STATS.get("muertes_total", 0)),
                 ("Tiempo jugado", "%dh %02dm" % (th, tm)),
                 ("Logros", "%d/%d" % (len(STATS.get("logros", [])), len(LOGROS)))]
        y = P.y + 72
        for k, v in filas:
            txt(surf, k, x0, y, 17, (170, 178, 192))
            txt(surf, str(v), x0 + 230, y, 17, (240, 244, 252), "topright", bold=True)
            y += 28
        gx = x0 + 280; gw = w - 280; cw = (gw - 12) // 2
        txt(surf, "LOGROS", gx, P.y + 72, 14, (150, 158, 172), bold=True)
        for i, (lid, nom, desc, _f) in enumerate(LOGROS):
            col, fila = i % 2, i // 2
            r = pygame.Rect(gx + col * (cw + 12), P.y + 96 + fila * 62, cw, 54)
            ok = lid in STATS.get("logros", [])
            pygame.draw.rect(surf, (52, 46, 30) if ok else (24, 27, 35), r, border_radius=5)
            pygame.draw.rect(surf, AMBAR if ok else (58, 64, 78), r, 1, border_radius=5)
            pygame.draw.circle(surf, AMBAR if ok else (60, 66, 80), (r.x + 24, r.centery), 12, 0 if ok else 2)
            if ok:
                pygame.draw.line(surf, (30, 24, 10), (r.x + 18, r.centery), (r.x + 22, r.centery + 5), 3)
                pygame.draw.line(surf, (30, 24, 10), (r.x + 22, r.centery + 5), (r.x + 31, r.centery - 5), 3)
            txt(surf, nom, r.x + 46, r.y + 8, 16, (255, 236, 200) if ok else (130, 138, 152), bold=True)
            txt(surf, recortar(desc, 13, r.w - 56), r.x + 46, r.y + 30, 13, (176, 184, 198) if ok else (100, 108, 122))

    def _mm_creditos(self, surf, P):
        x0 = P.x + 28; w = P.w - 56
        txt(surf, "CRÉDITOS", x0, P.y + 16, 30, AMBAR, bold=True)
        y = P.y + 76
        for t, c, tam in (("NOVA CORE", AMBAR, 34), ("Expansión .io · v" + VERSION.split("-")[0], (200, 190, 170), 18),
                          ("", None, 10),
                          ("Juego de estrategia, defensa y fábricas estilo Mindustry", (214, 220, 232), 18),
                          ("Hecho en Python con pygame", (214, 220, 232), 18),
                          ("", None, 10),
                          ("Sistema de mods: carpeta «mods» junto al juego (TAB o botón MODS).", (176, 184, 198), 16),
                          ("Partida y ajustes se guardan junto al ejecutable.", (176, 184, 198), 16),
                          ("", None, 10),
                          ("Carpeta de datos:", (150, 158, 172), 14), (BASE_DIR, (190, 198, 212), 14)):
            if c: txt(surf, recortar(t, tam, w), x0, y, tam, c, bold=(tam >= 30))
            y += tam + 10

    # ------------------------------------------------ pausa, intro y pantallas finales
    def click_pausa(self, pos):
        if self.ayuda: self.ayuda = False; return
        for r, acc in self.pausa_hits:
            if r.collidepoint(pos):
                if acc in ("menu", "salir") and self.conf != acc:
                    self.conf = acc; tocar("error"); return
                self.conf = None
                if acc == "continuar": self.pausa = False
                elif acc == "ayuda": self.ayuda = True
                elif acc == "sonido": self.mm_opcion("sonido")
                elif acc in ("vol-", "vol+"): self.mm_opcion(acc)
                elif acc == "guardar": self.guardar_partida()
                elif acc == "menu": self.pausa = False; self.ir_al_menu()
                elif acc == "salir":
                    if self.estado == "jugando" and STATS.get("autoguardado", True): self.guardar_partida(auto=True)
                    guardar_stats(); pygame.quit(); sys.exit()
                return
        self.conf = None

    def click_fin(self, pos):
        for r, acc in self.fin_hits:
            if r.collidepoint(pos):
                if acc == "reintentar": self.pantalla_carga("Reintentando..."); self.reiniciar(self.semilla)
                elif acc == "nueva": self.pantalla_carga("Generando mundo..."); self.reiniciar()
                elif acc == "menu": self.ir_al_menu()
                return

    # ------------------------------------------------ economía / árbol
    def puede_pagar(self, costo):
        return all(self.nucleo.get(r, 0) >= c for r, c in costo.items())

    def pagar(self, costo):
        for r, c in costo.items(): self.nucleo[r] -= c

    def tec_disponible(self, tec):
        return all(rq in self.tecnologias for rq in tec.get("reqs", []))

    def desbloqueos_de(self, tid):
        eds = [c["nombre"] for c in EDIFICIOS.values() if c.get("req") == tid]
        tecs = [t["nombre"] for t in TECNOLOGIAS if tid in t.get("reqs", [])]
        return eds + tecs

    def investigar(self, tec):
        if tec["id"] in self.tecnologias: return
        if not self.tec_disponible(tec):
            faltan = [self.nombre_tec(rq) for rq in tec.get("reqs", [])
                      if rq not in self.tecnologias]
            self.mensaje("Primero investiga: " + ", ".join(faltan), (255, 190, 90))
            tocar("error"); return
        if self.puede_pagar(tec["costo"]):
            self.pagar(tec["costo"]); self.tecnologias.add(tec["id"])
            if tec["id"] == "nucleo2":
                self.nucleo_hpmax += 600; self.nucleo_hp += 600
            elif tec["id"] == "blindaje":
                self.unidad.hpmax += 60; self.unidad.hp += 60
            self.mensaje("Investigado: " + tec["nombre"], (130, 255, 170)); tocar("ok")
            nuevas = sum(1 for t in TECNOLOGIAS
                         if tec["id"] in t.get("reqs", [])
                         and t["id"] not in self.tecnologias and self.tec_disponible(t))
            if nuevas:
                self.mensaje("El árbol se expande: %d rama(s) nueva(s) disponible(s)" % nuevas,
                             (255, 225, 130))
        else:
            self.mensaje("Faltan recursos para investigar", (255, 110, 95)); tocar("error")

    # ------------------------------------------------ construcción
    def items_cat(self):
        d = {c: [] for c, _ in CATEGORIAS}
        for tipo, cfg in EDIFICIOS.items():
            d.setdefault(cfg.get("cat", "def"), []).append(tipo)
        return d

    def elegir_item(self, tipo):
        if self.seleccion == tipo: self.seleccion = None; return
        req = EDIFICIOS[tipo].get("req")
        if req and req not in self.tecnologias:
            self.mensaje("Bloqueado: investiga %s (I)" % self.nombre_tec(req), (255, 190, 90))
            tocar("error"); return
        self.seleccion = tipo

    def cambiar_item(self, d):
        items = [t for t in self.items_cat()[CATEGORIAS[self.cat][0]]
                 if not EDIFICIOS[t].get("req") or EDIFICIOS[t]["req"] in self.tecnologias]
        if not items:
            self.mensaje("Categoría sin tecnologías", (255, 190, 90)); return
        if self.seleccion in items:
            self.seleccion = items[(items.index(self.seleccion) + d) % len(items)]
        else:
            self.seleccion = items[0]

    def validar(self, tipo, tx, ty):
        if not (0 <= tx < MAP_W and 0 <= ty < MAP_H): return False, "Fuera del mapa"
        if self.mapa[ty][tx] == PARED: return False, "Hay una pared natural"
        if (tx, ty) in self.edificios: return False, "Ya hay una estructura ahí"
        cx, cy = tx * TILE + TILE / 2, ty * TILE + TILE / 2
        if math.hypot(cx - self.nucleo_x, cy - self.nucleo_y) < 58:
            return False, "Demasiado cerca del núcleo"
        cfg = EDIFICIOS[tipo]
        if "vel" in cfg:
            m = TILE_MINERAL.get(self.mapa[ty][tx])
            if not m: return False, "El taladro va sobre un mineral"
            if DUREZA[m] > cfg["cap"]: return False, "Mineral muy duro: taladro avanzado"
        if not self.puede_pagar(cfg["costo"]): return False, "Recursos insuficientes"
        return True, ""

    def intentar_construir(self):
        tx = int(self.mouse_mundo[0] // TILE); ty = int(self.mouse_mundo[1] // TILE)
        ok, razon = self.validar(self.seleccion, tx, ty)
        if ok:
            self.pagar(EDIFICIOS[self.seleccion]["costo"])
            self.edificios[(tx, ty)] = Edificio(self.seleccion, tx, ty)
            self.construidos += 1; self.campo_sucio = True
            self.chispas(tx * TILE + 16, ty * TILE + 16, (160, 220, 255), 10)
            tocar("construir"); mod_ev("al_construir", self.seleccion, tx, ty)
        else:
            self.mensaje(razon, (255, 110, 95)); tocar("error")

    def edificio_en(self, pos_mundo):
        tx = int(pos_mundo[0] // TILE); ty = int(pos_mundo[1] // TILE)
        return (tx, ty), self.edificios.get((tx, ty))

    def desmantelar(self, key, ed, reembolso):
        if reembolso:
            for r, c in EDIFICIOS[ed.tipo]["costo"].items(): self.nucleo[r] += c // 2
            for item in ed.cola:
                for r, c in LINEAS[item["linea"]]["costo"].items(): self.nucleo[r] += c
        if ed.almacen:
            self.crear_unidad(ed.almacen[0], ed.almacen[1] - 1, ed.x, ed.y)
        if key in self.edificios: del self.edificios[key]
        if self.menu_ed == key: self.menu_ed = None
        self.campo_sucio = True
        mod_ev("al_destruir", ed.tipo, ed.tx, ed.ty)

    def vender(self, pos_mundo):
        key, ed = self.edificio_en(pos_mundo)
        if not ed: return
        self.desmantelar(key, ed, True)
        self.chispas(ed.x, ed.y, (200, 200, 210), 10)
        self.mensaje("Estructura desmantelada (50% devuelto)", (200, 200, 215)); tocar("vender")

    # ------------------------------------------------ efectos
    def chispas(self, x, y, color, n=6, vel=90):
        if len(self.particulas) > 700: del self.particulas[:len(self.particulas) - 700]
        for _ in range(n):
            a = random.uniform(0, math.tau); v = random.uniform(vel * 0.3, vel)
            self.particulas.append(Particula(x, y, math.cos(a) * v, math.sin(a) * v,
                                             random.uniform(0.25, 0.6), color, random.randint(2, 4)))

    def humo(self, x, y, n=1):
        for _ in range(n):
            self.particulas.append(Particula(x + random.uniform(-3, 3), y,
                                             random.uniform(-7, 7), random.uniform(-34, -20),
                                             random.uniform(0.5, 0.95), (92, 94, 103),
                                             random.randint(2, 4)))

    def explosion(self, x, y, radio, dano=0):
        if dano > 0:
            for e in self.enemigos:
                if (e.x - x) ** 2 + (e.y - y) ** 2 <= radio * radio: e.hp -= dano; e.flash = 0.1
        for _ in range(int(radio / 2)):
            a = random.uniform(0, math.tau); v = random.uniform(40, radio * 3)
            self.particulas.append(Particula(x, y, math.cos(a) * v, math.sin(a) * v,
                                             random.uniform(0.3, 0.7),
                                             random.choice([(255, 170, 80), (255, 110, 60), (255, 220, 150)]),
                                             random.randint(2, 5)))
        if radio >= 16:
            self.decals.append([x, y, radio * 0.8, 22.0])
            if len(self.decals) > 40: self.decals.pop(0)
        if radio >= 36: self.shake = max(self.shake, min(6.0, radio / 16))
        tocar("boom")

    def act_particulas(self, dt):
        for dc in self.decals[:]:
            dc[3] -= dt
            if dc[3] <= 0: self.decals.remove(dc)
        for rz in self.rayos[:]:
            rz[1] -= dt
            if rz[1] <= 0: self.rayos.remove(rz)
        for p in self.particulas[:]:
            p.vida -= dt
            if p.vida <= 0: self.particulas.remove(p); continue
            p.x += p.vx * dt; p.y += p.vy * dt; p.vx *= 0.92; p.vy *= 0.92
        for f in self.flotantes[:]:
            f.vida -= dt; f.y -= 26 * dt
            if f.vida <= 0: self.flotantes.remove(f)

    def flotante(self, x, y, texto, color):
        self.flotantes.append(Flotante(x, y, texto, color))
        if len(self.flotantes) > 40: self.flotantes.pop(0)

    # ------------------------------------------------ oleadas
    def lanzar_oleada(self):
        self.oleada += 1; n = self.oleada
        bolsa = ["drone"] * 6
        if n >= 2: bolsa += ["veloz"] * 3
        if n >= 3: bolsa += ["kamikaze"] * 2
        if n >= 4: bolsa += ["escupidor"] * 3
        if n >= 5: bolsa += ["tanque"] * 2 + ["sanador"] * 2
        if n >= 6: bolsa += ["avispa"] * 3 + ["ariete"] * 2
        if n >= 7: bolsa += ["artillero"] * 2
        if n >= 8: bolsa += ["bombardero"] * 2
        # eventos de oleada (a partir de la 3): modifican la composición o el entorno
        self.evento = None
        if n >= 3 and random.random() < 0.38:
            self.evento = random.choice(["meteoros", "enjambre", "asedio"] if n >= 6 else ["meteoros", "enjambre"])
        cant = min(6 + 4 * n, 90)
        self.pendientes = [random.choice(bolsa) for _ in range(cant)]
        if self.evento == "enjambre":
            self.pendientes += ["veloz"] * (4 + n) + (["avispa"] * 3 if n >= 6 else [])
        elif self.evento == "asedio":
            self.pendientes += ["ariete"] * 2 + ["artillero"] * 2 + ["sanador"] * 2
        random.shuffle(self.pendientes)
        if n == 5 or n == 8: self.pendientes.append("bruto")
        if n == 10: self.pendientes += ["bruto", "titan"]
        if n > 10:
            if n % 5 == 0: self.pendientes += ["bruto"] * (n // 10)
            if n % 10 == 0: self.pendientes += ["titan"] * (n // 10)
        k = 1 if n < 4 else 2 if n < 8 else 3
        self.bordes = []
        for _ in range(60):
            if len(self.bordes) >= k: break
            tx, ty = random.choice(self.zona_spawn)
            p = (tx * TILE + 16, ty * TILE + 16)
            if all(math.hypot(p[0] - q[0], p[1] - q[1]) > 700 for q in self.bordes):
                self.bordes.append(p)
        if not self.bordes:
            tx, ty = random.choice(self.zona_spawn); self.bordes = [(tx * TILE + 16, ty * TILE + 16)]
        k = len(self.bordes)
        self.t_spawn = 0.0; self.oleada_activa = True; self.t_meteoro = 3.0
        nombre_ev = {"meteoros": "LLUVIA DE METEOROS", "enjambre": "ENJAMBRE", "asedio": "FUERZAS DE ASEDIO"}
        sub = "%d hostiles · %d frentes" % (len(self.pendientes), k)
        if self.evento: sub += " · " + nombre_ev[self.evento]
        self.banner = {"texto": "OLEADA %d" % n, "sub": sub, "t": 3.0}
        self.mensaje("¡OLEADA %d ENTRANTE!" % n, (255, 120, 90)); tocar("oleada")
        if self.evento: self.mensaje("Evento: " + nombre_ev[self.evento].capitalize(), (255, 200, 110))
        mod_ev("al_oleada", n)

    def spawnear(self, tipo, x=None, y=None):
        if x is None or y is None:
            if self.bordes:
                bx, by = random.choice(self.bordes)
            else:
                tx0, ty0 = random.choice(self.zona_spawn)
                bx, by = tx0 * TILE + 16, ty0 * TILE + 16
            vuela = ENEMIGO_TIPO[tipo].get("aire", False)
            for _ in range(14):
                x = clamp(bx + random.uniform(-130, 130), 10, MUNDO_W - 10)
                y = clamp(by + random.uniform(-130, 130), 10, MUNDO_H - 10)
                if vuela or self.alc[int(y // TILE)][int(x // TILE)]: break
            else:
                x, y = bx, by
        self.enemigos.append(Enemigo(tipo, x, y, max(1, self.oleada), self.dif_mult))

    def act_meteoros(self, dt):
        self.t_meteoro -= dt
        if self.t_meteoro > 0: return
        self.t_meteoro = random.uniform(1.0, 2.0)
        if self.edificios and random.random() < 0.7:
            ed = random.choice(list(self.edificios.values()))
            x = ed.x + random.uniform(-40, 40); y = ed.y + random.uniform(-40, 40)
        else:
            x = self.nucleo_x + random.uniform(-260, 260); y = self.nucleo_y + random.uniform(-260, 260)
        for e in self.edificios.values():
            if (e.x - x) ** 2 + (e.y - y) ** 2 <= 46 * 46: e.hp -= 45
        for a in self.aliados:
            if (a.x - x) ** 2 + (a.y - y) ** 2 <= 40 * 40: a.hp -= 25
        for e in self.enemigos:
            if (e.x - x) ** 2 + (e.y - y) ** 2 <= 40 * 40: e.hp -= 25
        self.explosion(x, y, 46); self.shake = max(self.shake, 1.5)

    def act_oleadas(self, dt):
        if self.oleada_activa and self.evento == "meteoros": self.act_meteoros(dt)
        if self.oleada_activa:
            if self.pendientes:
                self.t_spawn -= dt
                while self.pendientes and self.t_spawn <= 0:
                    self.spawnear(self.pendientes.pop(0)); self.t_spawn += 0.5
            elif not self.enemigos:
                self.oleada_activa = False
                self.mensaje("¡Oleada %d superada!" % self.oleada, (130, 255, 150))
                if self.max_ol and self.oleada >= self.max_ol:
                    self.estado = "victoria"; self.registrar_fin(True); mod_ev("al_fin", True)
                else:
                    self.timer_oleada = self.t_oleada_base
                    if STATS.get("autoguardado", True) and not MODO_DEMO[0]: self.guardar_partida(auto=True)
        else:
            if not self.sandbox: self.timer_oleada -= dt
            if self.timer_oleada <= 10.5 < self.timer_oleada + dt and not self.sandbox:
                self.mensaje("Oleada %d en 10 segundos..." % (self.oleada + 1), (255, 200, 120))
            if self.timer_oleada <= 0: self.lanzar_oleada()

    # ------------------------------------------------ física / pathfinding
    def pared(self, x, y, r):
        for px, py in ((x - r, y - r), (x + r, y - r), (x - r, y + r), (x + r, y + r)):
            tx, ty = int(px // TILE), int(py // TILE)
            if 0 <= tx < MAP_W and 0 <= ty < MAP_H and self.mapa[ty][tx] == PARED:
                return True
        return False

    def celda_libre_cercana(self, tx, ty):
        if 0 <= tx < MAP_W and 0 <= ty < MAP_H and self.mapa[ty][tx] != PARED:
            return tx, ty
        for rad in range(1, 9):
            mejor, md = None, float("inf")
            for dy in range(-rad, rad + 1):
                for dx in range(-rad, rad + 1):
                    if max(abs(dx), abs(dy)) != rad: continue
                    nx, ny = tx + dx, ty + dy
                    if 0 <= nx < MAP_W and 0 <= ny < MAP_H and self.mapa[ny][nx] != PARED:
                        d2 = dx * dx + dy * dy
                        if d2 < md: md, mejor = d2, (nx, ny)
            if mejor: return mejor
        return None

    def expulsar(self, e, dt):
        if getattr(e, "aire", False): return
        r = max(3.0, getattr(e, "radio", 10) * 0.5)
        if self.pared(e.x, e.y, r):
            c = self.celda_libre_cercana(int(e.x // TILE), int(e.y // TILE))
            if c:
                cx, cy = c[0] * TILE + 16, c[1] * TILE + 16
                dx, dy = cx - e.x, cy - e.y
                d = math.hypot(dx, dy)
                if d > 0.5:
                    paso = min(d, 340 * dt)
                    e.x += dx / d * paso; e.y += dy / d * paso
                if not getattr(e, "en_pared", False):
                    e.en_pared = True
                    self.chispas(e.x, e.y, (200, 202, 216), 4, 70)
        else:
            e.en_pared = False

    def mover(self, e, dx, dy, dt, vel):
        if getattr(e, "lento", 0) > 0: vel *= 0.45
        nx = clamp(e.x + dx * vel * dt, 10, MUNDO_W - 10)
        ny = clamp(e.y + dy * vel * dt, 10, MUNDO_H - 10)
        if getattr(e, "aire", False):
            e.x, e.y = nx, ny; return
        r = max(4, e.radio * 0.55)
        if not self.pared(nx, e.y, r): e.x = nx
        if not self.pared(e.x, ny, r): e.y = ny

    def linea_libre(self, x0, y0, x1, y1):
        d = math.hypot(x1 - x0, y1 - y0)
        pasos = int(d / 9) + 1
        for i in range(pasos + 1):
            x = x0 + (x1 - x0) * i / pasos
            y = y0 + (y1 - y0) * i / pasos
            tx, ty = int(x // TILE), int(y // TILE)
            if not (0 <= tx < MAP_W and 0 <= ty < MAP_H): return False
            if self.mapa[ty][tx] == PARED: return False
        return True

    def astar(self, x0, y0, x1, y1, max_nodos=2200):
        if not (0 <= x1 < MAP_W and 0 <= y1 < MAP_H): return None
        if self.mapa[y1][x1] == PARED:
            c = self.celda_libre_cercana(x1, y1)
            if not c: return None
            x1, y1 = c
        if not (0 <= x0 < MAP_W and 0 <= y0 < MAP_H) or self.mapa[y0][x0] == PARED:
            c = self.celda_libre_cercana(int(clamp(x0, 0, MAP_W - 1)), int(clamp(y0, 0, MAP_H - 1)))
            if not c: return None
            x0, y0 = c
        if (x0, y0) == (x1, y1): return [(x1, y1)]
        INF = float("inf")
        g = [[INF] * MAP_W for _ in range(MAP_H)]
        padre = [[None] * MAP_W for _ in range(MAP_H)]
        g[y0][x0] = 0
        def h(x, y):
            dx, dy = abs(x - x1), abs(y - y1)
            return 10 * (dx + dy) - 6 * min(dx, dy)
        heap = [(h(x0, y0), 0, x0, y0)]
        exp = 0
        while heap:
            _f, d, x, y = heapq.heappop(heap)
            if d > g[y][x]: continue
            if (x, y) == (x1, y1):
                path = []; cur = (x, y)
                while cur:
                    path.append(cur); cur = padre[cur[1]][cur[0]]
                path.reverse(); return path
            exp += 1
            if exp > max_nodos: return None
            for dx, dy, c in NB8:
                nx, ny = x + dx, y + dy
                if not (0 <= nx < MAP_W and 0 <= ny < MAP_H): continue
                if self.mapa[ny][nx] == PARED: continue
                if dx and dy and (self.mapa[y][nx] == PARED or self.mapa[ny][x] == PARED): continue
                nd = d + c
                if nd < g[ny][nx]:
                    g[ny][nx] = nd; padre[ny][nx] = (x, y)
                    heapq.heappush(heap, (nd + h(nx, ny), nd, nx, ny))
        return None

    def ruta_hasta(self, u, wx, wy):
        tx0, ty0 = int(u.x // TILE), int(u.y // TILE)
        tx1 = int(clamp(wx, 0, MUNDO_W - 1) // TILE)
        ty1 = int(clamp(wy, 0, MUNDO_H - 1) // TILE)
        path = self.astar(tx0, ty0, tx1, ty1)
        if not path:
            u.camino = None; u.camino_dest = None; u.camino_cd = 0.6; return
        pts = [(u.x, u.y)] + [(x * TILE + 16, y * TILE + 16) for x, y in path[1:]]
        if self.mapa[ty1][tx1] != PARED and path[-1] == (tx1, ty1):
            pts[-1] = (wx, wy)
        res = []; ax, ay = u.x, u.y; i = 1
        while i < len(pts):
            j = i
            while (j + 1 < len(pts) and j - i < 10
                   and self.linea_libre(ax, ay, pts[j + 1][0], pts[j + 1][1])):
                j += 1
            res.append(pts[j]); ax, ay = pts[j]; i = j + 1
        u.camino = res; u.camino_dest = (tx1, ty1)
        u.camino_cd = 0.7 + random.random() * 0.4

    def ir_hacia(self, u, wx, wy, dt):
        u.camino_cd -= dt
        dx, dy = wx - u.x, wy - u.y
        d = math.hypot(dx, dy)
        if d < 2: return
        if u.aire or self.linea_libre(u.x, u.y, wx, wy):
            u.camino = None
            self.mover(u, dx / d, dy / d, dt, u.vel)
        else:
            tdest = (int(clamp(wx, 0, MUNDO_W - 1) // TILE),
                     int(clamp(wy, 0, MUNDO_H - 1) // TILE))
            if ((u.camino is None or u.camino_dest != tdest or u.camino_cd <= 0)
                    and self.astar_budget > 0):
                self.astar_budget -= 1
                self.ruta_hasta(u, wx, wy)
            if u.camino:
                while u.camino and math.hypot(u.camino[0][0] - u.x, u.camino[0][1] - u.y) < 14:
                    u.camino.pop(0)
                if u.camino:
                    px, py = u.camino[0]
                    ddx, ddy = px - u.x, py - u.y
                    dd = math.hypot(ddx, ddy)
                    if dd > 0.5:
                        self.mover(u, ddx / dd, ddy / dd, dt, u.vel)
            else:
                self.mover(u, dx / d, dy / d, dt, u.vel)
        mov = math.hypot(u.x - u.px, u.y - u.py)
        if mov < u.vel * dt * 0.25:
            u.stuck += dt
            if u.stuck > 1.2:
                u.camino = None; u.camino_cd = 0.0; u.stuck = 0.4
        else:
            u.stuck = max(0.0, u.stuck - dt * 2)

    # ------------------------------------------------ jugador
    def dano_jugador(self):
        if "mejora_disparo2" in self.tecnologias: return 48
        if "mejora_disparo" in self.tecnologias: return 24
        return 12

    def act_unidad(self, dt):
        u = self.unidad
        if u.muerto:
            u.respawn -= dt
            if u.respawn <= 0:
                u.muerto, u.hp = False, u.hpmax
                u.x, u.y = self.nucleo_x + 34, self.nucleo_y + 26
                self.mensaje("Unidad reconstruida", (140, 230, 160))
            return
        u.px, u.py = u.x, u.y
        tec = pygame.key.get_pressed()
        vx = (1 if tec[pygame.K_d] or tec[pygame.K_RIGHT] else 0) - (1 if tec[pygame.K_a] or tec[pygame.K_LEFT] else 0)
        vy = (1 if tec[pygame.K_s] or tec[pygame.K_DOWN] else 0) - (1 if tec[pygame.K_w] or tec[pygame.K_UP] else 0)
        u.moviendo = bool(vx or vy)
        u.fase += dt * (10 if u.moviendo else 2)
        if vx or vy:
            n = math.hypot(vx, vy)
            sp = 237.0 if "propulsores" in self.tecnologias else 190.0
            nx = clamp(u.x + vx / n * sp * dt, 12, MUNDO_W - 12)
            ny = clamp(u.y + vy / n * sp * dt, 12, MUNDO_H - 12)
            if not self.pared(nx, u.y, 8): u.x = nx
            if not self.pared(u.x, ny, 8): u.y = ny
        self.expulsar(u, dt)
        cerca = math.hypot(u.x - self.nucleo_x, u.y - self.nucleo_y) < 170
        u.hp = min(u.hpmax, u.hp + (6 if cerca else 1.2) * dt)
        u.cd -= dt
        if self.disparando and u.cd <= 0:
            u.cd = 0.22
            ang = math.atan2(self.mouse_mundo[1] - u.y, self.mouse_mundo[0] - u.x)
            self.balas.append(Bala(u.x + math.cos(ang) * 14, u.y + math.sin(ang) * 14,
                                   ang, 560, self.dano_jugador(), (255, 214, 130)))
            tocar("disparo")

    def minar_manual(self, dt):
        activo = pygame.key.get_pressed()[pygame.K_e]
        if (not activo or self.build_mode or self.seleccion or self.inv_abierta
                or self.unidad.muerto or self.menu_ed is not None):
            self.minado_prog, self.minado_tile = 0.0, None; return
        u = self.unidad
        ptx, pty = int(u.x // TILE), int(u.y // TILE)
        mejor, md = None, (TILE * 1.9) ** 2
        for ty in range(pty - 2, pty + 3):
            for tx in range(ptx - 2, ptx + 3):
                if 0 <= tx < MAP_W and 0 <= ty < MAP_H:
                    m = TILE_MINERAL.get(self.mapa[ty][tx])
                    if m:
                        cx, cy = tx * TILE + 16, ty * TILE + 16
                        d2 = (cx - u.x) ** 2 + (cy - u.y) ** 2
                        if d2 < md: md, mejor = d2, (tx, ty, m)
        if mejor is None:
            self.minado_prog, self.minado_tile = 0.0, None; return
        self.minado_tile = mejor
        self.minado_prog += dt / (0.58 if "minado2" in self.tecnologias else 1.15)
        if random.random() < dt * 10:
            self.chispas(mejor[0] * TILE + 16, mejor[1] * TILE + 16, RES_INFO[mejor[2]]["color"], 2, 60)
        if self.minado_prog >= 1.0:
            self.minado_prog = 0.0
            self.nucleo[mejor[2]] += 1; self.minado_manual += 1
            self.prod_acc[mejor[2]] += 1
            self.flotante(u.x, u.y - 16, "+1 " + RES_INFO[mejor[2]]["nombre"], RES_INFO[mejor[2]]["color"])
            tocar("minar")

    # ------------------------------------------------ edificios
    def act_taladro(self, ed, cfg, dt):
        m = TILE_MINERAL.get(self.mapa[ed.ty][ed.tx])
        if not m: return
        ed.giro += dt * (9 if cfg["vel"] <= 0.6 else 5); ed.timer += dt
        if ed.timer >= cfg["vel"]:
            ed.timer -= cfg["vel"]; self.nucleo[m] += 1; self.prod_acc[m] += 1
            self.flotante(ed.x, ed.y - 16, "+1", RES_INFO[m]["color"])
            self.chispas(ed.x, ed.y, RES_INFO[m]["color"], 2, 50)

    def act_maquina(self, ed, cfg, dt):
        ed.giro += dt * 3; ed.timer += dt
        if random.random() < dt * 1.6: self.humo(ed.x - 7, ed.y - 16)
        if ed.timer >= cfg["tproc"]:
            if self.puede_pagar(cfg["entrada"]):
                self.pagar(cfg["entrada"])
                res, cant = cfg["salida"]
                self.nucleo[res] = self.nucleo.get(res, 0) + cant; self.prod_acc[res] += cant
                ed.timer -= cfg["tproc"]; ed.falta = False
                self.humo(ed.x - 7, ed.y - 16, 2)
                self.flotante(ed.x, ed.y - 16, "+%d %s" % (cant, RES_INFO[res]["nombre"]),
                              RES_INFO[res]["color"])
            else:
                ed.timer = cfg["tproc"]; ed.falta = True

    def prioridad_objetivo(self, e, ed, cfg):
        """Puntuación (menor = mejor): cercanía, con preferencia por sanadores, kamikazes, jefes y rematar."""
        d2 = (e.x - ed.x) ** 2 + (e.y - ed.y) ** 2
        f = 1.0
        if e.comp == "apoyo": f *= 0.45
        elif e.kamikaze: f *= 0.6
        elif e.comp == "ranged": f *= 0.8
        if e.hp <= cfg["dano"] * 1.5: f *= 0.7
        dn = (e.x - self.nucleo_x) ** 2 + (e.y - self.nucleo_y) ** 2
        if dn < 220 * 220: f *= 0.6
        return d2 * f

    def act_torreta_esp(self, ed, cfg, dt):
        """Cryo (pulso que ralentiza) e Ignis (lanzallamas en cono)."""
        ed.falta = False; ed.timer -= dt
        r2 = cfg["rango"] ** 2
        en = [e for e in self.enemigos if (e.x - ed.x) ** 2 + (e.y - ed.y) ** 2 <= r2]
        if not en: return
        if "llama" in cfg:
            n = min(en, key=lambda e: (e.x - ed.x) ** 2 + (e.y - ed.y) ** 2)
            obj = math.atan2(n.y - ed.y, n.x - ed.x)
            ed.ang += dif_ang(ed.ang, obj) * min(1.0, 12 * dt)
        if ed.timer > 0: return
        mun = cfg["municion"]
        if self.nucleo.get(mun, 0) <= 0:
            ed.falta = True; ed.timer = 0.25
            if self.alertas["municion"] <= 0:
                self.alertas["municion"] = 12.0
                self.mensaje("¡%s sin munición! Falta %s en el núcleo" %
                             (cfg["nombre"], RES_INFO[mun]["nombre"]), (255, 190, 90))
            return
        self.nucleo[mun] -= 1; ed.timer = cfg["cadencia"]; ed.retro = 4.0
        if "frio" in cfg:
            for e in en:
                e.hp -= cfg["dano"]; e.lento = cfg["frio"]; e.flash = 0.06
            for i in range(14):
                a = i * math.tau / 14
                self.particulas.append(Particula(ed.x, ed.y, math.cos(a) * cfg["rango"] * 1.3,
                                                 math.sin(a) * cfg["rango"] * 1.3, 0.45,
                                                 (150, 215, 255), 3))
        else:
            for e in en:
                a = math.atan2(e.y - ed.y, e.x - ed.x)
                if abs(dif_ang(ed.ang, a)) < 0.5:
                    e.hp -= cfg["dano"]; e.flash = 0.06
            for _ in range(3):
                a = ed.ang + random.uniform(-0.4, 0.4); v = random.uniform(140, 260)
                self.particulas.append(Particula(ed.x + math.cos(ed.ang) * 14, ed.y + math.sin(ed.ang) * 14,
                                                 math.cos(a) * v, math.sin(a) * v, random.uniform(0.2, 0.4),
                                                 random.choice([(255, 170, 70), (255, 110, 50), (255, 220, 130)]),
                                                 random.randint(3, 5)))

    def act_torreta(self, ed, cfg, dt):
        if "frio" in cfg or "llama" in cfg:
            self.act_torreta_esp(ed, cfg, dt); return
        r2 = cfg["rango"] ** 2
        mejor, md = None, None
        for e in self.enemigos:
            if (e.x - ed.x) ** 2 + (e.y - ed.y) ** 2 > r2: continue
            p = self.prioridad_objetivo(e, ed, cfg)
            if md is None or p < md: md, mejor = p, e
        ed.falta = False; ed.timer -= dt
        if mejor is None: return
        # predicción de la posición (los proyectiles viajan a ~470 px/s)
        dist = math.hypot(mejor.x - ed.x, mejor.y - ed.y)
        t = dist / 470.0 if not cfg.get("arco") else 0.0
        px_, py_ = mejor.x + mejor.vx * t, mejor.y + mejor.vy * t
        objetivo = math.atan2(py_ - ed.y, px_ - ed.x)
        ed.ang += dif_ang(ed.ang, objetivo) * min(1.0, 10 * dt)
        if abs(dif_ang(ed.ang, objetivo)) > 0.35 or ed.timer > 0: return
        if self.nucleo.get(cfg["municion"], 0) > 0:
            self.nucleo[cfg["municion"]] -= 1
            ed.timer = cfg["cadencia"]; ed.retro = 5.0
            col = RES_INFO[cfg["municion"]]["color"]
            bx = ed.x + math.cos(ed.ang) * 16; by = ed.y + math.sin(ed.ang) * 16
            if cfg.get("arco"):
                cand = sorted((e for e in self.enemigos
                               if (e.x - ed.x) ** 2 + (e.y - ed.y) ** 2 <= r2),
                              key=lambda e: (e.x - mejor.x) ** 2 + (e.y - mejor.y) ** 2)[:cfg["arco"]]
                px, py = bx, by
                for e in cand:
                    e.hp -= cfg["dano"]; e.flash = 0.1
                    self.rayos.append([(px, py, e.x, e.y), 0.16])
                    self.chispas(e.x, e.y, (150, 210, 255), 3, 60)
                    px, py = e.x, e.y
            elif cfg.get("doble"):
                px, py = -math.sin(ed.ang) * 4, math.cos(ed.ang) * 4
                self.balas.append(Bala(bx + px, by + py, ed.ang, 470, cfg["dano"], col))
                self.balas.append(Bala(bx - px, by - py, ed.ang, 470, cfg["dano"], col))
            elif cfg.get("area"):
                self.balas.append(Bala(bx, by, ed.ang, 380, cfg["dano"], col,
                                       area=cfg["area"], r=6 if cfg["area"] >= 85 else 5))
            else:
                self.balas.append(Bala(bx, by, ed.ang, 470, cfg["dano"], col))
            self.chispas(bx, by, col, 3, 70); tocar("disparo")
        else:
            ed.falta = True; ed.timer = 0.25
            if self.alertas["municion"] <= 0:
                self.alertas["municion"] = 12.0
                self.mensaje("¡%s sin munición! Falta %s en el núcleo" %
                             (cfg["nombre"], RES_INFO[cfg["municion"]]["nombre"]), (255, 190, 90))

    def sitio_salida(self, ed):
        for rad in range(1, 4):
            for dy in range(-rad, rad + 1):
                for dx in range(-rad, rad + 1):
                    if max(abs(dx), abs(dy)) != rad: continue
                    tx, ty = ed.tx + dx, ed.ty + dy
                    if (0 <= tx < MAP_W and 0 <= ty < MAP_H and self.mapa[ty][tx] != PARED
                            and (tx, ty) not in self.edificios):
                        return tx * TILE + 16, ty * TILE + 16
        return None

    def crear_unidad(self, linea, tier, x, y):
        if len(self.aliados) >= MAX_UNIDADES: return None
        self.uid_seq += 1
        u = Aliado(self.uid_seq, linea, tier, x, y)
        self.aliados.append(u); self.unidades_creadas += 1
        return u

    def act_puesto(self, ed, cfg, dt):
        ed.falta = False
        if not ed.cola or not ed.activo: return
        item = ed.cola[0]; L = LINEAS[item["linea"]]
        ed.prog += dt
        if ed.prog >= L["tprod"]:
            if len(self.aliados) >= MAX_UNIDADES:
                ed.prog = L["tprod"]; ed.falta = True; return
            sitio = self.sitio_salida(ed)
            if sitio is None:
                ed.prog = L["tprod"]; ed.falta = True; return
            u = self.crear_unidad(item["linea"], 1, *sitio)
            if u: u.anchor = sitio
            ed.cola.pop(0); ed.prog = 0.0
            self.chispas(ed.x, ed.y, (120, 230, 160), 8); tocar("unidad")

    def act_mejora(self, ed, cfg, dt):
        ed.falta = False
        if not ed.activo: return
        N = cfg["tier"]
        if ed.almacen:
            ed.tprog += dt
            if ed.tprog >= tiempo_mejora(N):
                sitio = self.sitio_salida(ed)
                if sitio is None: ed.falta = True; return
                u = self.crear_unidad(ed.almacen[0], N, *sitio)
                if u is None: ed.falta = True; return
                u.anchor = sitio
                self.max_tier = max(self.max_tier, N)
                ed.almacen = None; ed.tprog = 0.0
                self.chispas(ed.x, ed.y, TIER_COL[N - 1], 14, 130)
                self.flotante(ed.x, ed.y - 20, "¡T%d!" % N, TIER_COL[N - 1]); tocar("mejora")
            return
        mejor, md = None, 100 * 100
        for u in self.aliados:
            if u.tier != N - 1: continue
            d2 = (u.x - ed.x) ** 2 + (u.y - ed.y) ** 2
            if d2 < md: md, mejor = d2, u
        if mejor is None: return
        costo = costo_mejora(mejor.linea, N)
        if not self.puede_pagar(costo):
            ed.falta = True; return
        self.pagar(costo)
        ed.almacen = (mejor.linea, N); ed.tprog = 0.0
        self.sel_unidades.discard(mejor.uid)
        self.aliados.remove(mejor)
        self.chispas(ed.x, ed.y, (140, 220, 255), 8)

    def act_edificios(self, dt):
        for ed in self.edificios.values():
            ed.retro = max(0.0, ed.retro - 24 * dt)
            cfg = EDIFICIOS[ed.tipo]
            if "vel" in cfg: self.act_taladro(ed, cfg, dt)
            elif "entrada" in cfg: self.act_maquina(ed, cfg, dt)
            elif "municion" in cfg: self.act_torreta(ed, cfg, dt)
            elif "lineas" in cfg: self.act_puesto(ed, cfg, dt)
            elif "tier" in cfg: self.act_mejora(ed, cfg, dt)
            elif "reparar" in cfg: self.act_reparador(ed, cfg, dt)
            elif "domo" in cfg:
                ed.flash_esc = max(0.0, ed.flash_esc - dt * 3)
                ed.escudo = min(cfg["domo"]["escudo"], ed.escudo + cfg["domo"]["regen"] * dt)
        for k in list(self.edificios.keys()):
            ed = self.edificios[k]
            if ed.hp <= 0:
                self.desmantelar(k, ed, False)
                self.explosion(ed.x, ed.y, 30)
                self.mensaje(EDIFICIOS[ed.tipo]["nombre"] + " destruido", (255, 120, 90))

    # ------------------------------------------------ aliados
    def disparar_aliado(self, u, objetivo):
        ang = math.atan2(objetivo.y - u.y, objetivo.x - u.x)
        u.ang = ang; u.cd = u.cad
        area = 30 + 8 * (u.tier - 4) if (u.linea == "gt" and u.tier >= 4) else 0
        if u.linea == "gc": area = 36 + 9 * u.tier
        bx = u.x + math.cos(ang) * (u.radio + 4); by = u.y + math.sin(ang) * (u.radio + 4)
        self.balas.append(Bala(bx, by, ang, 500, u.dano, u.color, area=area, r=3 + u.tier // 2))
        if u.linea == "at" and u.tier >= 5:
            px, py = -math.sin(ang) * 5, math.cos(ang) * 5
            self.balas.append(Bala(bx + px, by + py, ang, 500, u.dano * 0.6, u.color))
        self.chispas(bx, by, u.color, 2, 60)

    def amenaza_cerca(self, u, r):
        r2 = r * r; n = None; md = r2
        for e in self.enemigos:
            d2 = (e.x - u.x) ** 2 + (e.y - u.y) ** 2
            if d2 < md: md, n = d2, e
        return n

    def act_aliado(self, u, dt):
        u.cd -= dt; u.fase += dt * 4; u.heal_obj = None
        u.px, u.py = u.x, u.y
        frac = u.hp / u.hpmax
        # retirada: con poca vida se vuelve hacia el núcleo (o reparadores) hasta recuperarse
        if self.postura != 3:
            if frac < 0.28 and not u.retira and u.clase == "ataque": u.retira = True
            elif u.retira and frac > 0.65: u.retira = False
        if u.clase == "apoyo":
            mejor, mf, mx, my = None, 1.0, 0, 0
            for o in self.aliados:
                if o is u: continue
                f = o.hp / o.hpmax
                if f < mf and (o.x - u.x) ** 2 + (o.y - u.y) ** 2 <= u.rango ** 2:
                    mejor, mf, mx, my = o, f, o.x, o.y
            p = self.unidad
            if not p.muerto and p.hp / p.hpmax < mf and \
                    (p.x - u.x) ** 2 + (p.y - u.y) ** 2 <= u.rango ** 2:
                mejor, mf, mx, my = p, p.hp / p.hpmax, p.x, p.y
            if u.tier >= 3:
                for ed in self.edificios.values():
                    f = ed.hp / ed.hpmax
                    if f < mf and (ed.x - u.x) ** 2 + (ed.y - u.y) ** 2 <= u.rango ** 2:
                        mejor, mf, mx, my = ed, f, ed.x, ed.y
            if mejor is not None:
                factor = 0.6 if isinstance(mejor, Edificio) else 1.0
                mejor.hp = min(mejor.hpmax, mejor.hp + u.cura * factor * dt)
                u.heal_obj = (mx, my)
                if random.random() < dt * 6:
                    self.chispas(mx, my, (110, 230, 140), 1, 40)
            # huye de los enemigos cercanos, manteniéndose cerca del grupo
            amen = self.amenaza_cerca(u, 95)
            if amen is not None and not u.orden:
                d = math.hypot(u.x - amen.x, u.y - amen.y) or 1.0
                self.mover(u, (u.x - amen.x) / d, (u.y - amen.y) / d, dt, u.vel)
                return
            if u.orden:
                if math.hypot(u.orden["x"] - u.x, u.orden["y"] - u.y) > 30:
                    self.ir_hacia(u, u.orden["x"], u.orden["y"], dt)
            else:
                # sigue al aliado de ataque herido más cercano; si no hay, a ti o al núcleo
                cx, cy = (self.unidad.x, self.unidad.y) if not self.unidad.muerto \
                    else (self.nucleo_x, self.nucleo_y)
                herido = None; md = 360 * 360
                for o in self.aliados:
                    if o is u or o.clase != "ataque" or o.hp >= o.hpmax * 0.8: continue
                    d2 = (o.x - u.x) ** 2 + (o.y - u.y) ** 2
                    if d2 < md: md, herido = d2, o
                if herido is not None: cx, cy = herido.x, herido.y
                a = u.idx * 1.7 + self.tiempo * 0.4
                tx, ty = cx + math.cos(a) * 46, cy + math.sin(a) * 46
                if math.hypot(tx - u.x, ty - u.y) > 16:
                    self.ir_hacia(u, tx, ty, dt)
            return
        objetivo = None
        if u.orden and u.orden["tipo"] == "atacar":
            obj = u.orden.get("obj")
            if obj is not None and obj.hp > 0 and obj in self.enemigos:
                objetivo = obj
            else:
                u.orden = {"x": u.orden["x"], "y": u.orden["y"], "tipo": "mover", "obj": None}
        ext = 130 if self.postura == 0 else 40
        if objetivo is None:
            md = None
            for e in self.enemigos:
                d2 = (e.x - u.x) ** 2 + (e.y - u.y) ** 2
                if d2 > (u.rango + ext) ** 2: continue
                # prioriza sanadores y amenazas cercanas al núcleo
                f = 0.5 if e.comp == "apoyo" else 1.0
                p = d2 * f
                if md is None or p < md: md, objetivo = p, e
        if u.retira and not u.orden:
            if objetivo is not None:
                d = math.hypot(objetivo.x - u.x, objetivo.y - u.y)
                u.ang = math.atan2(objetivo.y - u.y, objetivo.x - u.x)
                if d <= u.rango and u.cd <= 0: self.disparar_aliado(u, objetivo)
            if math.hypot(self.nucleo_x - u.x, self.nucleo_y - u.y) > 70:
                self.ir_hacia(u, self.nucleo_x, self.nucleo_y, dt)
            return
        if objetivo is not None:
            d = math.hypot(objetivo.x - u.x, objetivo.y - u.y)
            u.ang = math.atan2(objetivo.y - u.y, objetivo.x - u.x)
            persigue = u.orden is None or u.orden["tipo"] == "atacar"
            a_dist = u.rango >= 150 and not u.aire
            if a_dist and d < u.rango * 0.4 and not ENEMIGO_TIPO[objetivo.tipo].get("boss") and persigue:
                # a distancia: retrocede para seguir disparando (kiting)
                self.mover(u, (u.x - objetivo.x) / (d or 1), (u.y - objetivo.y) / (d or 1), dt, u.vel * 0.8)
            elif persigue and d > u.rango * 0.8:
                if self.postura == 0 or u.orden is not None or d < u.rango + 60:
                    self.ir_hacia(u, objetivo.x, objetivo.y, dt)
            if d <= u.rango and u.cd <= 0:
                self.disparar_aliado(u, objetivo)
            if persigue: return
        if u.orden:
            if math.hypot(u.orden["x"] - u.x, u.orden["y"] - u.y) > 32:
                self.ir_hacia(u, u.orden["x"], u.orden["y"], dt)
        else:
            if self.postura == 2 and not self.unidad.muerto:
                a = u.idx * 1.9
                ax, ay = self.unidad.x + math.cos(a) * 70, self.unidad.y + math.sin(a) * 70
            else:
                ax, ay = u.anchor
            if math.hypot(ax - u.x, ay - u.y) > 30:
                self.ir_hacia(u, ax, ay, dt)

    def act_aliados(self, dt):
        for u in self.aliados:
            self.act_aliado(u, dt)
        al = self.aliados
        for i in range(len(al)):
            for j in range(i + 1, len(al)):
                a, b = al[i], al[j]
                dx, dy = b.x - a.x, b.y - a.y
                m = a.radio + b.radio
                d2 = dx * dx + dy * dy
                if 0 < d2 < m * m:
                    d = math.sqrt(d2); f = (m - d) / d * 0.4
                    a.x -= dx * f; a.y -= dy * f; b.x += dx * f; b.y += dy * f
        for u in self.aliados[:]:
            self.expulsar(u, dt)
            if u.hp <= 0:
                self.aliados.remove(u); self.sel_unidades.discard(u.uid)
                self.explosion(u.x, u.y, u.radio + 10)
                self.mensaje("Unidad perdida: " + u.nombre, (255, 150, 110))

    # ------------------------------------------------ mando
    def unidades_rect(self, x0, y0, x1, y1):
        x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1)
        return {u.uid for u in self.aliados if x0 <= u.x <= x1 and y0 <= u.y <= y1}

    def emitir_orden(self, wx, wy):
        if not self.sel_unidades: return
        obj, md = None, 48 * 48
        for e in self.enemigos:
            d2 = (e.x - wx) ** 2 + (e.y - wy) ** 2
            if d2 < md: md, obj = d2, e
        tipo = "atacar" if obj else "mover"
        for u in self.aliados:
            if u.uid in self.sel_unidades:
                u.orden = {"x": wx, "y": wy, "tipo": tipo, "obj": obj}
                u.camino = None; u.camino_cd = 0.0
        self.marcadores.append({"x": wx, "y": wy, "tipo": tipo, "t": 8.0})
        tocar("mando")

    POSTURAS = [("AGRESIVA", "Persiguen a los enemigos lejos", (255, 130, 100)),
                ("DEFENSIVA", "Sólo atacan lo que se acerca", (120, 200, 255)),
                ("SÍGUEME", "Escoltan a tu unidad", (130, 230, 160))]

    def ciclar_postura(self):
        self.postura = (self.postura + 1) % 3
        n, d, _c = self.POSTURAS[self.postura]
        self.mensaje("Postura de tropas: %s · %s" % (n, d), (170, 205, 235)); tocar("click")

    def limpiar_ordenes(self):
        for u in self.aliados:
            u.orden = None; u.camino = None
        self.sel_unidades.clear(); self.marcadores.clear()
        self.mensaje("Tropas liberadas (IA por defecto)", (170, 200, 230))

    # ------------------------------------------------ enemigos
    def atacar_ed(self, e, ed):
        if e.cd <= 0:
            e.cd = 0.9; ed.hp -= e.dano * e.asedio
            self.chispas(ed.x, ed.y, (255, 180, 110), 5)

    def ia_sanador(self, e, dt):
        e.heal_t -= dt
        if e.heal_t > 0: return
        e.heal_t = 0.25
        r2 = 125 * 125
        for o in self.enemigos:
            if o is e or o.hp >= o.hpmax: continue
            if (o.x - e.x) ** 2 + (o.y - e.y) ** 2 <= r2:
                o.hp = min(o.hpmax, o.hp + e.cura * 0.25 * (1 + o.hpmax / 400.0))
                self.chispas(o.x, o.y, (120, 232, 160), 1, 40)

    def ia_onda(self, e, dt):
        """Titán: onda de choque periódica que daña estructuras y tropas cercanas."""
        e.t_onda -= dt
        if e.t_onda > 0: return
        R_ = e.onda; r2 = R_ * R_
        golpeo = False
        for ed in self.edificios.values():
            if (ed.x - e.x) ** 2 + (ed.y - e.y) ** 2 <= r2: ed.hp -= e.dano * 1.2; golpeo = True
        for a in self.aliados:
            if (a.x - e.x) ** 2 + (a.y - e.y) ** 2 <= r2: a.hp -= e.dano * 0.7; golpeo = True
        p = self.unidad
        if not p.muerto and (p.x - e.x) ** 2 + (p.y - e.y) ** 2 <= r2: p.hp -= e.dano * 0.5; golpeo = True
        if (self.nucleo_x - e.x) ** 2 + (self.nucleo_y - e.y) ** 2 <= (R_ + 30) ** 2:
            self.dano_nucleo(e.dano * 0.8); golpeo = True
        if golpeo:
            e.t_onda = 5.0; self.shake = max(self.shake, 4.0)
            for i in range(30):
                a = i * math.tau / 30
                self.particulas.append(Particula(e.x, e.y, math.cos(a) * R_ * 2.2, math.sin(a) * R_ * 2.2,
                                                 0.5, (255, 140, 80), 4))
        else:
            e.t_onda = 0.5

    def ia_bombardero(self, e, dt):
        """Vuela hacia la estructura valiosa más cercana (torretas > producción > resto) y la bombardea."""
        mejor, md = None, None
        for ed in self.edificios.values():
            cfg = EDIFICIOS[ed.tipo]
            w = 0.5 if "municion" in cfg else 0.8 if cfg.get("cat") in ("rec", "ind") else 1.0
            d2 = ((ed.x - e.x) ** 2 + (ed.y - e.y) ** 2) * w
            if md is None or d2 < md: md, mejor = d2, ed
        tx, ty = (mejor.x, mejor.y) if mejor else (self.nucleo_x, self.nucleo_y)
        d = math.hypot(tx - e.x, ty - e.y) or 1.0
        if d > 18:
            self.mover(e, (tx - e.x) / d, (ty - e.y) / d, dt, e.vel)
        elif e.cd <= 0:
            e.cd = 1.5; R_ = 62
            for ed in self.edificios.values():
                if (ed.x - e.x) ** 2 + (ed.y - e.y) ** 2 <= R_ * R_: ed.hp -= e.dano
            for a in self.aliados:
                if (a.x - e.x) ** 2 + (a.y - e.y) ** 2 <= R_ * R_: a.hp -= e.dano * 0.6
            if (self.nucleo_x - e.x) ** 2 + (self.nucleo_y - e.y) ** 2 <= (R_ + 28) ** 2: self.dano_nucleo(e.dano * 0.7)
            self.explosion(e.x, e.y, 34)

    def ia_ranged(self, e, dt, dn2):
        """Artilleros/escupidores: eligen el mejor blanco (torretas > tropas > resto), predicen el movimiento
        y retroceden si les molestan de cerca."""
        r2 = e.rango * e.rango
        mejor, md, kind = None, None, None
        for ed in self.edificios.values():
            d2 = (ed.x - e.x) ** 2 + (ed.y - e.y) ** 2
            if d2 > r2: continue
            w = 0.5 if "municion" in EDIFICIOS[ed.tipo] else 0.8 if "reparar" in EDIFICIOS[ed.tipo] else 1.0
            if md is None or d2 * w < md: md, mejor, kind = d2 * w, ed, "ed"
        for a in self.aliados:
            d2 = (a.x - e.x) ** 2 + (a.y - e.y) ** 2
            if d2 <= r2 and (md is None or d2 * 0.75 < md): md, mejor, kind = d2 * 0.75, a, "u"
        p = self.unidad
        if not p.muerto:
            d2 = (p.x - e.x) ** 2 + (p.y - e.y) ** 2
            if d2 <= r2 and (md is None or d2 * 0.9 < md): md, mejor, kind = d2 * 0.9, p, "u"
        core = dn2 < r2
        if mejor is None and not core:
            self.paso_campo(e, dt); return
        if e.cdd <= 0:
            e.cdd = e.cad
            if mejor is not None:
                tx, ty = mejor.x, mejor.y
                if kind == "u":
                    t = math.hypot(tx - e.x, ty - e.y) / 240.0
                    tx += (mejor.x - mejor.px) / max(dt, 1e-3) * t * 0.7
                    ty += (mejor.y - mejor.py) / max(dt, 1e-3) * t * 0.7
            else:
                tx, ty = self.nucleo_x, self.nucleo_y
            self.balas_e.append(BalaE(e.x, e.y, math.atan2(ty - e.y, tx - e.x), 240, e.dano))
        # retrocede si una tropa/jugador se acerca demasiado
        cerca = None; mc = (e.rango * 0.35) ** 2
        for a in self.aliados:
            d2 = (a.x - e.x) ** 2 + (a.y - e.y) ** 2
            if d2 < mc: mc, cerca = d2, a
        if cerca is not None:
            d = math.hypot(e.x - cerca.x, e.y - cerca.y) or 1.0
            self.mover(e, (e.x - cerca.x) / d, (e.y - cerca.y) / d, dt, e.vel * 0.7)

    def paso_campo(self, e, dt):
        tx, ty = int(e.x // TILE), int(e.y // TILE)
        d = None
        if self.campo and 0 <= tx < MAP_W and 0 <= ty < MAP_H:
            d = self.campo[ty][tx]
        if d:
            ed = self.edificios.get((tx + d[0], ty + d[1])) or self.edificios.get((tx, ty))
            if ed and math.hypot(ed.x - e.x, ed.y - e.y) < e.radio + 24:
                self.atacar_ed(e, ed); return
            n = math.hypot(d[0], d[1])
            self.mover(e, d[0] / n, d[1] / n, dt, e.vel)
        else:
            ang = math.atan2(self.nucleo_y - e.y, self.nucleo_x - e.x) + math.sin(e.fase) * 0.12
            self.mover(e, math.cos(ang), math.sin(ang), dt, e.vel)

    def act_enemigos(self, dt):
        u = self.unidad
        for e in self.enemigos[:]:
            e.cd -= dt; e.cdj -= dt; e.cdd -= dt; e.fase += dt * 3; e.flash = max(0.0, e.flash - dt)
            e.lento = max(0.0, e.lento - dt)
            e.vx = (e.x - e.px) / max(dt, 1e-3); e.vy = (e.y - e.py) / max(dt, 1e-3)
            e.px, e.py = e.x, e.y
            if e.cura > 0: self.ia_sanador(e, dt)
            if e.onda: self.ia_onda(e, dt)
            dn2 = (e.x - self.nucleo_x) ** 2 + (e.y - self.nucleo_y) ** 2
            atacando_nucleo = dn2 <= 40 * 40
            if not e.aire:
                e.t_ref += dt
                if e.t_ref >= 20.0:
                    e.t_ref = 0.0
                    dnow = math.sqrt(dn2)
                    if e.d_ref is not None and dnow > e.d_ref - 40 and dnow > 260 \
                            and not self.cerca_edificio(e, 130):
                        e.hp = 0; e.perdido = True
                    e.d_ref = dnow
            if e.kamikaze and not e.aire:
                hit = atacando_nucleo
                if not hit:
                    etx, ety = int(e.x // TILE), int(e.y // TILE)
                    for oy in (-1, 0, 1):
                        for ox in (-1, 0, 1):
                            b = self.edificios.get((etx + ox, ety + oy))
                            if b and (b.x - e.x) ** 2 + (b.y - e.y) ** 2 < (e.radio + 22) ** 2:
                                hit = True
                if not hit and not u.muerto and (u.x - e.x) ** 2 + (u.y - e.y) ** 2 < (e.radio + 16) ** 2:
                    hit = True
                if not hit:
                    for a in self.aliados:
                        if (a.x - e.x) ** 2 + (a.y - e.y) ** 2 < (e.radio + a.radio + 4) ** 2:
                            hit = True; break
                if hit:
                    self.detonar(e); continue
            if e.comp == "bomber":
                self.ia_bombardero(e, dt)
            elif e.aire:
                objetivo, md, kind = None, 700 * 700, None
                for ed in self.edificios.values():
                    if "municion" not in EDIFICIOS[ed.tipo]: continue
                    d2 = (ed.x - e.x) ** 2 + (ed.y - e.y) ** 2
                    if d2 < md: md, objetivo, kind = d2, ed, "ed"
                for a in self.aliados:
                    d2 = (a.x - e.x) ** 2 + (a.y - e.y) ** 2
                    if d2 < md: md, objetivo, kind = d2, a, "u"
                if not u.muerto:
                    d2 = (u.x - e.x) ** 2 + (u.y - e.y) ** 2
                    if d2 < md: md, objetivo, kind = d2, u, "u"
                if objetivo is not None:
                    d = math.sqrt(md)
                    if kind == "ed" and d < e.radio + 18:
                        self.atacar_ed(e, objetivo)
                    elif kind == "u" and d < e.radio + 14:
                        if e.cdj <= 0:
                            e.cdj = 0.75; objetivo.hp -= e.dano
                            self.chispas(objetivo.x, objetivo.y, (255, 150, 120), 5)
                    else:
                        self.mover(e, (objetivo.x - e.x) / d, (objetivo.y - e.y) / d, dt, e.vel)
                elif atacando_nucleo:
                    if e.cd <= 0:
                        e.cd = 0.9; self.dano_nucleo(e.dano)
                        self.chispas(self.nucleo_x, self.nucleo_y, (255, 120, 90), 6)
                else:
                    d = math.sqrt(dn2)
                    self.mover(e, (self.nucleo_x - e.x) / d, (self.nucleo_y - e.y) / d, dt, e.vel)
            elif atacando_nucleo:
                if e.cd <= 0:
                    e.cd = 0.9; self.dano_nucleo(e.dano)
                    self.chispas(self.nucleo_x, self.nucleo_y, (255, 120, 90), 6)
            elif e.comp == "economia":
                objetivo, md = None, float("inf")
                for ed in self.edificios.values():
                    if EDIFICIOS[ed.tipo].get("cat") not in ("rec", "ind"): continue
                    d2 = (ed.x - e.x) ** 2 + (ed.y - e.y) ** 2
                    if d2 < md: md, objetivo = d2, ed
                if objetivo is None:
                    self.paso_campo(e, dt)
                else:
                    d = math.sqrt(md)
                    if d < e.radio + 20:
                        self.atacar_ed(e, objetivo)
                    else:
                        self.ir_hacia(e, objetivo.x, objetivo.y, dt)
                        if e.camino is None and e.camino_cd > 0:
                            e.sin_ruta += 1
                            if e.sin_ruta > 3: e.comp = "nucleo"; e.sin_ruta = 0
                        else:
                            e.sin_ruta = 0
            elif e.comp == "ranged":
                self.ia_ranged(e, dt, dn2)
            else:
                self.paso_campo(e, dt)
            if not u.muerto:
                d2 = (e.x - u.x) ** 2 + (e.y - u.y) ** 2
                if d2 < (e.radio + 13) ** 2 and e.cdj <= 0:
                    e.cdj = 0.75; u.hp -= e.dano
                    self.chispas(u.x, u.y, (255, 150, 120), 6)
            for a in self.aliados:
                d2 = (e.x - a.x) ** 2 + (e.y - a.y) ** 2
                if d2 < (e.radio + a.radio) ** 2 and e.cdj <= 0:
                    e.cdj = 0.75; a.hp -= e.dano
                    self.chispas(a.x, a.y, (255, 150, 120), 4); break
        en = self.enemigos
        for i in range(len(en)):
            for j in range(i + 1, len(en)):
                a, b = en[i], en[j]
                dx, dy = b.x - a.x, b.y - a.y
                m = a.radio + b.radio
                d2 = dx * dx + dy * dy
                if 0 < d2 < m * m:
                    d = math.sqrt(d2); f = (m - d) / d * 0.5
                    a.x -= dx * f; a.y -= dy * f; b.x += dx * f; b.y += dy * f
        for e in self.enemigos[:]:
            self.expulsar(e, dt)
            if e.hp <= 0 and e.perdido:
                self.enemigos.remove(e); continue
            if e.hp <= 0:
                self.enemigos.remove(e); self.muertes += 1
                if not MODO_DEMO[0]: STATS["muertes_total"] = STATS.get("muertes_total", 0) + 1
                self.explosion(e.x, e.y, e.radio + 14)
                botin = ENEMIGO_TIPO[e.tipo]["botin"]
                for r, c in botin.items():
                    self.nucleo[r] = self.nucleo.get(r, 0) + c
                self.flotante(e.x, e.y, "+recursos", RES_INFO[next(iter(botin))]["color"])
                if ENEMIGO_TIPO[e.tipo].get("boss"):
                    self.jefes_muertos += 1
                    for _ in range(3):
                        self.enemigos.append(Enemigo("drone", e.x + random.uniform(-24, 24),
                                                     e.y + random.uniform(-24, 24),
                                                     self.oleada, self.dif_mult))
                mod_ev("al_muerte", e.tipo, e.x, e.y)
        if u.hp <= 0 and not u.muerto:
            u.muerto, u.respawn = True, 4.0
            self.explosion(u.x, u.y, 40)
            self.mensaje("Unidad destruida. Reconstruyendo...", (255, 130, 100))

    # ------------------------------------------------ proyectiles
    def act_balas(self, dt):
        for b in self.balas[:]:
            b.x += b.vx * dt; b.y += b.vy * dt; b.vida -= dt
            muerta = b.vida <= 0 or not (0 <= b.x < MUNDO_W and 0 <= b.y < MUNDO_H)
            if not muerta and self.mapa[int(b.y // TILE)][int(b.x // TILE)] == PARED:
                muerta = True; self.chispas(b.x, b.y, (120, 125, 140), 2, 50)
            if not muerta:
                for e in self.enemigos:
                    if (e.x - b.x) ** 2 + (e.y - b.y) ** 2 <= (e.radio + b.r + 2) ** 2:
                        if b.area > 0:
                            self.explosion(b.x, b.y, b.area, b.dano)
                        else:
                            e.hp -= b.dano; e.flash = 0.1; self.chispas(b.x, b.y, b.color, 3)
                        muerta = True; break
            if muerta: self.balas.remove(b)

    def act_balas_e(self, dt):
        u = self.unidad
        domos = [ed for ed in self.edificios.values() if "domo" in EDIFICIOS[ed.tipo] and ed.escudo > 0] \
            if self.balas_e else []
        for b in self.balas_e[:]:
            b.x += b.vx * dt; b.y += b.vy * dt; b.vida -= dt
            muerta = b.vida <= 0 or not (0 <= b.x < MUNDO_W and 0 <= b.y < MUNDO_H)
            if not muerta and domos:
                for dm in domos:
                    rd = EDIFICIOS[dm.tipo]["domo"]["radio"]
                    if dm.escudo > 0 and (b.x - dm.x) ** 2 + (b.y - dm.y) ** 2 <= rd * rd:
                        dm.escudo -= b.dano; dm.flash_esc = 1.0
                        self.chispas(b.x, b.y, (130, 200, 255), 3, 70); muerta = True; break
            if not muerta:
                tx, ty = int(b.x // TILE), int(b.y // TILE)
                if self.mapa[ty][tx] == PARED:
                    muerta = True
                else:
                    ed = self.edificios.get((tx, ty))
                    if ed:
                        ed.hp -= b.dano; self.chispas(b.x, b.y, (255, 140, 90), 3); muerta = True
                    elif (b.x - self.nucleo_x) ** 2 + (b.y - self.nucleo_y) ** 2 < 28 * 28:
                        self.dano_nucleo(b.dano); self.chispas(b.x, b.y, (255, 120, 90), 4); muerta = True
                    elif not u.muerto and (b.x - u.x) ** 2 + (b.y - u.y) ** 2 < 14 * 14:
                        u.hp -= b.dano; self.chispas(u.x, u.y, (255, 150, 120), 4); muerta = True
                    else:
                        for a in self.aliados:
                            if (b.x - a.x) ** 2 + (b.y - a.y) ** 2 < (a.radio + 3) ** 2:
                                a.hp -= b.dano; self.chispas(a.x, a.y, (255, 150, 120), 4)
                                muerta = True; break
            if muerta: self.balas_e.remove(b)

    # ------------------------------------------------ actualización
    def actualizar(self, dt):
        self.tiempo += dt
        self.zoom += (self.zoom_obj - self.zoom) * min(1.0, 12 * dt)
        self.vw, self.vh = int(ANCHO / self.zoom), int(ALTO / self.zoom)
        u = self.unidad
        mx, my = raton()
        if self.cam_fx is None: self.cam_fx, self.cam_fy = u.x, u.y
        if self.estado == "menu":
            ax, ay = self.cam_demo
        else:
            ax = u.x + (mx - ANCHO / 2) / self.zoom * 0.22
            ay = u.y + (my - ALTO / 2) / self.zoom * 0.22
        kc = min(1.0, 7 * dt)
        self.cam_fx += (ax - self.cam_fx) * kc; self.cam_fy += (ay - self.cam_fy) * kc
        sh = self.shake if (STATS.get("sacudida", True) and self.estado != "menu") else 0.0
        shx = random.uniform(-1, 1) * sh; shy = random.uniform(-1, 1) * sh
        self.camx = int(clamp(self.cam_fx - self.vw / 2 + shx, 0, MUNDO_W - self.vw))
        self.camy = int(clamp(self.cam_fy - self.vh / 2 + shy, 0, MUNDO_H - self.vh))
        self.mouse_mundo = (self.camx + mx / self.zoom, self.camy + my / self.zoom)
        if self.pausa or self.dev["abierta"]: return
        for m in self.mensajes[:]:
            m[2] -= dt
            if m[2] <= 0: self.mensajes.remove(m)
        for mk in self.marcadores[:]:
            mk["t"] -= dt
            if mk["t"] <= 0: self.marcadores.remove(mk)
        if self.banner:
            self.banner["t"] -= dt
            if self.banner["t"] <= 0: self.banner = None
        self.act_particulas(dt)
        self.act_meta(dt)
        if self.estado == "menu":
            self.act_demo(dt); self.act_menu(dt); return
        if self.estado == "intro":
            self.intro_t = min(self.intro_t + dt, 3.0) if not self.listo else self.intro_t + dt
            if 2.1 < self.intro_t < 3.0 and random.random() < 0.5:
                self.chispas(self.nucleo_x + random.uniform(-20, 20), self.nucleo_y + 18,
                             (180, 170, 150), 2, 120)
            if self.intro_t >= 3.0 and self.listo:
                self.estado = "jugando"
                self.mensaje("Núcleo desplegado. Sigue los OBJETIVOS de la izquierda.", (140, 220, 255))
                self.mensaje("I: árbol tecnológico — solo las raíces están abiertas.", (205, 210, 220))
            return
        if self.estado != "jugando": return
        self.astar_budget = 8
        mpos = raton()
        bloqueado = (self.build_mode or self.modo_mando() or self.inv_abierta
                     or self.menu_ed is not None or self.en_ui(mpos) or u.muerto)
        self.disparando = pygame.mouse.get_pressed()[0] and not bloqueado
        self.act_campo(dt)
        self.act_unidad(dt)
        self.minar_manual(dt)
        self.act_edificios(dt)
        self.act_oleadas(dt)
        self.act_enemigos(dt)
        self.act_aliados(dt)
        self.act_balas(dt)
        self.act_balas_e(dt)
        self.cd_cons -= dt
        if (pygame.mouse.get_pressed()[0] and self.build_mode and self.seleccion
                and not self.inv_abierta and self.menu_ed is None
                and not self.en_ui(mpos) and self.cd_cons <= 0):
            self.intentar_construir(); self.cd_cons = 0.22
        mod_ev("por_tick", dt)
        if self.nucleo_hp <= 0:
            self.nucleo_hp = 0; self.estado = "gameover"; self.registrar_fin(False)
            self.explosion(self.nucleo_x, self.nucleo_y, 120)
            mod_ev("al_fin", False)

    # ------------------------------------------------ entrada
    def eventos(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                guardar_stats(); pygame.quit(); sys.exit()
            elif ev.type == pygame.KEYDOWN:
                self.tecla(ev.key, getattr(ev, "unicode", ""))
            elif ev.type == getattr(pygame, "WINDOWFOCUSLOST", -1) and self.estado == "jugando":
                self.pausa = True
            elif ev.type == pygame.MOUSEWHEEL:
                if self.dev["abierta"]:
                    tab = self.dev["tab"]
                    if tab == 0: self.dev["scroll"] = max(0, self.dev["scroll"] - ev.y * 40)
                    elif tab == 1: self.dev["scroll_api"] = max(0, self.dev["scroll_api"] - ev.y * 3)
                    else: self.dev["scroll_log"] = max(0, self.dev["scroll_log"] - ev.y * 3)
                elif not self.inv_abierta and self.estado != "menu":
                    self.zoom_obj = clamp(self.zoom_obj * (1.12 ** ev.y), self.zmin, ZOOM_MAX)
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                if ev.button == 4: self.zoom_obj = clamp(self.zoom_obj * 1.12, self.zmin, ZOOM_MAX)
                elif ev.button == 5: self.zoom_obj = clamp(self.zoom_obj / 1.12, self.zmin, ZOOM_MAX)
                elif ev.button == 1: self.click_izq(a_logico(ev.pos))
                elif ev.button == 3: self.click_der(a_logico(ev.pos))
            elif ev.type == pygame.MOUSEBUTTONUP:
                if ev.button == 1: self.soltar_izq(a_logico(ev.pos))
            elif ev.type == pygame.MOUSEMOTION:
                if self.arrastre:
                    self.arrastre["ex"], self.arrastre["ey"] = a_logico(ev.pos)

    def tecla(self, k, uni=""):
        if k == pygame.K_F11:
            self.alternar_pantalla_completa(); return
        if self.dev["abierta"]:
            self.dev_tecla(k, uni); return
        if self.estado == "menu":
            self.tecla_menu(k, uni); return
        if k == pygame.K_ESCAPE:
            if self.menu_ed is not None: self.menu_ed = None
            elif self.inv_abierta: self.inv_abierta = False
            elif self.ayuda: self.ayuda = False
            elif self.build_mode: self.build_mode = False; self.seleccion = None
            elif self.sel_unidades: self.sel_unidades.clear()
            elif self.estado == "jugando": self.pausa = not self.pausa
            elif self.estado in ("gameover", "victoria"): self.ir_al_menu()
            return
        if k == pygame.K_TAB and self.estado != "intro":
            self.dev["abierta"] = True; return
        if k == pygame.K_h:
            self.ayuda = not self.ayuda; return
        if self.estado == "intro":
            if k in (pygame.K_SPACE, pygame.K_RETURN):
                self.listo = True; self.intro_t = max(self.intro_t, 3.0)
            return
        if self.estado in ("gameover", "victoria"):
            if k == pygame.K_r: self.pantalla_carga("Reintentando..."); self.reiniciar(self.semilla)
            elif k == pygame.K_n: self.pantalla_carga("Generando mundo..."); self.reiniciar()
            elif k == pygame.K_m: self.ir_al_menu()
            return
        if k == pygame.K_F5 and self.estado == "jugando": self.guardar_partida(); return
        if k == pygame.K_p: self.pausa = not self.pausa; return
        if self.pausa: return
        if k == pygame.K_i:
            self.inv_abierta = not self.inv_abierta
            if self.inv_abierta: self.menu_ed = None; self.seleccion = None
            return
        if self.inv_abierta: return
        if k == pygame.K_m: self.mini_visible = not self.mini_visible; return
        if k == pygame.K_b:
            self.build_mode = not self.build_mode
            self.menu_ed = None
            if not self.build_mode: self.seleccion = None
            return
        if k == pygame.K_c: self.limpiar_ordenes(); return
        if k == pygame.K_v: self.ciclar_postura(); return
        if k == pygame.K_t: self.ciclar_vel(); return
        if k == pygame.K_n: self.llamar_oleada(); return
        if k == pygame.K_g: self.show_grid = not self.show_grid; return
        if k == pygame.K_j: self.obj_visible = not self.obj_visible; return
        if k == pygame.K_f:
            key, ed = self.edificio_en(self.mouse_mundo)
            if ed:
                req = EDIFICIOS[ed.tipo].get("req")
                if req and req not in self.tecnologias: return
                self.build_mode = True; self.menu_ed = None; self.seleccion = ed.tipo
                self.cat = [c for c, _ in CATEGORIAS].index(EDIFICIOS[ed.tipo].get("cat", "def"))
                tocar("mando")
            return
        if self.menu_ed is not None: return
        if self.build_mode:
            nums = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3}
            if k in nums: self.cat = nums[k]; return
            if k == pygame.K_q: self.cambiar_item(-1)
            elif k == pygame.K_e: self.cambiar_item(1)

    def click_izq(self, pos):
        if self.dev["abierta"]: self.dev_click(pos); return
        if self.estado == "menu": self.click_menu(pos); return
        if self.estado == "intro": self.listo = True; self.intro_t = max(self.intro_t, 3.0); return
        if self.estado in ("gameover", "victoria"): self.click_fin(pos); return
        if self.estado == "jugando" and self.pausa: self.click_pausa(pos); return
        if self.estado != "jugando": return
        if self.inv_abierta:
            for tec, r in self.inv_hits:
                if r.collidepoint(pos): self.investigar(tec); return
            if not self.rect_inv.collidepoint(pos): self.inv_abierta = False
            return
        if self.menu_ed is not None:
            for r, accion, payload in self.menu_hits:
                if r.collidepoint(pos): self.menu_accion(accion, payload); return
            if not self.rect_menu.collidepoint(pos): self.menu_ed = None
            return
        if self.rect_vel.collidepoint(pos): self.ciclar_vel(); return
        if self.aliados and self.rect_tropas.collidepoint(pos): self.ciclar_postura(); return
        if not self.oleada_activa and self.rect_ya.collidepoint(pos): self.llamar_oleada(); return
        if self.en_ui(pos):
            if self.build_mode:
                for i, r in self.hit_tabs:
                    if r.collidepoint(pos): self.cat = i; return
                for tipo, r in self.hit_items:
                    if r.collidepoint(pos): self.elegir_item(tipo); return
            return
        if self.modo_mando():
            self.arrastre = {"sx": pos[0], "sy": pos[1], "ex": pos[0], "ey": pos[1]}
            return
        if self.build_mode:
            if self.seleccion: self.intentar_construir(); self.cd_cons = 0.22
            return
        key, ed = self.edificio_en(self.mouse_mundo)
        if ed and ("lineas" in EDIFICIOS[ed.tipo] or "tier" in EDIFICIOS[ed.tipo]):
            self.menu_ed = key; tocar("ok")

    def soltar_izq(self, pos):
        if not self.arrastre: return
        a = self.arrastre; self.arrastre = None
        if self.estado != "jugando": return
        dx, dy = abs(a["ex"] - a["sx"]), abs(a["ey"] - a["sy"])
        if dx > 8 or dy > 8:
            x0 = self.camx + a["sx"] / self.zoom; y0 = self.camy + a["sy"] / self.zoom
            x1 = self.camx + a["ex"] / self.zoom; y1 = self.camy + a["ey"] / self.zoom
            self.sel_unidades = self.unidades_rect(x0, y0, x1, y1)
            if self.sel_unidades: tocar("mando")
        else:
            wx, wy = self.mouse_mundo
            if self.sel_unidades:
                self.emitir_orden(wx, wy)
            else:
                mejor, md = None, 24 * 24
                for u in self.aliados:
                    d2 = (u.x - wx) ** 2 + (u.y - wy) ** 2
                    if d2 < md: md, mejor = d2, u
                if mejor: self.sel_unidades = {mejor.uid}; tocar("mando")

    def click_der(self, pos):
        if self.dev["abierta"]: self.dev["abierta"] = False; return
        if self.estado == "menu": self.mm_activar("volver"); return
        if self.estado != "jugando" or self.pausa: return
        if self.inv_abierta: self.inv_abierta = False; return
        if self.menu_ed is not None: self.menu_ed = None; return
        if self.build_mode:
            if self.seleccion: self.seleccion = None
            else: self.build_mode = False
            return
        if self.sel_unidades: self.sel_unidades.clear(); return
        if self.en_ui(pos): return
        self.vender(self.mouse_mundo)

    # ------------------------------------------------ menús de edificios
    def menu_accion(self, accion, payload):
        ed = self.edificios.get(self.menu_ed)
        if ed is None: self.menu_ed = None; return
        if accion == "cerrar": self.menu_ed = None
        elif accion == "producir":
            linea = payload
            if len(ed.cola) >= 5:
                self.mensaje("Cola llena (máx. 5)", (255, 190, 90)); tocar("error"); return
            if len(self.aliados) + len(ed.cola) >= MAX_UNIDADES:
                self.mensaje("Límite de unidades alcanzado (%d)" % MAX_UNIDADES, (255, 190, 90))
                tocar("error"); return
            costo = LINEAS[linea]["costo"]
            if self.puede_pagar(costo):
                self.pagar(costo); ed.cola.append({"linea": linea}); tocar("ok")
            else:
                self.mensaje("Recursos insuficientes", (255, 110, 95)); tocar("error")
        elif accion == "vaciar":
            for item in ed.cola:
                for r, c in LINEAS[item["linea"]]["costo"].items(): self.nucleo[r] += c
            ed.cola.clear(); ed.prog = 0.0; tocar("vender")
        elif accion == "activo":
            ed.activo = not ed.activo; tocar("ok")

    # ------------------------------------------------ ventana dev
    def dev_tecla(self, k, uni):
        ed = self.dev["edit"]
        if ed:
            m, key, buf = ed
            if k == pygame.K_RETURN:
                m.ajustes[key] = buf; self.dev["edit"] = None
                if GESTOR: GESTOR.guardar_ajustes(m)
            elif k == pygame.K_ESCAPE:
                self.dev["edit"] = None
            elif k == pygame.K_BACKSPACE:
                self.dev["edit"] = (m, key, buf[:-1])
            elif uni and uni.isprintable():
                self.dev["edit"] = (m, key, buf + uni)
            return
        if k in (pygame.K_ESCAPE, pygame.K_TAB):
            self.dev["abierta"] = False

    def dev_click(self, pos):
        for r, accion, payload in self.dev_hits:
            if r.collidepoint(pos):
                self.dev_accion(accion, payload); return
        if not self.rect_dev.collidepoint(pos): self.dev["abierta"] = False

    def dev_accion(self, accion, p):
        if accion == "tab": self.dev["tab"] = p
        elif accion == "cerrar": self.dev["abierta"] = False
        elif accion == "toggle" and GESTOR: GESTOR.toggle(p)
        elif accion == "reload" and GESTOR: GESTOR.recargar(p)
        elif accion == "expand":
            if p.id in self.dev["exp"]: self.dev["exp"].discard(p.id)
            else: self.dev["exp"].add(p.id)
        elif accion == "reload_all" and GESTOR:
            for m in GESTOR.mods: GESTOR.recargar(m)
        elif accion == "carpeta":
            try:
                if sys.platform.startswith("win"): os.startfile(MODS_DIR)
                elif sys.platform == "darwin":
                    import subprocess; subprocess.Popen(["open", MODS_DIR])
                else:
                    import subprocess; subprocess.Popen(["xdg-open", MODS_DIR])
            except Exception:
                self.dev_log("No se pudo abrir la carpeta: " + MODS_DIR, (255, 190, 90))
        elif accion == "copy_api":
            ruta = os.path.join(MODS_DIR, "API-REFERENCIA.txt")
            try:
                with open(ruta, "w", encoding="utf-8") as f: f.write(API_DOC)
            except Exception: pass
            try:
                pygame.scrap.init()
                pygame.scrap.put(pygame.SCRAP_TEXT, API_DOC.encode("utf-8"))
                self.mensaje("API copiada al portapapeles (y en mods/API-REFERENCIA.txt)",
                             (130, 255, 170))
            except Exception:
                self.mensaje("API guardada en mods/API-REFERENCIA.txt", (130, 255, 170))
        elif accion == "aj_bool" and GESTOR:
            m, key = p; m.ajustes[key] = not m.ajustes[key]; GESTOR.guardar_ajustes(m)
        elif accion in ("aj_mas", "aj_menos") and GESTOR:
            m, key = p; v = m.ajustes[key]
            paso = 1 if isinstance(v, int) else 0.1
            v = v + paso if accion == "aj_mas" else v - paso
            m.ajustes[key] = v if isinstance(v, int) else round(v, 2)
            GESTOR.guardar_ajustes(m)
        elif accion == "aj_str":
            m, key = p; self.dev["edit"] = (m, key, str(m.ajustes[key]))

    # ------------------------------------------------ dibujo del mundo
    def get_vista(self, vw, vh):
        k = (vw, vh)
        par = self.vista_cache.get(k)
        if par is None:
            if len(self.vista_cache) > 24: self.vista_cache.clear()
            vista = pygame.Surface((vw, vh))
            grid = pygame.Surface((vw, vh), pygame.SRCALPHA)
            for gx in range(0, vw + TILE, TILE):
                pygame.draw.line(grid, (255, 255, 255, 14), (gx, 0), (gx, vh))
            for gy in range(0, vh + TILE, TILE):
                pygame.draw.line(grid, (255, 255, 255, 14), (0, gy), (vw, gy))
            par = (vista, grid); self.vista_cache[k] = par
        return par

    def dibujar_mundo(self, vista):
        cx, cy = self.camx, self.camy
        vista.blit(self.terreno.subsurface(pygame.Rect(cx, cy, self.vw, self.vh)), (0, 0))
        if (self.build_mode or self.show_grid) and self.estado == "jugando":
            _, grid = self.get_vista(self.vw, self.vh)
            vista.blit(grid, (-(cx % TILE), -(cy % TILE)))
        for dx_, dy_, dr_, dt_ in self.decals:
            if -dr_ < dx_ - cx < self.vw + dr_ and -dr_ < dy_ - cy < self.vh + dr_:
                rr = max(2, int(dr_))
                sd = pygame.Surface((rr * 2, rr * 2), pygame.SRCALPHA)
                pygame.draw.circle(sd, (8, 6, 6, int(120 * clamp(dt_ / 6, 0, 1))), (rr, rr), rr)
                pygame.draw.circle(sd, (8, 6, 6, int(70 * clamp(dt_ / 6, 0, 1))), (rr, rr), max(1, rr // 2))
                vista.blit(sd, (int(dx_ - cx - rr), int(dy_ - cy - rr)))
        for ed in self.edificios.values(): self.dib_edificio(vista, ed)
        self.dib_nucleo(vista)
        if self.minado_tile:
            tx, ty, m = self.minado_tile
            r = pygame.Rect(tx * TILE - cx, ty * TILE - 8 - cy, TILE, 5)
            pygame.draw.rect(vista, (30, 32, 36), r)
            pygame.draw.rect(vista, RES_INFO[m]["color"],
                             (r.x, r.y, int(r.w * self.minado_prog), r.h))
        for mk in self.marcadores:
            col = (255, 80, 70) if mk["tipo"] == "atacar" else (90, 230, 200)
            pul = 6 + math.sin(self.tiempo * 6) * 3
            pygame.draw.circle(vista, col, (int(mk["x"] - cx), int(mk["y"] - cy)), int(10 + pul), 2)
            pygame.draw.line(vista, col, (mk["x"] - cx, mk["y"] - cy - 14),
                             (mk["x"] - cx, mk["y"] - cy), 2)
        for ed in self.edificios.values():
            cd_ = EDIFICIOS[ed.tipo].get("domo")
            if not cd_ or ed.escudo <= 0: continue
            px_, py_ = int(ed.x - cx), int(ed.y - cy)
            rr = cd_["radio"]
            if px_ < -rr or px_ > self.vw + rr or py_ < -rr or py_ > self.vh + rr: continue
            f = ed.escudo / cd_["escudo"]
            s_ = pygame.Surface((rr * 2 + 4, rr * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(s_, (90, 170, 255, int(16 + 26 * ed.flash_esc)), (rr + 2, rr + 2), rr)
            pygame.draw.circle(s_, (150, 215, 255, int(90 + 120 * ed.flash_esc)), (rr + 2, rr + 2), rr, 2)
            if f < 1:
                pygame.draw.arc(s_, (200, 235, 255, 200), (2, 2, rr * 2, rr * 2),
                                self.tiempo, self.tiempo + math.tau * f, 3)
            vista.blit(s_, (px_ - rr - 2, py_ - rr - 2))
        if not self.unidad.muerto: self.dib_unidad(vista)
        for u in self.aliados: self.dib_aliado(vista, u)
        for e in self.enemigos: self.dib_enemigo(vista, e)
        for b in self.balas:
            bx, by = b.x - cx, b.y - cy
            pygame.draw.line(vista, b.color, (bx - b.vx * 0.02, by - b.vy * 0.02), (bx, by), 3)
            pygame.draw.circle(vista, b.color, (int(bx), int(by)), b.r)
            if -20 < bx < self.vw + 20 and -20 < by < self.vh + 20:
                dib_brillo(vista, bx, by, b.color, 11 + b.r * 2)
        for b in self.balas_e:
            pygame.draw.circle(vista, (255, 140, 90), (int(b.x - cx), int(b.y - cy)), 4)
            pygame.draw.circle(vista, (120, 40, 20), (int(b.x - cx), int(b.y - cy)), 4, 1)
            dib_brillo(vista, b.x - cx, b.y - cy, (255, 110, 60), 13)
        for (x0, y0, x1, y1), _t in self.rayos:
            pts = [(x0 - cx, y0 - cy)]
            for i in range(1, 5):
                f = i / 5
                pts.append((x0 + (x1 - x0) * f - cx + random.uniform(-6, 6),
                            y0 + (y1 - y0) * f - cy + random.uniform(-6, 6)))
            pts.append((x1 - cx, y1 - cy))
            pygame.draw.lines(vista, (110, 190, 255), False, pts, 4)
            pygame.draw.lines(vista, (235, 250, 255), False, pts, 1)
        for p in self.particulas:
            k = p.vida / p.vida0
            pygame.draw.circle(vista, p.color, (int(p.x - cx), int(p.y - cy)), max(1, int(p.r * k)))
        for f in self.flotantes:
            txt(vista, f.texto, f.x - cx, f.y - cy, 15, f.color, "center")
        self.dib_fantasma(vista)

    def dib_nucleo(self, surf):
        cx, cy = self.camx, self.camy
        off = 0.0
        if self.estado == "intro":
            k = clamp(self.intro_t / 2.1, 0, 1)
            off = -620 * (1 - k) ** 2
        x, y = self.nucleo_x - cx, self.nucleo_y - cy + off
        pulso = math.sin(self.tiempo * 3) * 0.5 + 0.5
        oct1 = [(x + math.cos(i * math.tau / 8 + math.tau / 16) * 28,
                 y + math.sin(i * math.tau / 8 + math.tau / 16) * 28) for i in range(8)]
        pygame.draw.polygon(surf, (56, 62, 76), oct1)
        pygame.draw.polygon(surf, (18, 22, 30), oct1, 2)
        oct2 = [(x + math.cos(i * math.tau / 8 + math.tau / 16) * 20,
                 y + math.sin(i * math.tau / 8 + math.tau / 16) * 20) for i in range(8)]
        pygame.draw.polygon(surf, (42, 48, 60), oct2)
        for i in range(8):
            a = i * math.tau / 8 + math.tau / 16
            pygame.draw.circle(surf, (24, 28, 36),
                               (int(x + math.cos(a) * 24), int(y + math.sin(a) * 24)), 2)
        for i in range(3):
            a = self.tiempo * 1.2 + i * math.tau / 3
            pygame.draw.circle(surf, (140, 215, 250),
                               (int(x + math.cos(a) * 20), int(y + math.sin(a) * 20)), 3)
        hexc = [(x + math.cos(i * math.tau / 6 + self.tiempo * 0.5) * (9 + 3 * pulso),
                 y + math.sin(i * math.tau / 6 + self.tiempo * 0.5) * (9 + 3 * pulso)) for i in range(6)]
        pygame.draw.polygon(surf, (150, 232, 255), hexc)
        pygame.draw.circle(surf, (240, 252, 255), (int(x), int(y)), max(2, int(3 + 2 * pulso)))
        if self.nucleo_hp < self.nucleo_hpmax * 0.35 and int(self.tiempo * 4) % 2 == 0:
            pygame.draw.circle(surf, (255, 90, 70), (int(x), int(y)), 32, 2)
        r = pygame.Rect(int(x - 30), int(y - 44), 60, 6)
        pygame.draw.rect(surf, (18, 20, 26), r)
        frac = clamp(self.nucleo_hp / self.nucleo_hpmax, 0, 1)
        pygame.draw.rect(surf, (90, 220, 140) if frac > 0.35 else (255, 100, 80),
                         (r.x + 1, r.y + 1, int((r.w - 2) * frac), r.h - 2))

    def _chasis(self, surf, x, y, w, h, col):
        pygame.draw.rect(surf, (14, 16, 20), (int(x - w / 2 + 2), int(y - h / 2 + 3), w, h), border_radius=3)
        pygame.draw.rect(surf, col, (int(x - w / 2), int(y - h / 2), w, h), border_radius=3)
        pygame.draw.rect(surf, (18, 20, 25), (int(x - w / 2), int(y - h / 2), w, h), 2, border_radius=3)
        pygame.draw.line(surf, tuple(min(255, c + 34) for c in col),
                         (int(x - w / 2 + 3), int(y - h / 2 + 2)), (int(x + w / 2 - 3), int(y - h / 2 + 2)), 1)
        for ox in (-w / 2 + 4, w / 2 - 4):
            for oy in (-h / 2 + 4, h / 2 - 4):
                pygame.draw.circle(surf, (22, 24, 30), (int(x + ox), int(y + oy)), 2)

    def dib_edificio(self, surf, ed):
        cx, cy = self.camx, self.camy
        x, y = ed.x - cx, ed.y - cy
        if x < -60 or x > self.vw + 60 or y < -60 or y > self.vh + 60: return
        cfg = EDIFICIOS[ed.tipo]
        if "vel" in cfg:
            tile = self.mapa[ed.ty][ed.tx]
            col = RES_INFO[TILE_MINERAL[tile]]["color"] if tile in TILE_MINERAL else (150, 150, 150)
            if cfg["vel"] <= 0.6:
                base = (58, 74, 96); col = (150, 230, 255)
            else:
                base = (74, 76, 84) if cfg["cap"] < 2 else (62, 78, 92)
            self._chasis(surf, x, y, 26, 26, base)
            pygame.draw.circle(surf, (34, 36, 42), (int(x), int(y)), 8)
            pygame.draw.circle(surf, (20, 22, 27), (int(x), int(y)), 8, 1)
            for i in range(3):
                a = ed.giro + i * math.tau / 3
                pygame.draw.line(surf, (20, 22, 27), (x, y),
                                 (x + math.cos(a) * 11, y + math.sin(a) * 11), 5)
                pygame.draw.line(surf, col, (x, y),
                                 (x + math.cos(a) * 10, y + math.sin(a) * 10), 3)
            pygame.draw.circle(surf, col, (int(x), int(y)), 3)
        elif "entrada" in cfg:
            col = RES_INFO[cfg["salida"][0]]["color"]
            mk2 = cfg["salida"][1] >= 3 or cfg["tproc"] >= 3.5
            self._chasis(surf, x, y + 1, 28, 22, (66, 68, 80) if mk2 else (62, 64, 74))
            pygame.draw.rect(surf, (44, 46, 55), (int(x - 11), int(y - 17), 7, 9))
            pygame.draw.rect(surf, (20, 22, 27), (int(x - 11), int(y - 17), 7, 9), 1)
            if mk2:
                pygame.draw.rect(surf, col, (int(x - 11), int(y - 17), 7, 2))
            for i in range(2):
                pygame.draw.line(surf, (36, 38, 46), (int(x + 5), int(y - 4 + i * 5)),
                                 (int(x + 11), int(y - 4 + i * 5)), 2)
            pul = 3.5 + math.sin(ed.giro * 2) * 1.5
            pygame.draw.circle(surf, (24, 26, 32), (int(x - 2), int(y + 2)), 6)
            pygame.draw.circle(surf, col, (int(x - 2), int(y + 2)), max(2, int(pul)))
            frac = clamp(ed.timer / cfg["tproc"], 0, 1)
            pygame.draw.rect(surf, (18, 20, 26), (int(x - 12), int(y + 13), 24, 4))
            pygame.draw.rect(surf, col, (int(x - 11), int(y + 14), int(22 * frac), 2))
        elif "municion" in cfg:
            col = RES_INFO[cfg["municion"]]["color"]
            pygame.draw.circle(surf, (14, 16, 20), (int(x + 1), int(y + 2)), 14)
            pygame.draw.circle(surf, (72, 76, 88), (int(x), int(y)), 13)
            pygame.draw.circle(surf, (18, 20, 25), (int(x), int(y)), 13, 2)
            pygame.draw.circle(surf, (54, 58, 68), (int(x), int(y)), 9)
            largo = 18 - ed.retro
            gx, gy = x + math.cos(ed.ang) * largo, y + math.sin(ed.ang) * largo
            ancho = 10 if cfg.get("area") else 8
            pygame.draw.line(surf, (20, 22, 27), (x, y), (gx, gy), ancho + 2)
            pygame.draw.line(surf, (60, 64, 76), (x, y), (gx, gy), ancho)
            pygame.draw.circle(surf, (20, 22, 27), (int(gx), int(gy)), 5)
            pygame.draw.circle(surf, col, (int(gx), int(gy)), 4)
            pygame.draw.circle(surf, col, (int(x), int(y)), 4)
            pygame.draw.circle(surf, (20, 22, 27), (int(x), int(y)), 4, 1)
            if cfg.get("area", 0) >= 85:
                pygame.draw.circle(surf, col, (int(x), int(y)),
                                   int(15 + math.sin(self.tiempo * 4) * 2), 1)
        elif "lineas" in cfg:
            aire = LINEAS[cfg["lineas"][0]]["aire"]
            col = (140, 205, 245) if aire else (125, 225, 160)
            self._chasis(surf, x, y, 30, 26, (56, 62, 72))
            pygame.draw.rect(surf, (40, 45, 54), (int(x - 10), int(y - 8), 20, 16), border_radius=2)
            pygame.draw.rect(surf, (22, 25, 31), (int(x - 10), int(y - 8), 20, 16), 1, border_radius=2)
            pts = [(x, y - 6), (x + 6, y + 4), (x - 6, y + 4)]
            pygame.draw.polygon(surf, col, pts)
            pygame.draw.polygon(surf, (20, 22, 27), pts, 1)
            if ed.cola:
                L = LINEAS[ed.cola[0]["linea"]]
                frac = clamp(ed.prog / L["tprod"], 0, 1)
                pygame.draw.rect(surf, (18, 20, 26), (int(x - 12), int(y + 15), 24, 4))
                pygame.draw.rect(surf, col, (int(x - 11), int(y + 16), int(22 * frac), 2))
        elif "tier" in cfg:
            col = TIER_COL[cfg["tier"] - 1]
            self._chasis(surf, x, y, 30, 28, (54, 58, 70))
            pygame.draw.rect(surf, (24, 27, 34), (int(x - 9), int(y - 10), 18, 20), border_radius=2)
            desf = (self.tiempo * 14) % 7
            for i in range(min(4, cfg["tier"] - 1)):
                yy = y + 8 - i * 6 - desf * 0.4
                pygame.draw.line(surf, (20, 22, 27), (x - 7, yy), (x, yy - 4), 4)
                pygame.draw.line(surf, (20, 22, 27), (x, yy - 4), (x + 7, yy), 4)
                pygame.draw.line(surf, col, (x - 6, yy), (x, yy - 4), 2)
                pygame.draw.line(surf, col, (x, yy - 4), (x + 6, yy), 2)
            if ed.almacen:
                frac = clamp(ed.tprog / tiempo_mejora(cfg["tier"]), 0, 1)
                pygame.draw.rect(surf, (18, 20, 26), (int(x - 12), int(y + 16), 24, 4))
                pygame.draw.rect(surf, col, (int(x - 11), int(y + 17), int(22 * frac), 2))
                pygame.draw.circle(surf, col, (int(x), int(y)),
                                   int(17 + math.sin(self.tiempo * 5) * 2), 1)
        elif "domo" in cfg:
            c = (130, 200, 255)
            self._chasis(surf, x, y, 26, 26, (46, 56, 74))
            pygame.draw.circle(surf, (24, 30, 42), (int(x), int(y)), 9)
            pygame.draw.circle(surf, c, (int(x), int(y)), int(6 + math.sin(self.tiempo * 3) * 1.5))
            pygame.draw.circle(surf, (230, 245, 255), (int(x), int(y)), 3)
        elif "reparar" in cfg:
            g = (110, 230, 140)
            self._chasis(surf, x, y, 26, 26, (50, 66, 58))
            pygame.draw.rect(surf, (18, 24, 20), (int(x - 4), int(y - 9), 8, 18))
            pygame.draw.rect(surf, (18, 24, 20), (int(x - 9), int(y - 4), 18, 8))
            pygame.draw.rect(surf, g, (int(x - 2), int(y - 8), 4, 16))
            pygame.draw.rect(surf, g, (int(x - 8), int(y - 2), 16, 4))
            pygame.draw.circle(surf, g, (int(x), int(y)), int(15 + math.sin(ed.giro) * 2), 1)
        else:
            grande = ed.hpmax > 800
            col = (100, 112, 132) if grande else (120, 104, 84)
            if ed.hpmax > 3000: col = (150, 128, 108)
            pygame.draw.rect(surf, col, (int(x - 15), int(y - 15), 30, 30), border_radius=2)
            pygame.draw.rect(surf, (22, 22, 26), (int(x - 15), int(y - 15), 30, 30), 2, border_radius=2)
            pygame.draw.line(surf, tuple(min(255, c + 36) for c in col),
                             (int(x - 12), int(y - 12)), (int(x + 12), int(y - 12)), 2)
            pygame.draw.line(surf, (30, 30, 34), (x - 15, y), (x + 15, y), 2)
            pygame.draw.line(surf, (30, 30, 34), (x, y - 15), (x, y + 15), 2)
            if grande:
                for ox, oy in ((-9, -9), (9, -9), (-9, 9), (9, 9)):
                    pygame.draw.circle(surf, (24, 26, 32), (int(x + ox), int(y + oy)), 3)
                    pygame.draw.circle(surf, (150, 165, 190), (int(x + ox), int(y + oy)), 1)
        if ed.falta and int(self.tiempo * 3) % 2 == 0:
            txt(surf, "!", x + 16, y - 20, 24, (255, 90, 80), "center", bold=True)
        if ed.hp < ed.hpmax:
            frac = ed.hp / ed.hpmax
            pygame.draw.rect(surf, (18, 20, 26), (int(x - 14), int(y - 23), 28, 5))
            pygame.draw.rect(surf, (255, 110, 90) if frac < 0.4 else (120, 220, 140),
                             (int(x - 13), int(y - 22), int(26 * frac), 3))

    def _patas(self, surf, x, y, ang, r, fase, mov):
        amp = 4.5 if mov else 1.0
        sw = math.sin(fase * 2.2) * amp
        px, py = -math.sin(ang), math.cos(ang)
        for s, sgn in ((1, 1), (-1, -1)):
            bx, by = x + px * r * 0.75 * s, y + py * r * 0.75 * s
            fx = bx + math.cos(ang) * sw * sgn
            fy = by + math.sin(ang) * sw * sgn
            pygame.draw.line(surf, (22, 24, 30), (bx, by), (fx, fy), 5)
            pygame.draw.line(surf, (72, 78, 90), (bx, by), (fx, fy), 3)
            pygame.draw.circle(surf, (22, 24, 30), (int(fx), int(fy)), 3)

    def dib_unidad(self, surf):
        u = self.unidad; cx, cy = self.camx, self.camy
        x, y = u.x - cx, u.y - cy
        ang = math.atan2(self.mouse_mundo[1] - u.y, self.mouse_mundo[0] - u.x)
        pygame.draw.ellipse(surf, (16, 18, 23), (int(x - 11), int(y + 5), 22, 9))
        self._patas(surf, x, y, ang, 11, u.fase, u.moviendo)
        pygame.draw.line(surf, (22, 24, 30), (x, y),
                         (x + math.cos(ang) * 19, y + math.sin(ang) * 19), 7)
        pygame.draw.line(surf, (66, 72, 86), (x, y),
                         (x + math.cos(ang) * 18, y + math.sin(ang) * 18), 5)
        pygame.draw.circle(surf, (214, 220, 232), (int(x), int(y)), 10)
        pygame.draw.circle(surf, (38, 44, 56), (int(x), int(y)), 10, 2)
        pygame.draw.circle(surf, (80, 165, 225),
                           (int(x + math.cos(ang) * 4), int(y + math.sin(ang) * 4)), 3)
        if pygame.key.get_pressed()[pygame.K_e] and self.minado_tile:
            a = self.tiempo * 14
            pygame.draw.line(surf, (255, 230, 150),
                             (x + math.cos(a) * 13, y + math.sin(a) * 13),
                             (x + math.cos(a) * 19, y + math.sin(a) * 19), 2)
        if u.hp < u.hpmax:
            frac = u.hp / u.hpmax
            pygame.draw.rect(surf, (18, 20, 26), (int(x - 14), int(y - 25), 28, 5))
            pygame.draw.rect(surf, (120, 220, 140), (int(x - 13), int(y - 24), int(26 * frac), 3))

    def dib_aliado(self, surf, u):
        cx, cy = self.camx, self.camy
        x, y = u.x - cx, u.y - cy
        if x < -60 or x > self.vw + 60 or y < -60 or y > self.vh + 60: return
        r = u.radio; col = u.color
        mov = math.hypot(u.x - u.px, u.y - u.py) > 0.15
        if u.heal_obj:
            hx, hy = u.heal_obj[0] - cx, u.heal_obj[1] - cy
            pygame.draw.line(surf, (110, 230, 140), (x, y), (hx, hy), 2)
            pygame.draw.circle(surf, (110, 230, 140), (int(hx), int(hy)), 4, 1)
        pygame.draw.ellipse(surf, (16, 18, 23),
                            (int(x - r), int(y + (9 if u.aire else r * 0.55)),
                             2 * r, max(3, int(r * 0.7))))
        if u.clase == "ataque":
            a = u.ang
            if u.aire:
                pts = [(x + math.cos(a) * r * 1.7, y + math.sin(a) * r * 1.7),
                       (x + math.cos(a + 2.3) * r * 1.1, y + math.sin(a + 2.3) * r * 1.1),
                       (x + math.cos(a + math.pi) * r * 0.6, y + math.sin(a + math.pi) * r * 0.6),
                       (x + math.cos(a - 2.3) * r * 1.1, y + math.sin(a - 2.3) * r * 1.1)]
                pygame.draw.polygon(surf, (42, 46, 55), pts)
                pygame.draw.polygon(surf, (18, 20, 25), pts, 2)
                pygame.draw.polygon(surf, col, pts, 1)
                for s in (-1, 1):
                    wx = x + math.cos(a + s * 2.3) * r * 0.9
                    wy = y + math.sin(a + s * 2.3) * r * 0.9
                    pygame.draw.circle(surf, (24, 27, 33), (int(wx), int(wy)), 5, 1)
                    ra = u.fase * 3.5
                    pygame.draw.line(surf, (175, 184, 198),
                                     (wx + math.cos(ra) * 5, wy + math.sin(ra) * 5),
                                     (wx - math.cos(ra) * 5, wy - math.sin(ra) * 5), 2)
            else:
                self._patas(surf, x, y, a, r, u.fase, mov)
                pts = [(x + math.cos(a + da) * r * rr, y + math.sin(a + da) * r * rr)
                       for da, rr in ((0.5, 1.1), (2.2, 1.0), (math.pi, 0.85), (-2.2, 1.0), (-0.5, 1.1))]
                pygame.draw.polygon(surf, (46, 50, 58), pts)
                pygame.draw.polygon(surf, (18, 20, 25), pts, 2)
                pygame.draw.polygon(surf, col, pts, 1)
                nb = 1 + u.tier // 2
                for i in range(nb):
                    off = (i - (nb - 1) / 2) * 5
                    px, py = -math.sin(a) * off, math.cos(a) * off
                    largo = r + 5 + u.tier * 2
                    ex, ey = x + px + math.cos(a) * largo, y + py + math.sin(a) * largo
                    pygame.draw.line(surf, (20, 22, 27), (x + px, y + py), (ex, ey), 5 + u.tier // 2)
                    pygame.draw.line(surf, (70, 76, 88), (x + px, y + py), (ex, ey), 3 + u.tier // 2)
                    pygame.draw.circle(surf, col, (int(ex), int(ey)), 2)
            pygame.draw.circle(surf, col, (int(x), int(y)), max(2, 2 + u.tier))
            pygame.draw.circle(surf, (20, 22, 27), (int(x), int(y)), max(2, 2 + u.tier), 1)
        else:
            if not u.aire:
                self._patas(surf, x, y, u.fase * 0.3, r, u.fase, mov)
            pygame.draw.circle(surf, (36, 46, 48), (int(x), int(y)), r)
            pygame.draw.circle(surf, (18, 20, 25), (int(x), int(y)), r, 2)
            pygame.draw.circle(surf, col, (int(x), int(y)), r - 2, 1)
            g = (110, 230, 140)
            cw = max(3, r // 3)
            pygame.draw.rect(surf, (18, 24, 20),
                             (int(x - cw / 2 - 1), int(y - r * 0.55 - 1), cw + 2, int(r * 1.1) + 2))
            pygame.draw.rect(surf, (18, 24, 20),
                             (int(x - r * 0.55 - 1), int(y - cw / 2 - 1), int(r * 1.1) + 2, cw + 2))
            pygame.draw.rect(surf, g, (int(x - cw / 2), int(y - r * 0.55), cw, int(r * 1.1)))
            pygame.draw.rect(surf, g, (int(x - r * 0.55), int(y - cw / 2), int(r * 1.1), cw))
            for i in range(u.tier):
                aa = u.fase + i * math.tau / max(1, u.tier)
                pygame.draw.circle(surf, g, (int(x + math.cos(aa) * (r + 3)),
                                             int(y + math.sin(aa) * (r + 3))), 2)
            if u.aire:
                ra = u.fase * 3.5
                pygame.draw.line(surf, (175, 184, 198),
                                 (x + math.cos(ra) * r, y + math.sin(ra) * r),
                                 (x - math.cos(ra) * r, y - math.sin(ra) * r), 2)
        if u.tier >= 3:
            pygame.draw.circle(surf, col, (int(x), int(y)), r + 4, 1)
        if u.uid in self.sel_unidades:
            pygame.draw.circle(surf, (90, 220, 255), (int(x), int(y)), r + 7, 1)
            txt(surf, u.nombre, x, y - r - 18, 13, (150, 220, 255), "center")
        if u.hp < u.hpmax:
            frac = u.hp / u.hpmax
            pygame.draw.rect(surf, (18, 20, 26), (int(x - r), int(y - r - 9), 2 * r, 4))
            pygame.draw.rect(surf, (120, 220, 140), (int(x - r + 1), int(y - r - 8), int((2 * r - 2) * frac), 2))

    def dib_enemigo(self, surf, e):
        cx, cy = self.camx, self.camy
        x, y = e.x - cx, e.y - cy
        if x < -60 or x > self.vw + 60 or y < -60 or y > self.vh + 60: return
        ang = math.atan2(self.nucleo_y - e.y, self.nucleo_x - e.x)
        r = e.radio
        pygame.draw.ellipse(surf, (16, 18, 23),
                            (int(x - r), int(y + (9 if e.aire else r * 0.55)),
                             2 * r, max(3, int(r * 0.7))))
        if e.tipo == "drone":
            pts = [(x + math.cos(ang) * r * 1.4, y + math.sin(ang) * r * 1.4),
                   (x + math.cos(ang + 2.5) * r, y + math.sin(ang + 2.5) * r),
                   (x + math.cos(ang - 2.5) * r, y + math.sin(ang - 2.5) * r)]
            pygame.draw.polygon(surf, e.color, pts)
            pygame.draw.polygon(surf, (56, 18, 16), pts, 2)
            pygame.draw.circle(surf, (56, 18, 16), (int(x), int(y)), 3)
        elif e.tipo == "veloz":
            pts = [(x + math.cos(ang) * r * 1.9, y + math.sin(ang) * r * 1.9),
                   (x + math.cos(ang + 2.2) * r, y + math.sin(ang + 2.2) * r),
                   (x + math.cos(ang + math.pi) * r * 0.6, y + math.sin(ang + math.pi) * r * 0.6),
                   (x + math.cos(ang - 2.2) * r, y + math.sin(ang - 2.2) * r)]
            pygame.draw.polygon(surf, e.color, pts)
            pygame.draw.polygon(surf, (70, 58, 16), pts, 2)
        elif e.tipo == "escupidor":
            pygame.draw.circle(surf, e.color, (int(x), int(y)), r)
            pygame.draw.circle(surf, (70, 30, 16), (int(x), int(y)), r, 2)
            pygame.draw.circle(surf, (150, 78, 44), (int(x), int(y)), max(2, r - 5))
            pygame.draw.line(surf, (70, 30, 16), (x, y),
                             (x + math.cos(ang) * (r + 7), y + math.sin(ang) * (r + 7)), 5)
        elif e.tipo == "avispa":
            pts = [(x + math.cos(ang) * r * 1.6, y + math.sin(ang) * r * 1.6),
                   (x + math.cos(ang + 1.9) * r, y + math.sin(ang + 1.9) * r),
                   (x + math.cos(ang - 1.9) * r, y + math.sin(ang - 1.9) * r)]
            pygame.draw.polygon(surf, e.color, pts)
            pygame.draw.polygon(surf, (80, 46, 14), pts, 2)
            ra = e.fase * 4
            pygame.draw.line(surf, (255, 220, 170),
                             (x + math.cos(ra) * r, y + math.sin(ra) * r),
                             (x - math.cos(ra) * r, y - math.sin(ra) * r), 2)
        elif e.tipo == "kamikaze":
            rr = r * (1.0 + 0.18 * math.sin(e.fase * 3))
            for i in range(8):
                a = ang + i * math.tau / 8
                pygame.draw.line(surf, (60, 20, 14), (x, y),
                                 (x + math.cos(a) * (rr + 5), y + math.sin(a) * (rr + 5)), 3)
            pygame.draw.circle(surf, e.color, (int(x), int(y)), int(rr))
            pygame.draw.circle(surf, (60, 20, 14), (int(x), int(y)), int(rr), 2)
            if int(e.fase * 2) % 2 == 0:
                pygame.draw.circle(surf, (255, 240, 180), (int(x), int(y)), 3)
        elif e.tipo == "artillero":
            pts = [(x + math.cos(ang + i * math.tau / 6) * r, y + math.sin(ang + i * math.tau / 6) * r)
                   for i in range(6)]
            pygame.draw.line(surf, (50, 20, 40), (x, y),
                             (x + math.cos(ang) * (r + 15), y + math.sin(ang) * (r + 15)), 9)
            pygame.draw.line(surf, (150, 80, 120), (x, y),
                             (x + math.cos(ang) * (r + 14), y + math.sin(ang) * (r + 14)), 6)
            pygame.draw.polygon(surf, e.color, pts)
            pygame.draw.polygon(surf, (50, 20, 40), pts, 2)
            pygame.draw.circle(surf, (255, 225, 240), (int(x), int(y)), 3)
        else:
            boss = ENEMIGO_TIPO[e.tipo].get("boss")
            pts = [(x + math.cos(ang + i * math.tau / 6) * r,
                    y + math.sin(ang + i * math.tau / 6) * r) for i in range(6)]
            pygame.draw.polygon(surf, e.color, pts)
            pygame.draw.polygon(surf, (48, 24, 60), pts, 3 if boss else 2)
            pts2 = [(x + math.cos(ang + i * math.tau / 6) * r * 0.6,
                     y + math.sin(ang + i * math.tau / 6) * r * 0.6) for i in range(6)]
            pygame.draw.polygon(surf, tuple(max(0, c - 60) for c in e.color), pts2)
            pygame.draw.circle(surf, (240, 230, 255), (int(x), int(y)), max(3, r // 4))
            if boss:
                for i in range(6):
                    a = ang + i * math.tau / 6
                    bx, by = x + math.cos(a) * r, y + math.sin(a) * r
                    pygame.draw.polygon(surf, (255, 130, 160),
                                        [(bx + math.cos(a) * 7, by + math.sin(a) * 7),
                                         (bx + math.cos(a + 1.9) * 4, by + math.sin(a + 1.9) * 4),
                                         (bx + math.cos(a - 1.9) * 4, by + math.sin(a - 1.9) * 4)])
                pygame.draw.circle(surf, (255, 120, 150), (int(x), int(y)),
                                   int(r + 4 + math.sin(e.fase) * 3), 2)
        if e.comp == "apoyo":
            g = (140, 255, 180)
            pygame.draw.rect(surf, g, (int(x - 2), int(y - r * 0.6), 4, int(r * 1.2)))
            pygame.draw.rect(surf, g, (int(x - r * 0.6), int(y - 2), int(r * 1.2), 4))
            pygame.draw.circle(surf, (120, 232, 160), (int(x), int(y)), int(r + 5 + math.sin(e.fase) * 2), 1)
        elif e.comp == "bomber":
            for sg in (-1, 1):
                pygame.draw.line(surf, (70, 40, 100), (x, y), (x - math.cos(ang) * 4 + sg * math.sin(ang) * r * 1.7,
                                                              y - math.sin(ang) * 4 - sg * math.cos(ang) * r * 1.7), 4)
            pygame.draw.circle(surf, (60, 30, 90), (int(x), int(y)), 4)
        elif e.tipo == "ariete":
            pygame.draw.circle(surf, (110, 70, 40), (int(x + math.cos(ang) * r * 0.7), int(y + math.sin(ang) * r * 0.7)), 5)
        if e.lento > 0:
            pygame.draw.circle(surf, (150, 215, 255), (int(x), int(y)), int(r + 5), 1)
        if e.flash > 0:
            pygame.draw.circle(surf, (255, 255, 255), (int(x), int(y)), int(r + 3), 2)
        frac = e.hp / e.hpmax
        if frac < 1:
            pygame.draw.rect(surf, (18, 20, 26), (int(x - r), int(y - r - 9), 2 * r, 4))
            pygame.draw.rect(surf, (255, 110, 90), (int(x - r + 1), int(y - r - 8), int((2 * r - 2) * frac), 2))

    def dib_fantasma(self, surf):
        if not self.seleccion or self.estado != "jugando" or self.inv_abierta: return
        cfg0 = EDIFICIOS[self.seleccion]
        if "vel" in cfg0:
            for ty0 in range(max(0, int(self.camy // TILE)),
                             min(MAP_H, int((self.camy + self.vh) // TILE) + 1)):
                for tx0 in range(max(0, int(self.camx // TILE)),
                                 min(MAP_W, int((self.camx + self.vw) // TILE) + 1)):
                    m0 = TILE_MINERAL.get(self.mapa[ty0][tx0])
                    if m0 and DUREZA[m0] <= cfg0["cap"] and (tx0, ty0) not in self.edificios:
                        pygame.draw.rect(surf, (120, 255, 150),
                                         (tx0 * TILE - self.camx + 2, ty0 * TILE - self.camy + 2,
                                          TILE - 4, TILE - 4), 1)
        elif "rango" in cfg0:
            for ed0 in self.edificios.values():
                if "rango" in EDIFICIOS[ed0.tipo]:
                    pygame.draw.circle(surf, (90, 120, 170),
                                       (int(ed0.x - self.camx), int(ed0.y - self.camy)),
                                       EDIFICIOS[ed0.tipo]["rango"], 1)
        if self.en_ui(raton()): return
        tx = int(self.mouse_mundo[0] // TILE); ty = int(self.mouse_mundo[1] // TILE)
        if not (0 <= tx < MAP_W and 0 <= ty < MAP_H): return
        cx, cy = self.camx, self.camy
        r = pygame.Rect(tx * TILE - cx, ty * TILE - cy, TILE, TILE)
        ok, _ = self.validar(self.seleccion, tx, ty)
        col = (90, 255, 120) if ok else (255, 90, 80)
        s = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
        s.fill((*col, 70))
        surf.blit(s, r.topleft)
        pygame.draw.rect(surf, col, r, 2)
        dib_icono_ed(surf, self.seleccion, r.centerx, r.centery)
        cfg = EDIFICIOS[self.seleccion]
        if "rango" in cfg:
            pygame.draw.circle(surf, col, r.center, cfg["rango"], 1)
        elif "reparar" in cfg:
            pygame.draw.circle(surf, col, r.center, cfg["reparar"]["radio"], 1)
        elif "domo" in cfg:
            pygame.draw.circle(surf, col, r.center, cfg["domo"]["radio"], 1)

    # ------------------------------------------------ HUD
    def dibujar_hud(self, surf):
        self.dib_oleada(surf)
        if self.aliados: self.dib_postura(surf)
        self.dib_recursos(surf)
        self.dib_objetivo(surf)
        if self.mini_visible: self.dib_minimapa(surf)
        if self.build_mode: self.dib_hotbar(surf)
        if self.sel_unidades: self.dib_info_sel(surf)
        elif not self.build_mode and not self.modo_mando():
            self.dib_atajos(surf)
        for i, (texto, color, t) in enumerate(self.mensajes):
            txt(surf, texto, ANCHO / 2, 64 + i * 24, 20, color, "center")
        if self.banner:
            k = clamp(self.banner["t"] / 3.0, 0, 1)
            col = (255, int(90 + 60 * k), int(70 + 40 * k))
            txt(surf, self.banner["texto"], ANCHO / 2, 200, 54, col, "center", bold=True)
            txt(surf, self.banner["sub"], ANCHO / 2, 244, 20, (230, 200, 190), "center")
        if self.arrastre:
            a = self.arrastre
            r = pygame.Rect(min(a["sx"], a["ex"]), min(a["sy"], a["ey"]),
                            abs(a["ex"] - a["sx"]), abs(a["ey"] - a["sy"]))
            s = pygame.Surface((max(1, r.w), max(1, r.h)), pygame.SRCALPHA)
            s.fill((90, 220, 255, 40))
            surf.blit(s, r.topleft)
            pygame.draw.rect(surf, (90, 220, 255), r, 1)
        if self.modo_mando() and self.estado == "jugando" and not self.dev["abierta"]:
            txt(surf, "MODO MANDO — arrastra: seleccionar · clic: marcador · C: liberar",
                ANCHO / 2, ALTO - 24, 17, (90, 220, 255), "center", bold=True)

    def dib_postura(self, surf):
        r = self.rect_tropas
        n, d, c = self.POSTURAS[self.postura]
        caja(surf, r.x, r.y, r.w, r.h, alfa=185)
        hov = r.collidepoint(raton())
        pygame.draw.circle(surf, c, (r.x + 13, r.centery), 4)
        txt(surf, "TROPAS: %s" % n, r.x + 24, r.y + 4, 15, (235, 240, 250) if hov else (205, 212, 225), bold=True)
        txt(surf, "[V]", r.right - 8, r.y + 5, 14, (255, 225, 130) if hov else (150, 158, 172), "topright")

    def dib_oleada(self, surf):
        r = self.rect_oleada
        caja(surf, r.x, r.y, r.w, r.h)
        etq = "OLEADA %d/%d" % (self.oleada, self.max_ol) if self.max_ol else "OLEADA %d" % self.oleada
        txt(surf, etq, r.x + 10, r.y + 7, 21, (235, 240, 250), bold=True)
        vr = self.rect_vel
        fast = self.vel_juego > 1
        pygame.draw.rect(surf, (62, 54, 36) if fast else (28, 31, 38), vr, border_radius=3)
        pygame.draw.rect(surf, AMBAR if fast else (70, 76, 90), vr, 1, border_radius=3)
        txt(surf, "x%d  [T]" % self.vel_juego, vr.centerx, vr.centery, 14,
            AMBAR if fast else (150, 158, 172), "center", bold=fast)
        if self.oleada_activa:
            vivos = len(self.enemigos) + len(self.pendientes)
            txt(surf, "EN CURSO · %d hostiles" % vivos, r.x + 10, r.y + 32, 16, (255, 110, 95))
            frac = 1.0
        else:
            t = max(0.0, self.timer_oleada)
            if self.sandbox: txt(surf, "SANDBOX · tú decides", r.x + 10, r.y + 32, 16, (210, 215, 225))
            else:
                txt(surf, "Próxima: %02d:%02d" % (int(t // 60), int(t % 60)),
                    r.x + 10, r.y + 32, 16, (210, 215, 225))
            hov = self.rect_ya.collidepoint(raton())
            txt(surf, "[N] llamar ya", r.right - 10, r.y + 34, 14,
                (255, 225, 130) if hov else (150, 158, 172), "topright")
            frac = clamp(1 - self.timer_oleada / self.t_oleada_base, 0, 1)
        pygame.draw.rect(surf, (30, 34, 42), (r.x + 10, r.y + 54, r.w - 20, 6), border_radius=2)
        col = (255, 110, 95) if frac > 0.9 else AMBAR
        pygame.draw.rect(surf, col, (r.x + 10, r.y + 54, int((r.w - 20) * frac), 6), border_radius=2)
        frac2 = clamp(self.nucleo_hp / self.nucleo_hpmax, 0, 1)
        txt(surf, "Núcleo %d" % max(0, self.nucleo_hp), r.x + 10, r.y + 66, 15, (170, 178, 192))
        pygame.draw.rect(surf, (30, 34, 42), (r.x + 92, r.y + 71, r.w - 104, 6), border_radius=2)
        pygame.draw.rect(surf, (90, 220, 140) if frac2 > 0.35 else (255, 100, 80),
                         (r.x + 92, r.y + 71, int((r.w - 104) * frac2), 6), border_radius=2)
        if self.oleada_activa and self.evento:
            nom = {"meteoros": "Lluvia de meteoros", "enjambre": "Enjambre", "asedio": "Fuerzas de asedio"}[self.evento]
            txt(surf, "! " + nom, r.x + 10, r.y + 79, 13, (255, 200, 110))

    def dib_recursos(self, surf):
        r = self.rect_res
        caja(surf, r.x, r.y, r.w, r.h, alfa=185)
        mpos = raton(); hover = None
        for i, res in enumerate(RECURSOS):
            cx = r.x + 18 + i * 63
            icono_res(surf, res, cx, r.y + 17, 6)
            txt(surf, str(self.nucleo.get(res, 0)), cx + 11, r.y + 9, 16, (230, 235, 245))
            if self.rate.get(res, 0) > 0.04:
                txt(surf, "+%.1f/s" % self.rate[res], cx - 6, r.y + 29, 11, (130, 200, 150))
            if pygame.Rect(cx - 9, r.y + 4, 58, 26).collidepoint(mpos): hover = res
        if hover:
            txt(surf, RES_INFO[hover]["nombre"] + (" (avanzado)" if RES_INFO[hover]["adv"] else ""),
                mpos[0], r.bottom + 6, 16, RES_INFO[hover]["color"], "midtop")

    def dib_minimapa(self, surf):
        r = self.rect_mini
        caja(surf, r.x, r.y, r.w, r.h, alfa=195)
        txt(surf, "MAPA TÁCTICO [M]", r.x + 8, r.y + 7, 16, AMBAR, bold=True)
        ox, oy = r.x + 7, r.y + 30
        surf.blit(self.mini_base, (ox, oy))
        pygame.draw.rect(surf, (80, 100, 130), (ox - 1, oy - 1, MAP_W * 2 + 2, MAP_H * 2 + 2), 1)
        for (tx, ty), ed in self.edificios.items():
            cat = EDIFICIOS[ed.tipo].get("cat", "def")
            pygame.draw.rect(surf, CAT_COL.get(cat, (150, 150, 150)), (ox + tx * 2, oy + ty * 2, 2, 2))
        for u in self.aliados:
            col = (110, 230, 140) if u.clase == "apoyo" else (90, 220, 255)
            pygame.draw.circle(surf, col, (int(ox + u.x / TILE * 2), int(oy + u.y / TILE * 2)), 2)
        for e in self.enemigos:
            ex = int(ox + clamp(e.x / TILE * 2, 0, MAP_W * 2))
            ey = int(oy + clamp(e.y / TILE * 2, 0, MAP_H * 2))
            if e.aire:
                pygame.draw.polygon(surf, (255, 170, 60), [(ex, ey - 3), (ex + 3, ey + 2), (ex - 3, ey + 2)])
            else:
                pygame.draw.circle(surf, (255, 90, 80), (ex, ey),
                                   3 if ENEMIGO_TIPO[e.tipo].get("boss") else 2)
        if self.oleada_activa and self.pendientes and int(self.tiempo * 3) % 2 == 0:
            for bx, by in self.bordes:
                pygame.draw.circle(surf, (255, 60, 60),
                                   (int(ox + bx / TILE * 2), int(oy + by / TILE * 2)), 6, 2)
        nx, ny = ox + self.nucleo_x / TILE * 2, oy + self.nucleo_y / TILE * 2
        pygame.draw.circle(surf, (255, 225, 120), (int(nx), int(ny)), 4)
        if not self.unidad.muerto:
            pygame.draw.circle(surf, (255, 255, 255),
                               (int(ox + self.unidad.x / TILE * 2), int(oy + self.unidad.y / TILE * 2)), 2)
        vr = pygame.Rect(int(ox + self.camx / TILE * 2), int(oy + self.camy / TILE * 2),
                         max(2, int(self.vw / TILE * 2)), max(2, int(self.vh / TILE * 2)))
        pygame.draw.rect(surf, (200, 215, 235), vr, 1)

    def dib_hotbar(self, surf):
        r = self.rect_hotbar
        caja(surf, r.x, r.y, r.w, r.h, alfa=215)
        self.hit_tabs, self.hit_items = [], []
        items_por_cat = self.items_cat()
        tw = (r.w - 20) // 4
        for i, (cid, cnom) in enumerate(CATEGORIAS):
            tr = pygame.Rect(r.x + 10 + i * tw, r.y + 6, tw - 6, 22)
            act = i == self.cat
            pygame.draw.rect(surf, (62, 54, 36) if act else (28, 31, 38), tr, border_radius=3)
            pygame.draw.rect(surf, AMBAR if act else (70, 76, 90), tr, 1, border_radius=3)
            txt(surf, cnom, tr.centerx, tr.centery, 15,
                (245, 240, 230) if act else (150, 158, 172), "center", bold=act)
            self.hit_tabs.append((i, tr))
        items = items_por_cat[CATEGORIAS[self.cat][0]]
        mpos = raton(); hover = None
        paso = 50 if len(items) <= 13 else (r.w - 20) // max(1, len(items))
        total = len(items) * paso
        x0 = r.x + (r.w - total) // 2
        for i, tipo in enumerate(items):
            ir = pygame.Rect(x0 + i * paso, r.y + 34, min(44, paso - 4), 44)
            cfg = EDIFICIOS[tipo]
            req = cfg.get("req")
            bloqueado = bool(req and req not in self.tecnologias)
            sel = self.seleccion == tipo
            pygame.draw.rect(surf, (70, 62, 38) if sel else (36, 40, 50), ir, border_radius=3)
            pygame.draw.rect(surf, AMBAR if sel else (96, 104, 122), ir, 2, border_radius=3)
            dib_icono_ed(surf, tipo, ir.centerx, ir.centery)
            if bloqueado:
                s = pygame.Surface(ir.size, pygame.SRCALPHA)
                s.fill((10, 12, 16, 150)); surf.blit(s, ir.topleft)
                ccx, ccy = ir.center
                pygame.draw.rect(surf, (200, 180, 110), (ccx - 5, ccy - 2, 10, 8))
                pygame.draw.arc(surf, (200, 180, 110), (ccx - 4, ccy - 9, 8, 8), 0, math.pi, 2)
            if ir.collidepoint(mpos): hover = tipo
            self.hit_items.append((tipo, ir))
        mostrar = self.seleccion or hover
        dy = r.y + 84
        if mostrar:
            cfg = EDIFICIOS[mostrar]
            req = cfg.get("req")
            bloqueado = bool(req and req not in self.tecnologias)
            txt(surf, cfg["nombre"], r.x + 12, dy, 19, (235, 240, 250), bold=True)
            dib_chips(surf, cfg["costo"], r.x + 220, dy + 2, self.nucleo)
            desc = ("Requiere investigar: %s (I)" % self.nombre_tec(req)) if bloqueado else cfg["desc"]
            if "municion" in cfg and not bloqueado:
                desc += " Munición: " + RES_INFO[cfg["municion"]]["nombre"] + "."
            txt(surf, recortar(desc, 14, r.w - 24), r.x + 12, dy + 20, 14, (160, 168, 182))
        else:
            txt(surf, "Q/E elegir · clic: colocar · clic der: cancelar · F: copiar bloque · G: cuadrícula",
                r.x + 12, dy + 8, 15, (140, 148, 162))

    def dib_info_sel(self, surf):
        r = self.rect_sel
        caja(surf, r.x, r.y, r.w, r.h, alfa=205)
        tiers = {}
        for u in self.aliados:
            if u.uid in self.sel_unidades: tiers[u.tier] = tiers.get(u.tier, 0) + 1
        n = sum(tiers.values())
        txt(surf, "%d unidades seleccionadas" % n, r.x + 10, r.y + 8, 18, (90, 220, 255), bold=True)
        resumen = "  ".join("T%d×%d" % (t, c) for t, c in sorted(tiers.items()))
        txt(surf, resumen or "—", r.x + 10, r.y + 32, 16, (200, 210, 225))
        txt(surf, "Clic: marcador (rojo = atacar)", r.x + 10, r.y + 52, 14, (140, 150, 165))
        txt(surf, "C: liberar · Clic der: deseleccionar", r.x + 10, r.y + 68, 14, (140, 150, 165))

    # ------------------------------------------------ tooltip flotante
    def dib_tooltip(self, surf):
        if (self.estado != "jugando" or self.pausa or self.dev["abierta"]
                or self.inv_abierta or self.ayuda or self.menu_ed is not None
                or self.arrastre or self.seleccion):
            self.tip_listo = False; return
        mpos = raton()
        if self.en_ui(mpos):
            self.tip_listo = False; return
        wx, wy = self.mouse_mundo
        titulo, acento = None, (150, 158, 172)
        lineas, chips, barra = [], [], None
        ax, ay = wx, wy
        obj = None
        for e in self.enemigos:
            if (e.x - wx) ** 2 + (e.y - wy) ** 2 < (e.radio + 8) ** 2:
                obj = ("e", e); break
        if obj is None:
            for u in self.aliados:
                if (u.x - wx) ** 2 + (u.y - wy) ** 2 < (u.radio + 8) ** 2:
                    obj = ("a", u); break
        if obj is None and not self.unidad.muerto:
            p = self.unidad
            if (p.x - wx) ** 2 + (p.y - wy) ** 2 < 20 ** 2: obj = ("p", p)
        if obj is None:
            key, ed = self.edificio_en((wx, wy))
            if ed: obj = ("b", ed)
            elif (wx - self.nucleo_x) ** 2 + (wy - self.nucleo_y) ** 2 < 34 ** 2:
                obj = ("n", None)
            else:
                tx, ty = int(wx // TILE), int(wy // TILE)
                if 0 <= tx < MAP_W and 0 <= ty < MAP_H:
                    t = self.mapa[ty][tx]
                    if t in TILE_MINERAL: obj = ("m", (tx, ty, TILE_MINERAL[t]))
                    elif t == PARED: obj = ("w", (tx, ty))
        if obj is None:
            self.tip_listo = False; return
        kind, o = obj
        if kind == "b":
            ed = o; cfg = EDIFICIOS[ed.tipo]
            titulo = cfg["nombre"]; acento = CAT_COL.get(cfg.get("cat"), (150, 158, 172))
            ax, ay = ed.x, ed.y
            if "vel" in cfg:
                m = TILE_MINERAL.get(self.mapa[ed.ty][ed.tx])
                if m:
                    lineas.append(("Produce: +1 %s / %.2fs" % (RES_INFO[m]["nombre"], cfg["vel"]),
                                   RES_INFO[m]["color"]))
                barra = (clamp(ed.timer / cfg["vel"], 0, 1), (217, 150, 80))
            elif "entrada" in cfg:
                chips.append(("Consume:", cfg["entrada"]))
                res, cant = cfg["salida"]
                chips.append(("Produce:", {res: cant}))
                lineas.append(("Ciclo: %.1fs" % cfg["tproc"], (170, 178, 192)))
                if ed.falta:
                    falta = {r: c - self.nucleo.get(r, 0)
                             for r, c in cfg["entrada"].items() if self.nucleo.get(r, 0) < c}
                    if falta: chips.append(("FALTA:", falta))
                    lineas.append(("Detenida: sin materiales", (255, 110, 95)))
                else:
                    barra = (clamp(ed.timer / cfg["tproc"], 0, 1), RES_INFO[res]["color"])
            elif "municion" in cfg:
                ammo = cfg["municion"]
                chips.append(("Munición:", {ammo: 1}))
                lineas.append(("Daño %d · Cad %.2fs · Rango %d" %
                               (cfg["dano"], cfg["cadencia"], cfg["rango"]), (170, 178, 192)))
                stock = self.nucleo.get(ammo, 0)
                lineas.append(("Stock en núcleo: %d" % stock,
                               (255, 110, 95) if stock == 0 else (170, 178, 192)))
                if ed.falta: lineas.append(("SIN MUNICIÓN", (255, 110, 95)))
            elif "lineas" in cfg:
                if ed.cola:
                    L = LINEAS[ed.cola[0]["linea"]]
                    s = stats_unidad(ed.cola[0]["linea"], 1)
                    lineas.append(("Produciendo: %s" % s["nombre"], s["color"]))
                    barra = (clamp(ed.prog / L["tprod"], 0, 1), (125, 225, 160))
                else:
                    lineas.append(("Cola vacía", (170, 178, 192)))
                lineas.append(("Cola: %d/5 · Clic para producir" % len(ed.cola), (150, 158, 172)))
                if ed.falta: lineas.append(("Sin espacio o límite de unidades", (255, 190, 90)))
            elif "tier" in cfg:
                N = cfg["tier"]
                lineas.append(("Mejora unidades T%d -> T%d" % (N - 1, N), TIER_COL[N - 1]))
                if ed.almacen:
                    nom = LINEAS[ed.almacen[0]]["nombres"][N - 2]
                    lineas.append(("Procesando: %s" % nom, (200, 210, 225)))
                    barra = (clamp(ed.tprog / tiempo_mejora(N), 0, 1), TIER_COL[N - 1])
                elif ed.falta:
                    lineas.append(("Faltan recursos de mejora", (255, 110, 95)))
                elif not ed.activo:
                    lineas.append(("PAUSADO (clic para activar)", (255, 210, 130)))
                else:
                    lineas.append(("Esperando unidades T%d cercanas" % (N - 1), (150, 158, 172)))
                lineas.append(("Clic: ver costes", (130, 140, 155)))
            elif "reparar" in cfg:
                lineas.append(("Repara %.0f HP/s en %d px" %
                               (cfg["reparar"]["hps"], cfg["reparar"]["radio"]), (110, 230, 140)))
                lineas.append(("También cura el núcleo cercano", (150, 158, 172)))
            elif "domo" in cfg:
                lineas.append(("Escudo: %d / %d" % (ed.escudo, cfg["domo"]["escudo"]), (130, 200, 255)))
                barra = (clamp(ed.escudo / cfg["domo"]["escudo"], 0, 1), (130, 200, 255))
            else:
                lineas.append(("Barrera defensiva", (170, 178, 192)))
            lineas.append(("Integridad: %d/%d" % (max(0, ed.hp), ed.hpmax), (170, 178, 192)))
            if barra is None:
                barra = (clamp(ed.hp / ed.hpmax, 0, 1),
                         (120, 220, 140) if ed.hp > ed.hpmax * 0.4 else (255, 110, 90))
        elif kind == "a":
            u = o
            titulo = "%s  ·  T%d" % (u.nombre, u.tier); acento = u.color
            ax, ay = u.x, u.y
            lineas.append((LINEAS[u.linea]["nombre"],
                           (110, 230, 140) if u.clase == "apoyo" else (150, 190, 240)))
            if u.clase == "ataque":
                lineas.append(("Daño %s · Rango %d" % (u.dano, u.rango), (170, 178, 192)))
            else:
                lineas.append(("Cura %.1f/s · Rango %d" % (u.cura, u.rango), (110, 230, 140)))
            if u.orden:
                est = "Atacando objetivo" if u.orden["tipo"] == "atacar" else "Yendo al marcador"
            elif u.clase == "apoyo":
                est = "Escoltando al jugador"
            else:
                est = "Guardando posición"
            lineas.append((est, (150, 158, 172)))
            barra = (clamp(u.hp / u.hpmax, 0, 1), (120, 220, 140))
            lineas.append(("HP %d/%d" % (max(0, int(u.hp)), u.hpmax), (170, 178, 192)))
        elif kind == "e":
            e = o
            titulo = e.tipo.capitalize() + (" (JEFE)" if ENEMIGO_TIPO[e.tipo].get("boss") else "")
            acento = e.color; ax, ay = e.x, e.y
            lineas.append(("Explota al contacto" if e.kamikaze else COMP_DESC.get(e.comp, "Hostil"),
                           (255, 150, 130)))
            lineas.append(("Daño %d · Vel %d%s" % (e.dano, int(e.vel), " · Aéreo" if e.aire else ""),
                           (170, 178, 192)))
            chips.append(("Botín:", ENEMIGO_TIPO[e.tipo]["botin"]))
            barra = (clamp(e.hp / e.hpmax, 0, 1), (255, 110, 90))
            lineas.append(("HP %d/%d" % (max(0, int(e.hp)), e.hpmax), (170, 178, 192)))
        elif kind == "p":
            p = o
            titulo = "Tu unidad"; acento = (140, 215, 250); ax, ay = p.x, p.y
            lineas.append(("Daño %d · E: minar cerca" % self.dano_jugador(), (170, 178, 192)))
            barra = (clamp(p.hp / p.hpmax, 0, 1), (120, 220, 140))
            lineas.append(("HP %d/%d · Se cura junto al núcleo" % (int(p.hp), p.hpmax),
                           (150, 158, 172)))
        elif kind == "n":
            titulo = "Núcleo"; acento = (150, 232, 255)
            ax, ay = self.nucleo_x, self.nucleo_y
            lineas.append(("Almacén central de recursos", (170, 178, 192)))
            lineas.append(("Integridad: %d/%d" % (max(0, self.nucleo_hp), self.nucleo_hpmax),
                           (170, 178, 192)))
            barra = (clamp(self.nucleo_hp / self.nucleo_hpmax, 0, 1),
                     (90, 220, 140) if self.nucleo_hp > self.nucleo_hpmax * 0.35 else (255, 100, 80))
        elif kind == "m":
            tx, ty, m = o
            titulo = "Veta de " + RES_INFO[m]["nombre"]; acento = RES_INFO[m]["color"]
            ax, ay = tx * TILE + 16, ty * TILE + 16
            req = "Taladro" if DUREZA[m] <= 1 else "Taladro Avanzado"
            lineas.append(("Dureza %d · Requiere: %s" % (DUREZA[m], req), (170, 178, 192)))
            lineas.append(("Coloca un taladro encima (B)", (150, 158, 172)))
            lineas.append(("O mantén E junto a la veta", (150, 158, 172)))
        else:
            tx, ty = o
            titulo = "Pared natural"; acento = (140, 146, 162)
            ax, ay = tx * TILE + 16, ty * TILE + 16
            lineas.append(("Impasable: bloquea unidades y balas", (170, 178, 192)))
            lineas.append(("Las tropas la rodean (A*)", (150, 158, 172)))
        w = 258
        h = 34 + len(lineas) * 17 + len(chips) * 20 + (12 if barra else 0)
        sx, sy = (ax - self.camx) * self.zoom, (ay - self.camy) * self.zoom
        txp = sx + 24
        if txp + w > ANCHO - 8: txp = sx - w - 24
        txp = clamp(txp, 8, ANCHO - w - 8)
        typ = clamp(sy - h / 2, 8, ALTO - h - 8)
        if not self.tip_listo or math.hypot(txp - self.tip_x, typ - self.tip_y) > 320:
            self.tip_x, self.tip_y = txp, typ; self.tip_listo = True
        else:
            self.tip_x += (txp - self.tip_x) * 0.35
            self.tip_y += (typ - self.tip_y) * 0.35
        px, py = int(self.tip_x), int(self.tip_y)
        lado = px if sx > px + w / 2 else px + w
        pygame.draw.line(surf, (94, 99, 114), (lado, py + h // 2), (int(sx), int(sy)), 1)
        pygame.draw.circle(surf, acento, (int(sx), int(sy)), 4, 1)
        caja(surf, px, py, w, h, alfa=238)
        pygame.draw.rect(surf, acento, (px, py + 4, 3, h - 8))
        txt(surf, titulo, px + 12, py + 7, 18, (240, 244, 252), bold=True)
        yy = py + 30
        for l, col in lineas:
            txt(surf, l, px + 12, yy, 14, col); yy += 17
        for etiqueta, dicc in chips:
            txt(surf, etiqueta, px + 12, yy, 14,
                (255, 110, 95) if etiqueta == "FALTA:" else (150, 158, 172))
            dib_chips(surf, dicc, px + 78, yy - 2, self.nucleo if etiqueta != "Botín:" else None)
            yy += 20
        if barra:
            frac, col = barra
            pygame.draw.rect(surf, (26, 30, 38), (px + 12, yy + 1, w - 24, 7), border_radius=2)
            pygame.draw.rect(surf, col, (px + 12, yy + 1, int((w - 24) * clamp(frac, 0, 1)), 7),
                             border_radius=2)

    # ------------------------------------------------ menús y paneles
    def dib_menu(self, surf):
        ed = self.edificios.get(self.menu_ed)
        if ed is None: self.menu_ed = None; return
        cfg = EDIFICIOS[ed.tipo]
        r = self.rect_menu
        caja(surf, r.x, r.y, r.w, r.h, alfa=238)
        self.menu_hits = []
        txt(surf, cfg["nombre"], r.x + 16, r.y + 12, 24, AMBAR, bold=True)
        xr = pygame.Rect(r.right - 36, r.y + 10, 26, 26)
        pygame.draw.rect(surf, (60, 40, 44), xr, border_radius=3)
        txt(surf, "X", xr.centerx, xr.centery, 18, (255, 150, 140), "center", bold=True)
        self.menu_hits.append((xr, "cerrar", None))
        if "lineas" in cfg:
            yy = r.y + 52
            for linea in cfg["lineas"]:
                L = LINEAS[linea]
                s = stats_unidad(linea, 1)
                row = pygame.Rect(r.x + 14, yy, r.w - 28, 62)
                paga = self.puede_pagar(L["costo"])
                pygame.draw.rect(surf, (30, 36, 46), row, border_radius=4)
                pygame.draw.rect(surf, (110, 230, 140) if L["clase"] == "apoyo" else (110, 170, 255),
                                 row, 1, border_radius=4)
                txt(surf, "%s  ·  %s" % (s["nombre"], L["nombre"]), row.x + 10, row.y + 6, 18,
                    (235, 240, 250), bold=True)
                dib_chips(surf, L["costo"], row.x + 10, row.y + 32, self.nucleo)
                txt(surf, "%ds" % L["tprod"], row.x + 190, row.y + 32, 15, (150, 158, 172))
                br = pygame.Rect(row.right - 118, row.y + 14, 104, 34)
                pygame.draw.rect(surf, (46, 66, 46) if paga else (56, 36, 36), br, border_radius=3)
                txt(surf, "PRODUCIR", br.centerx, br.centery, 16,
                    (140, 255, 170) if paga else (255, 120, 110), "center", bold=True)
                self.menu_hits.append((br, "producir", linea))
                yy += 72
            txt(surf, "Cola (%d/5):" % len(ed.cola), r.x + 16, yy + 4, 17, (190, 198, 212))
            for i in range(5):
                qr = pygame.Rect(r.x + 110 + i * 34, yy, 28, 28)
                pygame.draw.rect(surf, (26, 31, 40), qr, border_radius=3)
                pygame.draw.rect(surf, (70, 82, 102), qr, 1, border_radius=3)
                if i < len(ed.cola):
                    u0 = stats_unidad(ed.cola[i]["linea"], 1)
                    pygame.draw.circle(surf, u0["color"], qr.center, 8)
                    if i == 0:
                        frac = clamp(ed.prog / LINEAS[ed.cola[0]["linea"]]["tprod"], 0, 1)
                        pygame.draw.rect(surf, (140, 220, 255),
                                         (qr.x, qr.bottom - 3, int(qr.w * frac), 3))
            vr = pygame.Rect(r.right - 130, yy - 2, 116, 30)
            pygame.draw.rect(surf, (56, 44, 36), vr, border_radius=3)
            txt(surf, "Vaciar cola", vr.centerx, vr.centery, 15, (255, 200, 140), "center")
            self.menu_hits.append((vr, "vaciar", None))
            txt(surf, "Las unidades salen junto al puesto. Shift+clic para mandarlas.",
                r.x + 16, r.bottom - 30, 14, (130, 140, 155))
        else:
            N = cfg["tier"]
            txt(surf, "Acerca unidades T%d y las mejorará a T%d automáticamente." % (N - 1, N),
                r.x + 16, r.y + 46, 16, (190, 198, 212))
            yy = r.y + 76
            for linea in LINEAS.keys():
                s = stats_unidad(linea, N)
                txt(surf, "%s T%d (%s)" % (s["nombre"], N, LINEAS[linea]["nombre"]),
                    r.x + 16, yy, 16, TIER_COL[N - 1])
                dib_chips(surf, costo_mejora(linea, N), r.x + 250, yy - 2, self.nucleo)
                yy += 26
            estado = "ACTIVO" if ed.activo else "PAUSADO"
            ar = pygame.Rect(r.x + 16, yy + 8, 130, 32)
            pygame.draw.rect(surf, (46, 66, 46) if ed.activo else (60, 50, 36), ar, border_radius=3)
            txt(surf, estado, ar.centerx, ar.centery, 16,
                (140, 255, 170) if ed.activo else (255, 210, 130), "center", bold=True)
            self.menu_hits.append((ar, "activo", None))
            if ed.almacen:
                frac = clamp(ed.tprog / tiempo_mejora(N), 0, 1)
                txt(surf, "Mejorando: %s -> T%d" % (LINEAS[ed.almacen[0]]["nombres"][N - 2], N),
                    r.x + 160, yy + 14, 16, (200, 210, 225))
                pygame.draw.rect(surf, (26, 31, 40), (r.x + 16, yy + 50, r.w - 32, 8), border_radius=2)
                pygame.draw.rect(surf, TIER_COL[N - 1],
                                 (r.x + 16, yy + 50, int((r.w - 32) * frac), 8), border_radius=2)
            txt(surf, "Tiempo: %ds · Radio de captura: 100px" % tiempo_mejora(N),
                r.x + 16, r.bottom - 30, 14, (130, 140, 155))

    # ------------------------------------------------ ÁRBOL TECNOLÓGICO
    def layout_arbol(self):
        r = self.rect_inv
        por_id = {t["id"]: t for t in TECNOLOGIAS}
        prof = {}
        def nivel(t, visto=None):
            if t["id"] in prof: return prof[t["id"]]
            if "col" in t:
                prof[t["id"]] = int(t["col"]); return prof[t["id"]]
            visto = visto or set()
            if t["id"] in visto: return 0
            visto.add(t["id"])
            pads = [por_id[q] for q in t.get("reqs", []) if q in por_id]
            v = 0 if not pads else max(nivel(p, visto) for p in pads) + 1
            prof[t["id"]] = v; return v
        cols = {}
        for t in TECNOLOGIAS:
            cols.setdefault(nivel(t), []).append(t)
        ncol = max(cols) + 1 if cols else 1
        colw = (r.w - 36) // ncol
        nodew, nodeh = colw - 16, 54
        filas_ocup = {}
        maxfila = 7
        for t in TECNOLOGIAS:
            if "fila" in t:
                c = prof[t["id"]]
                filas_ocup.setdefault(c, set()).add(int(t["fila"]))
                maxfila = max(maxfila, int(t["fila"]))
        rowh = (r.h - 168) // (maxfila + 1)
        rowh = max(58, min(66, rowh))
        rects = {}
        for c, lst in cols.items():
            usados = filas_ocup.get(c, set())
            libre = 0
            for t in lst:
                if "fila" in t:
                    f = int(t["fila"])
                else:
                    while libre in usados: libre += 1
                    f = libre; usados.add(f); libre += 1
                rects[t["id"]] = pygame.Rect(r.x + 18 + c * colw,
                                             r.y + 78 + f * rowh, nodew, nodeh)
        return rects, prof, ncol, colw

    def dibujar_inv(self, surf):
        r = self.rect_inv
        caja(surf, r.x, r.y, r.w, r.h, alfa=246)
        txt(surf, "ÁRBOL TECNOLÓGICO", r.x + 18, r.y + 10, 26, AMBAR, bold=True)
        txt(surf, "Solo las raíces están abiertas. Cada nodo investigado expande sus ramas. [I] cerrar",
            r.x + 18, r.y + 42, 15, (150, 158, 172))
        txt(surf, "Investigadas: %d/%d" % (len(self.tecnologias), len(TECNOLOGIAS)),
            r.right - 18, r.y + 14, 16, (170, 200, 230), "topright", bold=True)
        rects, prof, ncol, colw = self.layout_arbol()
        for c in range(ncol):
            nom = "RAÍZ" if c == 0 else "NIVEL %d" % c
            txt(surf, nom, r.x + 18 + c * colw + (colw - 16) // 2, r.y + 62, 13,
                AMBAR if c == 0 else (120, 130, 148), "center", bold=True)
        por_id = {t["id"]: t for t in TECNOLOGIAS}
        # conexiones (codos)
        for t in TECNOLOGIAS:
            cr = rects.get(t["id"])
            if cr is None: continue
            for rq in t.get("reqs", []):
                pr = rects.get(rq)
                if pr is None: continue
                padre_hecho = rq in self.tecnologias
                hijo_hecho = t["id"] in self.tecnologias
                if padre_hecho and hijo_hecho: col = (90, 200, 130)
                elif padre_hecho: col = (200, 160, 80)
                else: col = (56, 62, 76)
                midx = (pr.right + cr.x) // 2
                pts = [(pr.right, pr.centery), (midx, pr.centery),
                       (midx, cr.centery), (cr.x, cr.centery)]
                pygame.draw.lines(surf, col, False, pts, 2)
        # nodos
        self.inv_hits = []
        mpos = raton()
        hover_tec = None
        for t in TECNOLOGIAS:
            nr = rects.get(t["id"])
            if nr is None: continue
            hecha = t["id"] in self.tecnologias
            disp = self.tec_disponible(t)
            paga = self.puede_pagar(t["costo"])
            hover = nr.collidepoint(mpos)
            if hover: hover_tec = t
            if hecha:
                fondo, borde = (30, 46, 38), (90, 210, 140)
            elif disp and paga:
                pul = 0.5 + 0.5 * math.sin(self.tiempo * 4)
                fondo = (56, 50, 34)
                borde = (int(200 + 55 * pul), int(160 + 30 * pul), 80)
            elif disp:
                fondo, borde = (34, 40, 52), (120, 150, 190)
            else:
                fondo, borde = (22, 25, 32), (58, 63, 76)
            if hover and not hecha:
                fondo = tuple(min(255, c + 14) for c in fondo)
            pygame.draw.rect(surf, fondo, nr, border_radius=5)
            pygame.draw.rect(surf, borde, nr, 2 if (disp and paga and not hecha) else 1,
                             border_radius=5)
            colnom = (235, 245, 238) if hecha else ((240, 240, 248) if disp else (110, 116, 130))
            txt(surf, recortar(t["nombre"], 15, nr.w - 34, bold=True),
                nr.x + 8, nr.y + 5, 15, colnom, bold=True)
            if hecha:
                cx0, cy0 = nr.right - 16, nr.y + 12
                pygame.draw.line(surf, (110, 235, 150), (cx0 - 5, cy0), (cx0 - 1, cy0 + 4), 2)
                pygame.draw.line(surf, (110, 235, 150), (cx0 - 1, cy0 + 4), (cx0 + 5, cy0 - 4), 2)
                txt(surf, "HECHO", nr.x + 8, nr.y + 32, 13, (110, 230, 150), bold=True)
            elif not disp:
                ccx, ccy = nr.right - 15, nr.y + 12
                pygame.draw.rect(surf, (150, 140, 100), (ccx - 4, ccy - 1, 8, 7))
                pygame.draw.arc(surf, (150, 140, 100), (ccx - 3, ccy - 7, 6, 7), 0, math.pi, 2)
                txt(surf, "Bloqueado", nr.x + 8, nr.y + 32, 13, (100, 106, 120))
            else:
                dib_chips(surf, t["costo"], nr.x + 8, nr.y + 30, self.nucleo)
            self.inv_hits.append((t, nr))
        # franja de detalle
        fr = pygame.Rect(r.x + 14, r.bottom - 76, r.w - 28, 64)
        pygame.draw.rect(surf, (14, 16, 22), fr, border_radius=4)
        pygame.draw.rect(surf, (70, 78, 94), fr, 1, border_radius=4)
        if hover_tec:
            t = hover_tec
            hecha = t["id"] in self.tecnologias
            disp = self.tec_disponible(t)
            txt(surf, t["nombre"], fr.x + 12, fr.y + 6, 18, AMBAR, bold=True)
            txt(surf, t["desc"], fr.x + 12, fr.y + 28, 14, (200, 208, 220))
            reqs = t.get("reqs", [])
            if reqs:
                txt(surf, "Requiere: " + ", ".join(self.nombre_tec(q) for q in reqs),
                    fr.x + 12, fr.y + 46, 13,
                    (110, 230, 150) if disp else (255, 170, 110))
            else:
                txt(surf, "Raíz: disponible desde el inicio", fr.x + 12, fr.y + 46, 13, (110, 230, 150))
            desb = self.desbloqueos_de(t["id"])
            if desb:
                txt(surf, recortar("Desbloquea: " + ", ".join(desb), 14, fr.w - 430),
                    fr.x + 420, fr.y + 6, 14, (150, 200, 255))
            dib_chips(surf, t["costo"], fr.x + 420, fr.y + 26, self.nucleo)
            if hecha:
                estado, col = "INVESTIGADO", (110, 230, 150)
            elif not disp:
                estado, col = "BLOQUEADO — investiga los padres", (255, 170, 110)
            elif self.puede_pagar(t["costo"]):
                estado, col = ">> CLIC PARA INVESTIGAR <<", (255, 225, 130)
            else:
                estado, col = "Faltan recursos", (255, 110, 95)
            txt(surf, estado, fr.x + 420, fr.y + 46, 14, col, bold=True)
        else:
            txt(surf, "Pasa el ratón por un nodo para ver requisitos y desbloqueos · clic para investigar",
                fr.x + 12, fr.y + 22, 15, (130, 140, 155))

    def dibujar_ayuda(self, surf):
        w, h = 680, 540
        x, y = (ANCHO - w) // 2, (ALTO - h) // 2
        caja(surf, x, y, w, h, alfa=240)
        txt(surf, "CONTROLES  [H para cerrar]", x + 16, y + 12, 23, AMBAR, bold=True)
        lineas = [
            "WASD / Flechas ..... mover la unidad · Ratón: apuntar",
            "Clic izq ........... disparar · Clic der: vender (50%)",
            "E (mantener) ....... minar un mineral cercano",
            "B .................. modo construcción (1-4 categoría, Q/E)",
            "Rueda .............. zoom · F: copiar bloque · G: cuadrícula",
            "Shift (mantener) ... mando de tropas (arrastrar, clic, C)",
            "Clic en puesto ..... menú de producción / mejora",
            "I .................. ÁRBOL TECNOLÓGICO",
            "  Solo las 4 raíces al inicio; cada nodo abre sus ramas.",
            "  Plastanio -> Fase -> Nucleonita: la cadena de nivel 3.",
            "T: velocidad x1/x2/x3 · N: llamar oleada (con bono)",
            "M: minimapa · P: pausa · J: objetivos · TAB: mods · F11",
            "",
            "RATÓN ENCIMA: ventana flotante con consume/produce/falta.",
            "Máquinas MK-II (Alto Horno, Autoclave, Cristalizador):",
            "  producen de 3 en 3. Sintetizador Nova: nucleonita.",
            "T4 exige plastanio · T5 exige fase y nucleonita.",
            "Torreta Pulsar: 6 disp/s · Torreta Singular: daño 120 área.",
            "Sobrevive a %d oleadas." % MAX_OLEADAS,
        ]
        yy = y + 46
        for l in lineas:
            txt(surf, l, x + 16, yy, 16, (205, 210, 220)); yy += 22

    def dibujar_dev(self, surf):
        r = self.rect_dev
        caja(surf, r.x, r.y, r.w, r.h, alfa=246)
        self.dev_hits = []
        txt(surf, "VENTANA DE DESARROLLADOR", r.x + 16, r.y + 10, 22, AMBAR, bold=True)
        txt(surf, "NOVA CORE " + VERSION, r.right - 16, r.y + 14, 14, (110, 120, 138), "topright")
        tabs = ["Mods", "API", "Registro"]
        for i, nom in enumerate(tabs):
            tr = pygame.Rect(r.x + 16 + i * 120, r.y + 40, 110, 26)
            act = self.dev["tab"] == i
            pygame.draw.rect(surf, (62, 54, 36) if act else (28, 31, 38), tr, border_radius=3)
            pygame.draw.rect(surf, AMBAR if act else (70, 76, 90), tr, 1, border_radius=3)
            txt(surf, nom, tr.centerx, tr.centery, 16,
                (245, 240, 230) if act else (150, 158, 172), "center", bold=act)
            self.dev_hits.append((tr, "tab", i))
        cont = pygame.Rect(r.x + 12, r.y + 74, r.w - 24, r.h - 122)
        pygame.draw.rect(surf, (14, 16, 22), cont, border_radius=4)
        mods = GESTOR.mods if GESTOR else []
        if self.dev["tab"] == 0:
            yy = cont.y + 8 - self.dev["scroll"]
            if not mods:
                txt(surf, "No hay mods en la carpeta mods/.", cont.x + 12, cont.y + 12, 17,
                    (150, 158, 172))
            for m in mods:
                expandido = m.id in self.dev["exp"]
                alto = 74 + (len(m.ajustes) * 26 + 8 if expandido else 0)
                row = pygame.Rect(cont.x + 6, yy, cont.w - 12, alto)
                if row.bottom > cont.y and row.y < cont.bottom:
                    pygame.draw.rect(surf, (26, 30, 38), row, border_radius=4)
                    borde = (255, 90, 80) if m.error else \
                            ((110, 230, 150) if m.habilitado else (80, 88, 102))
                    pygame.draw.rect(surf, borde, row, 1, border_radius=4)
                    txt(surf, "%s  v%s" % (m.nombre, m.version), row.x + 10, row.y + 6, 18,
                        (235, 240, 250), bold=True)
                    txt(surf, "por %s · %s" % (m.autor, m.desc[:64]), row.x + 10, row.y + 28, 14,
                        (150, 158, 172))
                    if m.error:
                        txt(surf, "ERROR (ver Registro) — recarga tras corregir", row.x + 10,
                            row.y + 46, 14, (255, 110, 95))
                    br = pygame.Rect(row.right - 250, row.y + 8, 70, 26)
                    pygame.draw.rect(surf, (46, 66, 46) if m.habilitado else (56, 44, 36),
                                     br, border_radius=3)
                    txt(surf, "ON" if m.habilitado else "OFF", br.centerx, br.centery, 15,
                        (140, 255, 170) if m.habilitado else (255, 200, 140), "center", bold=True)
                    self.dev_hits.append((br, "toggle", m))
                    rr = pygame.Rect(row.right - 172, row.y + 8, 84, 26)
                    pygame.draw.rect(surf, (40, 52, 70), rr, border_radius=3)
                    txt(surf, "Recargar", rr.centerx, rr.centery, 14, (150, 200, 255), "center")
                    self.dev_hits.append((rr, "reload", m))
                    er = pygame.Rect(row.right - 80, row.y + 8, 70, 26)
                    pygame.draw.rect(surf, (40, 46, 60), er, border_radius=3)
                    txt(surf, "Ajustes", er.centerx, er.centery, 14, (200, 205, 215), "center")
                    self.dev_hits.append((er, "expand", m))
                    if expandido:
                        sy = row.y + 66
                        for key, val in m.ajustes.items():
                            if sy + 24 > cont.bottom: break
                            txt(surf, key, row.x + 24, sy + 3, 15, (170, 180, 195), mono=True)
                            if isinstance(val, bool):
                                vr = pygame.Rect(row.x + 300, sy, 70, 22)
                                pygame.draw.rect(surf, (46, 66, 46) if val else (56, 44, 36),
                                                 vr, border_radius=3)
                                txt(surf, "true" if val else "false", vr.centerx, vr.centery, 14,
                                    (140, 255, 170) if val else (255, 200, 140), "center")
                                self.dev_hits.append((vr, "aj_bool", (m, key)))
                            elif isinstance(val, (int, float)):
                                mr = pygame.Rect(row.x + 300, sy, 24, 22)
                                pr = pygame.Rect(row.x + 404, sy, 24, 22)
                                for bx, acc in ((mr, "aj_menos"), (pr, "aj_mas")):
                                    pygame.draw.rect(surf, (40, 52, 70), bx, border_radius=3)
                                    txt(surf, "-" if acc == "aj_menos" else "+",
                                        bx.centerx, bx.centery, 16, (180, 210, 250), "center")
                                    self.dev_hits.append((bx, acc, (m, key)))
                                txt(surf, str(val), row.x + 352, sy + 3, 15, (230, 235, 245), mono=True)
                            else:
                                edit = self.dev["edit"]
                                en_ed = edit and edit[0] is m and edit[1] == key
                                vr = pygame.Rect(row.x + 300, sy, 240, 22)
                                pygame.draw.rect(surf, (30, 40, 54) if en_ed else (26, 31, 40),
                                                 vr, border_radius=3)
                                pygame.draw.rect(surf, (120, 190, 255) if en_ed else (70, 82, 102),
                                                 vr, 1, border_radius=3)
                                s = (edit[2] + "|") if en_ed else str(val)
                                txt(surf, s[:34], vr.x + 6, sy + 3, 14, (220, 228, 240), mono=True)
                                self.dev_hits.append((vr, "aj_str", (m, key)))
                            sy += 26
                yy += alto + 8
            self.dev["scroll"] = int(clamp(self.dev["scroll"], 0,
                                           max(0, yy + self.dev["scroll"] - cont.bottom + 20)))
        elif self.dev["tab"] == 1:
            lineas = API_DOC.splitlines()
            vis = (cont.h - 12) // 18
            self.dev["scroll_api"] = int(clamp(self.dev["scroll_api"], 0, max(0, len(lineas) - vis)))
            y0 = cont.y + 6
            for i in range(vis):
                idx = self.dev["scroll_api"] + i
                if idx >= len(lineas): break
                l = lineas[idx]
                col = (255, 200, 120) if (l and not l.startswith(" ") and l == l.upper()
                                          and any(c.isalpha() for c in l)) else (196, 204, 218)
                txt(surf, l, cont.x + 10, y0 + i * 18, 15, col, mono=True)
            txt(surf, "rueda: desplazar", cont.right - 10, cont.bottom - 18, 13,
                (110, 120, 138), "topright")
        else:
            lineas = self.registro
            vis = (cont.h - 12) // 18
            base = max(0, len(lineas) - vis - self.dev["scroll_log"])
            y0 = cont.y + 6
            for i in range(vis):
                idx = base + i
                if idx >= len(lineas): break
                t, col = lineas[idx]
                txt(surf, t[:130], cont.x + 10, y0 + i * 18, 14, col, mono=True)
        fy = r.bottom - 40
        botones = [("Abrir carpeta mods", "carpeta", None, 170),
                   ("Recargar todo", "reload_all", None, 140),
                   ("Copiar API", "copy_api", None, 120),
                   ("Cerrar [TAB]", "cerrar", None, 130)]
        fx = r.x + 16
        for nom, acc, p, w in botones:
            br = pygame.Rect(fx, fy, w, 28)
            pygame.draw.rect(surf, (40, 52, 70), br, border_radius=3)
            pygame.draw.rect(surf, (90, 120, 160), br, 1, border_radius=3)
            txt(surf, nom, br.centerx, br.centery, 15, (200, 220, 250), "center")
            self.dev_hits.append((br, acc, p))
            fx += w + 10

    def dibujar_intro(self, surf):
        k = clamp(self.intro_t / 2.1, 0, 1)
        y1 = int(ALTO * 0.10)
        for y0, h0 in ((y1, 170), (int(ALTO * 0.66), 150)):
            band = pygame.Surface((ANCHO, h0), pygame.SRCALPHA)
            band.fill((10, 11, 15, 170)); surf.blit(band, (0, y0))
        txt(surf, "NOVA CORE", ANCHO / 2, y1 + 44, 64, AMBAR, "center", bold=True)
        txt(surf, "%s · %s · semilla %d" % (MODOS[self.modo][0], DIFICULTADES[self.dificultad][0], self.semilla),
            ANCHO / 2, y1 + 94, 20, (170, 160, 140), "center")
        if k < 1:
            txt(surf, "NÚCLEO ATERRIZANDO" + "." * int(self.tiempo * 3 % 4),
                ANCHO / 2, y1 + 136, 24, (200, 210, 225), "center")
        else:
            txt(surf, "NÚCLEO DESPLEGADO", ANCHO / 2, y1 + 136, 24, (130, 255, 170), "center")
        txt(surf, "[Espacio] omitir", ANCHO / 2, int(ALTO * 0.66) + 70, 18, (150, 158, 172), "center")

    def dibujar_overlay(self, surf, titulo, sub, color):
        s = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        s.fill((8, 10, 14, 175))
        surf.blit(s, (0, 0))
        cy = ALTO // 2
        txt(surf, titulo, ANCHO / 2, cy - 110, 56, color, "center", bold=True)
        txt(surf, sub, ANCHO / 2, cy - 50, 22, (210, 215, 225), "center")
        txt(surf, "Tiempo: %02d:%02d · Estructuras: %d · Bajas: %d · Unidades: %d · Techs: %d" %
            (int(self.tiempo // 60), int(self.tiempo % 60), self.construidos,
             self.muertes, self.unidades_creadas, len(self.tecnologias)),
            ANCHO / 2, cy - 16, 18, (170, 178, 192), "center")
        txt(surf, "Partidas: %d · Victorias: %d · Mejor oleada: %d · Semilla: %d" %
            (STATS["partidas"], STATS["victorias"], STATS["mejor_oleada"], self.semilla),
            ANCHO / 2, cy + 10, 16, (130, 140, 158), "center")
        self.fin_hits = []; mp = raton()
        for i, (lab, acc) in enumerate((("Reintentar  [R]", "reintentar"), ("Nuevo mundo  [N]", "nueva"),
                                        ("Menú principal  [M]", "menu"))):
            r = pygame.Rect(ANCHO // 2 - 345 + i * 235, cy + 56, 220, 46)
            hov = r.collidepoint(mp)
            pygame.draw.rect(surf, (66, 58, 36) if hov else (32, 36, 48), r, border_radius=5)
            pygame.draw.rect(surf, AMBAR if hov else (90, 98, 118), r, 1, border_radius=5)
            txt(surf, lab, r.centerx, r.centery, 18, (255, 240, 215) if hov else (214, 220, 232), "center", bold=hov)
            self.fin_hits.append((r, acc))

    def dib_atajos(self, surf):
        if self.estado != "jugando": return
        items = [("B", "Construir"), ("I", "Árbol tech"), ("N", "Oleada ya"),
                 ("T", "Vel x%d" % self.vel_juego), ("Shift", "Mando"), ("H", "Ayuda")]
        x, y = 10, ALTO - 26
        for k, t in items:
            im = fuente(13, bold=True).render(k, True, (240, 236, 224))
            kw = im.get_width() + 12
            pygame.draw.rect(surf, (36, 40, 52), (x, y, kw, 19), border_radius=3)
            pygame.draw.rect(surf, (96, 104, 124), (x, y, kw, 19), 1, border_radius=3)
            surf.blit(im, (x + 6, y + 2))
            lab = fuente(14).render(t, True, (150, 158, 172))
            surf.blit(lab, (x + kw + 5, y + 2))
            x += kw + 5 + lab.get_width() + 14

    def dib_objetivo(self, surf):
        if self.estado != "jugando" or not self.obj_visible or self.obj_i >= len(OBJETIVOS): return
        ob = OBJETIVOS[self.obj_i]; r = self.rect_obj
        caja(surf, r.x, r.y, r.w, r.h, alfa=190)
        if self.obj_flash > 0:
            pygame.draw.rect(surf, (110, 230, 150), r, 2, border_radius=4)
        txt(surf, "OBJETIVO %d/%d" % (self.obj_i + 1, len(OBJETIVOS)), r.x + 10, r.y + 6, 13,
            AMBAR, bold=True)
        txt(surf, "[J] ocultar", r.right - 10, r.y + 7, 12, (110, 120, 138), "topright")
        txt(surf, recortar(ob["txt"], 14, r.w - 20), r.x + 10, r.y + 24, 14, (235, 240, 250))
        prog = int(min(ob["meta"], ob["prog"](self)))
        frac = clamp(prog / ob["meta"], 0, 1)
        pygame.draw.rect(surf, (30, 34, 42), (r.x + 10, r.y + 46, r.w - 20, 7), border_radius=2)
        pygame.draw.rect(surf, (110, 230, 150) if frac >= 1 else AMBAR,
                         (r.x + 10, r.y + 46, int((r.w - 20) * frac), 7), border_radius=2)
        txt(surf, "%d/%d" % (prog, ob["meta"]), r.right - 10, r.y + 57, 12, (170, 178, 192), "topright")
        if ob["rec"]:
            txt(surf, "Premio:", r.x + 10, r.y + 58, 13, (150, 158, 172))
            dib_chips(surf, ob["rec"], r.x + 62, r.y + 56)

    def dibujar_pausa(self, surf):
        s = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        s.fill((8, 10, 14, 190)); surf.blit(s, (0, 0))
        filas = ["continuar", "ayuda", "sonido", "volumen", "guardar", "menu", "salir"]
        w = 380; paso = 48; h = 84 + len(filas) * paso + 34
        x, y = (ANCHO - w) // 2, (ALTO - h) // 2
        caja(surf, x, y, w, h, alfa=242)
        txt(surf, "PAUSA", ANCHO / 2, y + 16, 36, AMBAR, "midtop", bold=True)
        mpos = raton()
        self.pausa_hits = []
        for i, acc in enumerate(filas):
            br = pygame.Rect(x + 30, y + 74 + i * paso, w - 60, 40)
            if acc == "volumen":
                vol = STATS.get("volumen", 0.8)
                for rr, lab, a2 in ((pygame.Rect(br.x, br.y, 44, 40), "-", "vol-"),
                                    (pygame.Rect(br.right - 44, br.y, 44, 40), "+", "vol+")):
                    hv = rr.collidepoint(mpos)
                    pygame.draw.rect(surf, (50, 56, 72) if hv else (30, 34, 44), rr, border_radius=4)
                    pygame.draw.rect(surf, AMBAR if hv else (80, 88, 104), rr, 1, border_radius=4)
                    txt(surf, lab, rr.centerx, rr.centery, 22, (240, 244, 252), "center", bold=True)
                    self.pausa_hits.append((rr, a2))
                barra = pygame.Rect(br.x + 56, br.y + 16, br.w - 112, 8)
                pygame.draw.rect(surf, (30, 34, 44), barra, border_radius=3)
                pygame.draw.rect(surf, AMBAR, (barra.x, barra.y, int(barra.w * vol), barra.h), border_radius=3)
                txt(surf, "Volumen %d%%" % round(vol * 100), br.centerx, br.y + 6, 12, (170, 178, 192), "center")
                continue
            lab = {"continuar": "Continuar  [P]", "ayuda": "Controles  [H]",
                   "sonido": "Sonido: " + ("ACTIVADO" if STATS["sonido"] else "SILENCIADO"),
                   "guardar": "Guardar partida  [F5]", "menu": "Menú principal", "salir": "Salir del juego"}[acc]
            peligro = acc in ("menu", "salir"); conf = self.conf == acc
            if conf: lab = "¿Seguro? Pulsa de nuevo"
            hover = br.collidepoint(mpos)
            fondo = (88, 40, 40) if conf else (50, 56, 72) if hover else (30, 34, 44)
            borde = (255, 120, 100) if (conf or (peligro and hover)) else AMBAR if hover else (80, 88, 104)
            pygame.draw.rect(surf, fondo, br, border_radius=4)
            pygame.draw.rect(surf, borde, br, 1, border_radius=4)
            txt(surf, lab, br.centerx, br.centery, 18, (240, 244, 252), "center", bold=hover)
            self.pausa_hits.append((br, acc))
        txt(surf, "%s · semilla %d" % (MODOS[self.modo][0], self.semilla),
            ANCHO / 2, y + h - 26, 14, (130, 140, 158), "center")

    def flechas_borde(self, surf):
        if not self.oleada_activa: return
        n = 0
        for e in self.enemigos:
            sx, sy = (e.x - self.camx) * self.zoom, (e.y - self.camy) * self.zoom
            if 20 <= sx <= ANCHO - 20 and 20 <= sy <= ALTO - 20: continue
            px, py = clamp(sx, 26, ANCHO - 26), clamp(sy, 26, ALTO - 26)
            ang = math.atan2(sy - ALTO / 2, sx - ANCHO / 2)
            col = (255, 170, 60) if e.aire else (255, 80, 70)
            pts = [(px + math.cos(ang) * 10, py + math.sin(ang) * 10),
                   (px + math.cos(ang + 2.6) * 7, py + math.sin(ang + 2.6) * 7),
                   (px + math.cos(ang - 2.6) * 7, py + math.sin(ang - 2.6) * 7)]
            pygame.draw.polygon(surf, col, pts)
            n += 1
            if n >= 14: break

    def dibujar(self):
        pant = self.pant
        vista, _ = self.get_vista(self.vw, self.vh)
        self.dibujar_mundo(vista)
        pygame.transform.scale(vista, (ANCHO, ALTO), pant)
        if STATS.get("vineta", True): pant.blit(self.vineta, (0, 0))
        if self.estado == "menu":
            self.dibujar_menu_principal(pant)
            if self.dev["abierta"]: self.dibujar_dev(pant)
            return
        if self.flash_nucleo > 0:
            self.vineta_roja.set_alpha(int(120 * clamp(self.flash_nucleo / 0.35, 0, 1)))
            pant.blit(self.vineta_roja, (0, 0))
        self.flechas_borde(pant)
        self.dibujar_hud(pant)
        self.dib_tooltip(pant)
        if self.menu_ed is not None: self.dib_menu(pant)
        if self.inv_abierta: self.dibujar_inv(pant)
        if self.pausa and self.estado == "jugando" and not self.dev["abierta"]:
            self.dibujar_pausa(pant)
        if self.ayuda: self.dibujar_ayuda(pant)
        if self.estado == "intro": self.dibujar_intro(pant)
        if self.estado == "gameover":
            self.dibujar_overlay(pant, "NÚCLEO DESTRUIDO",
                                 "Oleadas superadas: %d" % max(0, self.oleada - 1), (255, 110, 90))
        if self.estado == "victoria":
            self.dibujar_overlay(pant, "¡VICTORIA!",
                                 "Sobreviviste a las %d oleadas" % MAX_OLEADAS, (130, 255, 160))
        if self.dev["abierta"]: self.dibujar_dev(pant)

    # ------------------------------------------------ bucle principal
    def ejecutar(self, pant=None):
        reloj = pygame.time.Clock()
        while True:
            dt = min(reloj.tick(FPS) / 1000.0, 0.05)
            v = pygame.display.get_surface()
            if v is not None and v.get_size() != self.win_size:
                self.on_resize(*v.get_size())
            self.eventos()
            reps = self.vel_juego if (self.estado == "jugando" and not self.pausa) else 1
            for _ in range(reps):
                self.actualizar(dt)
            self.dibujar()
            self.presentar()
            pygame.display.flip()

# ============================================================ MAIN
def main():
    global GESTOR
    try:
        pygame.mixer.pre_init(22050, -16, 1, 512)
    except Exception:
        pass
    pygame.init()
    cargar_stats()
    try:
        if STATS.get("pantalla_completa"):
            pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            pygame.display.set_mode((BASE_W, BASE_H), pygame.RESIZABLE)
    except Exception:
        pygame.display.set_mode((BASE_W, BASE_H))
    pygame.display.set_caption("NOVA CORE — v%s" % VERSION.split("-")[0])
    init_sonidos()
    guardar_stats()          # crea novacore_datos.json junto al ejecutable
    juego = Juego()
    GESTOR = GestorMods(juego)
    GESTOR.evento("al_iniciar")
    juego.refrescar_save()
    juego.ejecutar()

if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        try:
            with open(os.path.join(BASE_DIR, "novacore_error.log"), "a", encoding="utf-8") as f:
                f.write("--- %s ---\n" % time.strftime("%Y-%m-%d %H:%M:%S"))
                f.write(traceback.format_exc() + "\n")
        except Exception:
            pass
        raise
