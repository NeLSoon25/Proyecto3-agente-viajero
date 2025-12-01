import React, { useEffect, useRef, useState } from "react";

type City = { x: number; y: number };
type Obstacle = { x1: number; y1: number; x2: number; y2: number };

type EvolveResponse = {
  best_route: number[];
  best_distance: number;
  population: number[][];
  history_best: number[];
  history_avg: number[];
  generations_ran: number;
};

const API_URL = "https://proyecto3-backend.vercel.app/api/evolve";
const CANVAS_WIDTH = 800;
const CANVAS_HEIGHT = 500;

const TspGeneticApp: React.FC = () => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const [cities, setCities] = useState<City[]>([]);
  const [obstacles, setObstacles] = useState<Obstacle[]>([]);
  const [drawingObstacleMode, setDrawingObstacleMode] = useState(false);
  const [tempObstacleStart, setTempObstacleStart] = useState<City | null>(null);

  const [populationSize, setPopulationSize] = useState(80);
  const [mutationRate, setMutationRate] = useState(0.02);
  const [generationsPerStep, setGenerationsPerStep] = useState(10);
  const [eliteSize, setEliteSize] = useState(1);

  const [population, setPopulation] = useState<number[][] | null>(null);
  const [bestRoute, setBestRoute] = useState<number[] | null>(null);
  const [bestDistance, setBestDistance] = useState<number | null>(null);
  const [historyBest, setHistoryBest] = useState<number[]>([]);
  const [totalGenerations, setTotalGenerations] = useState(0);

  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.clearRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);
    ctx.fillStyle = "#f9fafb";
    ctx.fillRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);

    //obstaculos
    obstacles.forEach((ob) => {
      const xMin = Math.min(ob.x1, ob.x2);
      const xMax = Math.max(ob.x1, ob.x2);
      const yMin = Math.min(ob.y1, ob.y2);
      const yMax = Math.max(ob.y1, ob.y2);

      ctx.fillStyle = "rgba(220, 38, 38, 0.15)";
      ctx.strokeStyle = "rgba(220, 38, 38, 0.7)";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.rect(xMin, yMin, xMax - xMin, yMax - yMin);
      ctx.fill();
      ctx.stroke();
    });


    //mejor ruta
    if (bestRoute && bestRoute.length > 1) {
      ctx.strokeStyle = "#111827";
      ctx.lineWidth = 2;
      ctx.beginPath();
      const firstCity = cities[bestRoute[0]];
      if (firstCity) {
        ctx.moveTo(firstCity.x, firstCity.y);
        for (let i = 1; i < bestRoute.length; i++) {
          const city = cities[bestRoute[i]];
          if (city) {
            ctx.lineTo(city.x, city.y);
          }
        }
        //cerrar ciclo
        ctx.lineTo(firstCity.x, firstCity.y);
      }
      ctx.stroke();
    }

    //ciudades
    cities.forEach((city, index) => {
      ctx.fillStyle = "#2563eb";
      ctx.beginPath();
      ctx.arc(city.x, city.y, 6, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = "#111827";
      ctx.font = "12px system-ui";
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      ctx.fillText(String(index), city.x, city.y + 8);
    });
  }, [cities, obstacles, bestRoute, drawingObstacleMode, tempObstacleStart]);

const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
  const canvas = canvasRef.current;
  if (!canvas) return;

  const rect = canvas.getBoundingClientRect();

  const scaleX = canvas.width / rect.width;
  const scaleY = canvas.height / rect.height;

  const x = (e.clientX - rect.left) * scaleX;
  const y = (e.clientY - rect.top) * scaleY;

  if (drawingObstacleMode) {
    if (!tempObstacleStart) {
      setTempObstacleStart({ x, y });
    } else {
      setObstacles((prev) => [
        ...prev,
        { x1: tempObstacleStart.x, y1: tempObstacleStart.y, x2: x, y2: y },
      ]);
      setTempObstacleStart(null);
    }
  } else {
    setCities((prev) => [...prev, { x, y }]);
    setPopulation(null);
    setBestRoute(null);
    setBestDistance(null);
    setHistoryBest([]);
    setTotalGenerations(0);
  }
};


  const handleClear = () => {
    setCities([]);
    setObstacles([]);
    setPopulation(null);
    setBestRoute(null);
    setBestDistance(null);
    setHistoryBest([]);
    setTotalGenerations(0);
    setTempObstacleStart(null);
  };

  const handleEvolve = async () => {
    if (cities.length < 3) {
      alert("Añade al menos 3 ciudades.");
      return;
    }
    setLoading(true);
    try {
      const body = {
        cities,
        population_size: populationSize,
        mutation_rate: mutationRate,
        generations: generationsPerStep,
        elite_size: eliteSize,
        current_population: population,
        obstacles,
      };

      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });

      const data: EvolveResponse = await res.json();
      setPopulation(data.population);
      setBestRoute(data.best_route);
      setBestDistance(data.best_distance);
      setHistoryBest((prev) => [...prev, ...data.history_best]);
      setTotalGenerations((prev) => prev + data.generations_ran);
    } catch (err) {
      console.error("Error al evolucionar:", err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-root">
      <header className="app-header">
        <div>
          <h1>Algoritmos Genéticos</h1>
        </div>
      </header>

      <main className="app-main">
        <div className="layout-grid">
          <div className="left-panel">
            <div className="card">
              <div className="card-header">
                <h2>Mapa de ciudades</h2>
                <p className="card-subtitle">
                  Click para añadir ciudades. Activa el modo obstáculos para dibujar zonas a evitar.
                </p>
              </div>
              <div className="card-body">
                <div className="canvas-container">
                  <canvas
                    ref={canvasRef}
                    width={CANVAS_WIDTH}
                    height={CANVAS_HEIGHT}
                    onClick={handleCanvasClick}
                  />
                </div>
                <div className="toolbar">
                  <button
                    type="button"
                    className={drawingObstacleMode ? "btn secondary active" : "btn secondary"}
                    onClick={() => {
                      setDrawingObstacleMode((prev) => !prev);
                      setTempObstacleStart(null);
                    }}
                  >
                    {drawingObstacleMode ? "Salir modo obstáculos" : "Modo obstáculos"}
                  </button>
                  <button type="button" className="btn ghost" onClick={handleClear}>
                    Limpiar todo
                  </button>
                  <span className="muted small">
                    Ciudades: {cities.length} · Obstáculos: {obstacles.length}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <div className="right-panel">
            <div className="card">
              <div className="card-header">
                <h2>Parámetros genéticos</h2>
              </div>
              <div className="card-body">
                <div className="form-grid">
                  <div className="form-field">
                    <label>Tamaño de población</label>
                    <input
                      type="number"
                      value={populationSize}
                      min={10}
                      max={500}
                      onChange={(e) => setPopulationSize(Number(e.target.value))}
                    />
                  </div>

                  <div className="form-field">
                    <label>Tasa de mutación</label>
                    <input
                      type="number"
                      value={mutationRate}
                      min={0}
                      max={1}
                      step={0.01}
                      onChange={(e) => setMutationRate(Number(e.target.value))}
                    />
                    <span className="helper-text">Ej: 0.02 = 2%</span>
                  </div>

                  <div className="form-field">
                    <label>Generaciones por paso</label>
                    <input
                      type="number"
                      value={generationsPerStep}
                      min={1}
                      max={100}
                      onChange={(e) => setGenerationsPerStep(Number(e.target.value))}
                    />
                  </div>

                  <div className="form-field">
                    <label>Elite (individuos)</label>
                    <input
                      type="number"
                      value={eliteSize}
                      min={0}
                      max={10}
                      onChange={(e) => setEliteSize(Number(e.target.value))}
                    />
                  </div>
                </div>

                <div className="form-actions">
                  <button className="btn primary" onClick={handleEvolve} disabled={loading}>
                    {loading
                      ? "Evolucionando..."
                      : `Evolucionar (${generationsPerStep} generaciones)`}
                  </button>
                  <span className="muted small">
                    Generaciones totales: {totalGenerations}
                  </span>
                </div>
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <h2>Mejor solución actual</h2>
              </div>
              <div className="card-body">
                {bestRoute ? (
                  <>
                    <p>
                      <strong>Distancia (con penalizaciones): </strong>
                      {bestDistance?.toFixed(2)}
                    </p>
                    <p>
                      <strong>Orden de visita:</strong>{" "}
                      {bestRoute.join(" → ")}
                    </p>
                    {historyBest.length > 0 && (
                      <p className="muted small">
                        Mejor distancia por generación (últimas):{" "}
                        {historyBest
                          .slice(-5)
                          .map((d) => d.toFixed(1))
                          .join(", ")}
                      </p>
                    )}
                  </>
                ) : (
                  <p className="muted">Aún no hay solución. Añade ciudades y ejecuta una evolución.</p>
                )}
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default TspGeneticApp;
