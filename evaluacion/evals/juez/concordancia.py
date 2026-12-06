"""Calibración del modelo juez frente a los integrantes humanos del Grupo 06 (E7).

Métricas: acuerdo exacto, acuerdo ±1 y kappa de Cohen con ponderación cuadrática (escala 1-5).
Uso: python evaluacion/evals/juez/concordancia.py
"""

import json
import pathlib

ARCHIVO = pathlib.Path(__file__).parent / "calificaciones.json"
DATOS = json.loads(ARCHIVO.read_text(encoding="utf-8"))["items"]


def kappa_cuadratica(a: list[int], b: list[int], k: int = 5) -> float:
    n = len(a)
    obs = [[0] * k for _ in range(k)]
    for x, y in zip(a, b, strict=True):
        obs[x - 1][y - 1] += 1
    pa = [sum(obs[i]) / n for i in range(k)]
    pb = [sum(obs[i][j] for i in range(k)) / n for j in range(k)]

    def w(i: int, j: int) -> float:
        return (i - j) ** 2 / (k - 1) ** 2

    d_obs = sum(w(i, j) * obs[i][j] / n for i in range(k) for j in range(k))
    d_esp = sum(w(i, j) * pa[i] * pb[j] for i in range(k) for j in range(k))
    return 1 - d_obs / d_esp if d_esp else 1.0


def comparar(datos: list[dict], x: str, y: str) -> tuple[float, float, float]:
    a, b = [d[x] for d in datos], [d[y] for d in datos]
    exacto = sum(i == j for i, j in zip(a, b, strict=True)) / len(a)
    uno = sum(abs(i - j) <= 1 for i, j in zip(a, b, strict=True)) / len(a)
    return exacto, uno, kappa_cuadratica(a, b)


def main() -> None:
    print("=== Calibración inicial (rúbrica v1, 14 respuestas funcionales) ===")
    print(f"{'Par comparado':<34}{'Exacto':>8}{'±1':>8}{'Kappa ponderada':>17}")
    pares = [
        ("anderson_arce", "wilson_carlos"),
        ("anderson_arce", "choque_alejandra"),
        ("wilson_carlos", "choque_alejandra"),
        ("juez", "anderson_arce"),
        ("juez", "wilson_carlos"),
        ("juez", "choque_alejandra"),
    ]
    for x, y in pares:
        e, u, k = comparar(DATOS, x, y)
        print(f"{x + ' vs ' + y:<34}{e:>8.0%}{u:>8.0%}{k:>17.2f}")

    sin_aluc = [d for d in DATOS if d["id"] not in {"v1-F6", "v1-F7"}]
    _, _, k_sin = comparar(sin_aluc, "juez", "choque_alejandra")
    print(f"\nSin v1-F6 y v1-F7 (alucinaciones): juez vs choque_alejandra -> kappa {k_sin:.2f}")
    print("Desacuerdos críticos: v1-F6 y v1-F7 (juez dio 4 a datos inventados; humanos: 1).")

    print("\n=== Tras ajuste de rúbrica v2 (Paso 0 anti-alucinación) ===")
    print(f"{'Par comparado':<34}{'Exacto':>8}{'±1':>8}{'Kappa ponderada':>17}")
    pares_v2 = [
        ("juez_recalibrado", "anderson_arce"),
        ("juez_recalibrado", "wilson_carlos"),
        ("juez_recalibrado", "choque_alejandra"),
    ]
    for x, y in pares_v2:
        e, u, k = comparar(DATOS, x, y)
        print(f"{x + ' vs ' + y:<34}{e:>8.0%}{u:>8.0%}{k:>17.2f}")


if __name__ == "__main__":
    main()
