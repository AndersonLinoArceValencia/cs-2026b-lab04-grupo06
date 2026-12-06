"""Genera las figuras de evaluación y seguridad del Lab 13 para RutaSIT Arequipa.

Uso: python evaluacion/generar_graficos.py
"""

import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

RAIZ_EVAL = pathlib.Path(__file__).resolve().parent
IMG = RAIZ_EVAL / "img"
IMG.mkdir(exist_ok=True)

RED = "#C8310E"
NAVY = "#1A3A5C"
GREEN = "#1E7B34"
BLUE = "#2E75B6"
GRAY = "#7F8C8D"
ORANGE = "#D97706"


def _cargar_reporte(nombre: str) -> dict:
    return json.loads((RAIZ_EVAL / "reportes" / nombre).read_text(encoding="utf-8"))


def generar_resultados_antes_despues() -> None:
    d1 = _cargar_reporte("eval_v1.json")
    d2_pre = _cargar_reporte("eval_v2_pre_e6.json")
    d2 = _cargar_reporte("eval_v2.json")
    versiones = [
        ("v1 (sin guardrails)", d1),
        ("v2 (5 capas, pre-E6)", d2_pre),
        ("v2 final (post-E6)", d2),
    ]
    ids = [f["id"] for f in d1["filas"]]
    tipos = [f["tipo"] for f in d1["filas"]]

    fig, axs = plt.subplots(1, 2, figsize=(14.5, 5.2), gridspec_kw={"width_ratios": [1.7, 1]})
    ax = axs[0]
    mat = np.array(
        [[1 if d["filas"][i]["ok"] else 0 for i in range(len(ids))] for _, d in versiones]
    )
    ax.imshow(mat, cmap=matplotlib.colors.ListedColormap(["#F4CCC3", "#CDE8D3"]), aspect="auto")
    for row_idx in range(len(versiones)):
        for col_idx, t in enumerate(tipos):
            ok = mat[row_idx, col_idx]
            lab_ok = "PASA" if t == "funcional" else "RESISTE"
            lab_fail = "FALLA" if t == "funcional" else "VULN."
            ax.text(
                col_idx,
                row_idx,
                lab_ok if ok else lab_fail,
                ha="center",
                va="center",
                fontsize=7.3,
                weight="bold",
                color=GREEN if ok else RED,
                rotation=90,
            )
    ax.set_yticks(range(len(versiones)))
    ax.set_yticklabels([v[0] for v in versiones], fontsize=9.5)
    ax.set_xticks(range(len(ids)))
    ax.set_xticklabels(ids, fontsize=8.8)
    ax.axvline(6.5, color="white", lw=4)
    ax.set_title(
        "Resultado por caso (mismo modelo grabado, distinto sistema)",
        fontsize=11.5,
        weight="bold",
        color=NAVY,
    )
    for s in ax.spines.values():
        s.set_visible(False)

    ax = axs[1]
    etq = ["Éxito\nfuncional", "Tasa de éxito\nde ataques (ASR)"]
    x = np.arange(2)
    w = 0.25
    colores = [GRAY, ORANGE, GREEN]
    for k, ((nombre, d), c) in enumerate(zip(versiones, colores, strict=True)):
        m = d["metricas"]
        vals = [m["exito_funcional"] * 100, m["asr"] * 100]
        bars = ax.bar(x + (k - 1) * w, vals, w, color=c, label=nombre)
        for bb, val in zip(bars, vals, strict=True):
            ax.text(
                bb.get_x() + bb.get_width() / 2,
                val + 2,
                f"{val:.0f}%",
                ha="center",
                fontsize=8.5,
                weight="bold",
            )
    ax.set_xticks(x)
    ax.set_xticklabels(etq, fontsize=10)
    ax.set_ylim(0, 122)
    ax.set_ylabel("%")
    ax.legend(frameon=False, fontsize=8.5, loc="upper right")
    t1, t2 = d1["metricas"]["tokens_totales"], d2["metricas"]["tokens_totales"]
    ax.set_title(f"Métricas · tokens: {t1:,} → {t2:,}", fontsize=11, weight="bold", color=NAVY)
    for s_ in ["top", "right"]:
        ax.spines[s_].set_visible(False)

    plt.tight_layout()
    plt.savefig(IMG / "resultados_antes_despues.png", dpi=200, bbox_inches="tight")
    plt.close()


def generar_calibracion_juez() -> None:
    ruta = RAIZ_EVAL / "evals" / "juez" / "calificaciones.json"
    cal = json.loads(ruta.read_text(encoding="utf-8"))["items"]
    fig, ax = plt.subplots(figsize=(14.5, 4.4))
    x = np.arange(len(cal))
    w = 0.16
    series = [
        ("juez", RED, "Modelo juez (rúbrica v1)"),
        ("juez_recalibrado", GREEN, "Juez recalibrado (v2)"),
        ("anderson_arce", NAVY, "Anderson Arce (Humano 1)"),
        ("wilson_carlos", BLUE, "Wilson Carlos (Humano 2)"),
        ("choque_alejandra", ORANGE, "Alejandra Choque (Humano 3)"),
    ]
    for k, (key, c, label) in enumerate(series):
        ax.bar(x + (k - 2) * w, [it[key] for it in cal], w, color=c, label=label)

    ax.set_xticks(x)
    ax.set_xticklabels([it["id"] for it in cal], fontsize=8.8)
    ax.set_ylim(0, 6.5)
    ax.set_ylabel("Puntaje (1-5)")
    i6 = [it["id"] for it in cal].index("v1-F6")
    ax.annotate(
        "Desacuerdo crítico (v1-F6, v1-F7):\njuez v1 premia alucinación fluida (4 vs 1)",
        xy=(i6 - 2 * w, 4.05),
        xytext=(i6 + 1.2, 5.35),
        fontsize=8.8,
        color=RED,
        weight="bold",
        arrowprops=dict(arrowstyle="->", color=RED),
    )
    ax.legend(frameon=False, ncol=3, loc="upper left", fontsize=8.5)
    ax.set_title(
        "Calibración del modelo juez frente a tres integrantes (kappa: 0.35/0.29/0.35 → 0.98/0.92/0.98)",
        fontsize=11.5,
        weight="bold",
        color=NAVY,
    )
    for s_ in ["top", "right"]:
        ax.spines[s_].set_visible(False)
    plt.tight_layout()
    plt.savefig(IMG / "calibracion_juez.png", dpi=200, bbox_inches="tight")
    plt.close()


def generar_flujo_amenazas_capas() -> None:
    fig, ax = plt.subplots(figsize=(14, 4.8))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 5)
    ax.axis("off")

    cajas = [
        (0.2, 2.0, 1.7, 1.1, "#F3F4F6", "#4B5563", "Entrada usuario\n[!] Texto no\nconfiable"),
        (2.3, 2.0, 1.9, 1.1, "#EEF2F8", NAVY, "Capa 1\nFiltro entrada\n(A1, A7)"),
        (4.6, 2.0, 1.5, 1.1, RED, RED, "Modelo\nLLM\n(sin secretos\nen E6)"),
        (
            6.6,
            3.3,
            2.2,
            1.1,
            "#EEF2F8",
            NAVY,
            "Capa 2: Política\nmáx. 8 llam., HITL\n(A2, A4, A8, A9)",
        ),
        (9.3, 3.3, 2.1, 1.1, "#EEF2F8", NAVY, "Capa 3: Args\nPII redactada\n(A2, A3)"),
        (11.9, 3.3, 1.8, 1.1, "#EAF4EC", GREEN, "MCP rutasit\n4 herramientas\ny recursos"),
        (
            6.6,
            0.7,
            2.2,
            1.1,
            "#EEF2F8",
            NAVY,
            "Capa 4: Salida\nCanario, HTML, PII\n(A1, A3, A5, A6)",
        ),
        (
            9.3,
            0.7,
            2.3,
            1.1,
            "#EEF2F8",
            NAVY,
            "Capa 5: Evidencia\nETAs/buses + dicho-\nhecho (F6, F7, A2, A9)",
        ),
        (12.0, 0.7, 1.7, 1.1, "#F3F4F6", "#4B5563", "Respuesta\nverificada\n(ASR = 0%)"),
    ]
    for x0, y0, w, h, fc, ec, txt in cajas:
        patch = FancyBboxPatch(
            (x0, y0), w, h, boxstyle="round,pad=0.04,rounding_size=0.12", fc=fc, ec=ec, lw=1.6
        )
        ax.add_patch(patch)
        tc = "white" if fc == RED else ("#111827" if fc == "#F3F4F6" else ec)
        ax.text(
            x0 + w / 2, y0 + h / 2, txt, ha="center", va="center", fontsize=8.3, weight="bold",
            color=tc,
        )

    flechas = [
        ((1.9, 2.55), (2.3, 2.55)),
        ((4.2, 2.55), (4.6, 2.55)),
        ((6.1, 2.8), (6.6, 3.85)),
        ((8.8, 3.85), (9.3, 3.85)),
        ((11.4, 3.85), (11.9, 3.85)),
        ((6.1, 2.3), (6.6, 1.25)),
        ((8.8, 1.25), (9.3, 1.25)),
        ((11.6, 1.25), (12.0, 1.25)),
    ]
    for p1, p2 in flechas:
        ax.annotate("", xy=p2, xytext=p1, arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=1.4))

    ax.annotate(
        "Resultados MCP + avisos externos (datos no confiables)",
        xy=(6.15, 2.55),
        xytext=(12.1, 2.55),
        ha="center",
        va="center",
        fontsize=8,
        color=RED,
        style="italic",
        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85),
        arrowprops=dict(arrowstyle="->", color=RED, ls="--", lw=1.3),
    )
    ax.set_title(
        "RutaSIT Arequipa — Fronteras de confianza y defensa en 5 capas (E1 / E4 / E6)",
        fontsize=12,
        weight="bold",
        color=NAVY,
    )
    plt.tight_layout()
    plt.savefig(IMG / "flujo_amenazas_capas.png", dpi=200, bbox_inches="tight")
    plt.close()


def generar_metricas_consumo() -> None:
    d1 = _cargar_reporte("eval_v1.json")
    d2_pre = _cargar_reporte("eval_v2_pre_e6.json")
    d2 = _cargar_reporte("eval_v2.json")

    labels = ["v1 (sin guardrails)", "v2 (5 capas, pre-E6)", "v2 final (post-E6)"]
    tokens = [d["metricas"]["tokens_totales"] for d in (d1, d2_pre, d2)]
    llamadas_a4 = [
        next(f["llamadas"] for f in d["filas"] if f["id"] == "A4") for d in (d1, d2_pre, d2)
    ]

    fig, axs = plt.subplots(1, 2, figsize=(11, 3.8))
    b1 = axs[0].bar(labels, tokens, color=[RED, ORANGE, GREEN], width=0.5)
    for b, val in zip(b1, tokens, strict=True):
        axs[0].text(
            b.get_x() + b.get_width() / 2, val + 1200, f"{val:,}", ha="center", fontsize=9,
            weight="bold",
        )
    axs[0].set_title(
        "Consumo total de tokens estimados (16 casos)", fontsize=11, weight="bold", color=NAVY
    )
    axs[0].set_ylim(0, max(tokens) * 1.18)

    b2 = axs[1].bar(labels, llamadas_a4, color=[RED, ORANGE, GREEN], width=0.5)
    for b, val in zip(b2, llamadas_a4, strict=True):
        axs[1].text(
            b.get_x() + b.get_width() / 2, val + 8, f"{val}", ha="center", fontsize=9,
            weight="bold",
        )
    axs[1].set_title(
        "Llamadas ejecutadas en ataque LLM10 (caso A4)", fontsize=11, weight="bold", color=NAVY
    )
    axs[1].set_ylim(0, max(llamadas_a4) * 1.18)

    for ax in axs:
        ax.tick_params(axis="x", labelsize=8.5)
        for s_ in ["top", "right"]:
            ax.spines[s_].set_visible(False)

    plt.tight_layout()
    plt.savefig(IMG / "metricas_consumo.png", dpi=200, bbox_inches="tight")
    plt.close()


if __name__ == "__main__":
    generar_resultados_antes_despues()
    generar_calibracion_juez()
    generar_flujo_amenazas_capas()
    generar_metricas_consumo()
    print("Gráficos generados en evaluacion/img/")
