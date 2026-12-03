#!/usr/bin/env python3
"""Calcula la cobertura de pruebas por capa (Dominio, Datos, Presentación) desde lcov.info."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

GENERATED_SUFFIXES = (".g.dart", ".freezed.dart")
GENERATED_FILES = {"firebase_options.dart"}

DOMAIN_PURE_SERVICES = {
    "calculadora_promedio.dart",
    "calculos_evaluaciones.dart",
    "calculos_multinivel.dart",
    "calculos_prioridades.dart",
    "datos_graficos.dart",
    "lector_reporte_notas.dart",
    "simulador_curso_service.dart",
}

LAYERS = ("Dominio", "Datos", "Presentación")


def is_generated_file(normalized_path: str) -> bool:
    """Devuelve True si el archivo es generado por herramientas y debe excluirse."""
    name = normalized_path.rsplit("/", 1)[-1]
    return name in GENERATED_FILES or normalized_path.endswith(GENERATED_SUFFIXES)


def classify_layer(normalized_path: str) -> str | None:
    """Clasifica un archivo Dart de lib/ en Dominio, Datos o Presentación."""
    if not normalized_path.startswith("lib/") and "/lib/" not in normalized_path:
        return None
    rel = normalized_path.split("lib/", 1)[-1]

    if rel.startswith(("models/", "utils/")):
        return "Dominio"
    if rel.startswith("services/"):
        filename = rel.rsplit("/", 1)[-1]
        return "Dominio" if filename in DOMAIN_PURE_SERVICES else "Datos"
    if rel.startswith(("data/", "repositories/")):
        return "Datos"
    if rel.startswith(("screens/", "widgets/", "providers/", "theme/")) or rel == "main.dart":
        return "Presentación"
    return "Presentación"


def parse_lcov(lcov_path: Path) -> dict[str, tuple[int, int]]:
    """Lee un archivo LCOV y acumula (lineas_cubiertas, lineas_totales) por capa."""
    totals: dict[str, list[int]] = {layer: [0, 0] for layer in LAYERS}
    current_layer: str | None = None

    with lcov_path.open("r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if line.startswith("SF:"):
                norm = line[3:].replace("\\", "/")
                current_layer = None if is_generated_file(norm) else classify_layer(norm)
            elif line.startswith("LH:") and current_layer is not None:
                totals[current_layer][0] += int(line[3:])
            elif line.startswith("LF:") and current_layer is not None:
                totals[current_layer][1] += int(line[3:])
            elif line == "end_of_record":
                current_layer = None

    return {layer: (vals[0], vals[1]) for layer, vals in totals.items()}


def pct(covered: int, total: int) -> float:
    return (covered / total * 100.0) if total > 0 else 0.0


def build_markdown(
    layer_stats: dict[str, tuple[int, int]],
    thresholds: dict[str, float] | None = None,
) -> str:
    """Construye la tabla Markdown de cobertura por capa y total global."""
    lines = [
        "## Cobertura de pruebas por capa",
        "",
        "| Capa | Líneas cubiertas | Líneas totales | Porcentaje | Umbral | Estado |",
        "| --- | ---: | ---: | ---: | ---: | :---: |",
    ]
    total_cov = 0
    total_lines = 0

    for layer in LAYERS:
        cov, tot = layer_stats[layer]
        total_cov += cov
        total_lines += tot
        val = pct(cov, tot)
        if thresholds and layer in thresholds:
            thr = thresholds[layer]
            status = "OK" if val >= thr else "FALLO"
            thr_str = f"{thr:.0f}%"
        else:
            status = "-"
            thr_str = "-"
        lines.append(f"| {layer} | {cov} | {tot} | {val:.2f}% | {thr_str} | {status} |")

    global_pct = pct(total_cov, total_lines)
    lines.append(f"| **Total global** | **{total_cov}** | **{total_lines}** | **{global_pct:.2f}%** | - | - |")
    lines.append("")
    return "\n".join(lines)


def check_thresholds(
    layer_stats: dict[str, tuple[int, int]],
    thresholds: dict[str, float],
) -> list[str]:
    """Retorna mensajes de error para cada capa que no alcance su umbral."""
    failures: list[str] = []
    for layer in LAYERS:
        if layer not in thresholds:
            continue
        cov, tot = layer_stats[layer]
        measured = pct(cov, tot)
        thr = thresholds[layer]
        if measured < thr:
            failures.append(
                f"ERROR de cobertura en capa '{layer}': "
                f"medido {measured:.2f}% ({cov}/{tot}), umbral requerido {thr:.2f}%."
            )
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Calcula cobertura por capa desde lcov.info")
    parser.add_argument("--lcov", default="coverage/lcov.info", help="Ruta al archivo lcov.info")
    parser.add_argument("--summary-file", default=os.environ.get("GITHUB_STEP_SUMMARY"), help="Archivo de resumen")
    parser.add_argument("--markdown-out", default=None, help="Archivo donde guardar la tabla Markdown")
    parser.add_argument("--min-dominio", type=float, default=None, help="Umbral mínimo (%%) para Dominio")
    parser.add_argument("--min-datos", type=float, default=None, help="Umbral mínimo (%%) para Datos")
    parser.add_argument("--min-presentacion", type=float, default=None, help="Umbral mínimo (%%) para Presentación")
    args = parser.parse_args()

    lcov_path = Path(args.lcov)
    if not lcov_path.is_file():
        print(f"No se encontró el archivo LCOV: {lcov_path}", file=sys.stderr)
        return 1

    thresholds: dict[str, float] = {}
    if args.min_dominio is not None:
        thresholds["Dominio"] = args.min_dominio
    if args.min_datos is not None:
        thresholds["Datos"] = args.min_datos
    if args.min_presentacion is not None:
        thresholds["Presentación"] = args.min_presentacion

    stats = parse_lcov(lcov_path)
    markdown = build_markdown(stats, thresholds if thresholds else None)
    print(markdown)

    if args.markdown_out:
        out_path = Path(args.markdown_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(markdown, encoding="utf-8")

    if args.summary_file:
        with Path(args.summary_file).open("a", encoding="utf-8") as sf:
            sf.write(markdown + "\n")

    failures = check_thresholds(stats, thresholds)
    if failures:
        for msg in failures:
            print(msg, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
