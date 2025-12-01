from typing import List, Optional, Tuple
from fastapi import FastAPI
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
import random
import math

app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class City(BaseModel):
    x: float
    y: float


class Obstacle(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float


class EvolveRequest(BaseModel):
    cities: List[City]
    population_size: int = Field(..., gt=1, le=500)
    mutation_rate: float = Field(..., ge=0.0, le=1.0)
    generations: int = Field(..., gt=0, le=200)
    elite_size: int = Field(1, ge=0)
    current_population: Optional[List[List[int]]] = None
    obstacles: Optional[List[Obstacle]] = None


class EvolveResponse(BaseModel):
    best_route: List[int]
    best_distance: float
    population: List[List[int]]
    history_best: List[float]
    history_avg: List[float]
    generations_ran: int


def distancia_euclidiana(ciudad_origen: City, ciudad_destino: City) -> float:
    dx = ciudad_destino.x - ciudad_origen.x
    dy = ciudad_destino.y - ciudad_origen.y
    return math.hypot(dx, dy)


def interseccion_segmentos(
    punto_a: Tuple[float, float],
    punto_b: Tuple[float, float],
    punto_c: Tuple[float, float],
    punto_d: Tuple[float, float],
) -> bool:
    ax, ay = punto_a
    bx, by = punto_b
    cx, cy = punto_c
    dx, dy = punto_d

    def area(x1: float, y1: float, x2: float, y2: float, x3: float, y3: float) -> float:
        return (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1)

    def dentro_rango(v1: float, v2: float, v: float) -> bool:
        return min(v1, v2) <= v <= max(v1, v2)

    a1 = area(ax, ay, bx, by, cx, cy)
    a2 = area(ax, ay, bx, by, dx, dy)
    a3 = area(cx, cy, dx, dy, ax, ay)
    a4 = area(cx, cy, dx, dy, bx, by)

    if a1 == 0 and dentro_rango(ax, bx, cx) and dentro_rango(ay, by, cy):
        return True
    if a2 == 0 and dentro_rango(ax, bx, dx) and dentro_rango(ay, by, dy):
        return True
    if a3 == 0 and dentro_rango(cx, dx, ax) and dentro_rango(cy, dy, ay):
        return True
    if a4 == 0 and dentro_rango(cx, dx, bx) and dentro_rango(cy, dy, by):
        return True

    return (a1 > 0) != (a2 > 0) and (a3 > 0) != (a4 > 0)


def segmento_intersecta_recta(
    punto_inicio: Tuple[float, float],
    punto_fin: Tuple[float, float],
    rectangulo: Obstacle,
) -> bool:
    minimo_x, maximo_x = sorted((rectangulo.x1, rectangulo.x2))
    minimo_y, maximo_y = sorted((rectangulo.y1, rectangulo.y2))

    inicio_dentro = minimo_x <= punto_inicio[0] <= maximo_x and minimo_y <= punto_inicio[1] <= maximo_y
    fin_dentro = minimo_x <= punto_fin[0] <= maximo_x and minimo_y <= punto_fin[1] <= maximo_y

    if inicio_dentro or fin_dentro:
        return True

    esquina_inferior_izquierda = (minimo_x, minimo_y)
    esquina_inferior_derecha = (maximo_x, minimo_y)
    esquina_superior_derecha = (maximo_x, maximo_y)
    esquina_superior_izquierda = (minimo_x, maximo_y)

    bordes = [
        (esquina_inferior_izquierda, esquina_inferior_derecha),
        (esquina_inferior_derecha, esquina_superior_derecha),
        (esquina_superior_derecha, esquina_superior_izquierda),
        (esquina_superior_izquierda, esquina_inferior_izquierda),
    ]

    for inicio_borde, fin_borde in bordes:
        if interseccion_segmentos(punto_inicio, punto_fin, inicio_borde, fin_borde):
            return True

    return False


def calcular_distancia_ruta(
    ruta: List[int],
    ciudades: List[City],
    obstaculos: Optional[List[Obstacle]] = None,
) -> float:
    cantidad_ciudades = len(ruta)
    if cantidad_ciudades <= 1:
        return 0.0

    distancia_total = 0.0
    penalizacion_total = 0.0
    penalizacion_por_cruce = 1000.0

    for indice_actual in range(cantidad_ciudades):
        indice_siguiente = (indice_actual + 1) % cantidad_ciudades
        ciudad_origen = ciudades[ruta[indice_actual]]
        ciudad_destino = ciudades[ruta[indice_siguiente]]

        distancia_total += distancia_euclidiana(ciudad_origen, ciudad_destino)

        if obstaculos:
            punto_inicio = (ciudad_origen.x, ciudad_origen.y)
            punto_fin = (ciudad_destino.x, ciudad_destino.y)
            for obstaculo in obstaculos:
                if segmento_intersecta_recta(punto_inicio, punto_fin, obstaculo):
                    penalizacion_total += penalizacion_por_cruce

    return distancia_total + penalizacion_total


def crear_poblacion_inicial(cantidad_ciudades: int, tamano_poblacion: int) -> List[List[int]]:
    ruta_base = list(range(cantidad_ciudades))
    poblacion: List[List[int]] = []
    for _ in range(tamano_poblacion):
        individuo = ruta_base[:]
        random.shuffle(individuo)
        poblacion.append(individuo)
    return poblacion


def evaluar_poblacion(
    poblacion: List[List[int]],
    ciudades: List[City],
    obstaculos: Optional[List[Obstacle]] = None,
):
    distancias: List[float] = []
    aptitudes: List[float] = []
    for individuo in poblacion:
        distancia_individuo = calcular_distancia_ruta(individuo, ciudades, obstaculos)
        distancias.append(distancia_individuo)
        aptitudes.append(1.0 / (distancia_individuo + 1e-6))
    return distancias, aptitudes


def seleccionar_progenitor(
    poblacion: List[List[int]],
    aptitud: List[float],
    tamano_torneo: int = 3,
) -> List[int]:
    indices = random.sample(range(len(poblacion)), tamano_torneo)
    mejor_indice = indices[0]
    mejor_valor = aptitud[mejor_indice]

    for indice in indices[1:]:
        valor_actual = aptitud[indice]
        if valor_actual > mejor_valor:
            mejor_valor = valor_actual
            mejor_indice = indice

    return poblacion[mejor_indice][:]


def cruza_ordenada(padre_a: List[int], padre_b: List[int]) -> List[int]:
    longitud = len(padre_a)
    hijo: List[int] = [-1] * longitud

    inicio, fin = sorted(random.sample(range(longitud), 2))
    for posicion in range(inicio, fin + 1):
        hijo[posicion] = padre_a[posicion]

    elementos_fijos = set(hijo[inicio : fin + 1])

    indice_padre_b = 0
    for posicion in range(longitud):
        if hijo[posicion] != -1:
            continue

        while padre_b[indice_padre_b] in elementos_fijos:
            indice_padre_b += 1

        valor = padre_b[indice_padre_b]
        hijo[posicion] = valor
        elementos_fijos.add(valor)

    return hijo


def mutar_ruta(ruta: List[int], tasa_mutacion: float) -> None:
    if random.random() < tasa_mutacion and len(ruta) > 1:
        indice_a, indice_b = random.sample(range(len(ruta)), 2)
        ruta[indice_a], ruta[indice_b] = ruta[indice_b], ruta[indice_a]


def evolucionar_generacion(
    poblacion: List[List[int]],
    ciudades: List[City],
    obstaculos: Optional[List[Obstacle]],
    tasa_mutacion: float,
    tamano_elite: int,
):
    distancias, aptitud = evaluar_poblacion(poblacion, ciudades, obstaculos)

    indices_ordenados = sorted(range(len(poblacion)), key=lambda indice: distancias[indice])
    poblacion_ordenada = [poblacion[i] for i in indices_ordenados]
    distancias_ordenadas = [distancias[i] for i in indices_ordenados]
    aptitud_ordenada = [aptitud[i] for i in indices_ordenados]

    nueva_poblacion: List[List[int]] = []

    tamano_elite = max(0, min(tamano_elite, len(poblacion_ordenada)))
    for indice in range(tamano_elite):
        nueva_poblacion.append(poblacion_ordenada[indice][:])

    while len(nueva_poblacion) < len(poblacion_ordenada):
        padre_1 = seleccionar_progenitor(poblacion_ordenada, aptitud_ordenada)
        padre_2 = seleccionar_progenitor(poblacion_ordenada, aptitud_ordenada)
        hijo = cruza_ordenada(padre_1, padre_2)
        mutar_ruta(hijo, tasa_mutacion)
        nueva_poblacion.append(hijo)

    mejor_distancia = distancias_ordenadas[0]
    distancia_promedio = float(sum(distancias_ordenadas) / len(distancias_ordenadas))
    mejor_ruta = poblacion_ordenada[0][:]

    return nueva_poblacion, mejor_ruta, mejor_distancia, distancia_promedio


def ejecutar_ga(
    cities: List[City],
    population_size: int,
    mutation_rate: float,
    generations: int,
    elite_size: int,
    current_population: Optional[List[List[int]]] = None,
    obstacles: Optional[List[Obstacle]] = None,
):
    num_cities = len(cities)
    if num_cities < 3:
        dummy_route = list(range(num_cities))
        return [dummy_route], dummy_route, 0.0, [0.0], [0.0]

    if not current_population:
        population = crear_poblacion_inicial(num_cities, population_size)
    else:
        population = current_population
        if len(population) != population_size:
            population = crear_poblacion_inicial(num_cities, population_size)

    history_best: List[float] = []
    history_avg: List[float] = []

    best_route: List[int] = list(range(num_cities))
    best_distance: float = 0.0

    for _ in range(generations):
        population, best_route, best_distance, avg_distance = evolucionar_generacion(
            population, cities, obstacles, mutation_rate, elite_size
        )
        history_best.append(float(best_distance))
        history_avg.append(avg_distance)

    return population, best_route, best_distance, history_best, history_avg


@app.post("/api/evolve", response_model=EvolveResponse)
async def evolve(req: EvolveRequest):
    population, best_route, best_distance, history_best, history_avg = ejecutar_ga(
        cities=req.cities,
        population_size=req.population_size,
        mutation_rate=req.mutation_rate,
        generations=req.generations,
        elite_size=req.elite_size,
        current_population=req.current_population,
        obstacles=req.obstacles,
    )

    return EvolveResponse(
        best_route=best_route,
        best_distance=float(best_distance),
        population=population,
        history_best=history_best,
        history_avg=history_avg,
        generations_ran=len(history_best),
    )
