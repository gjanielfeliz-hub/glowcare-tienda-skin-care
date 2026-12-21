"""Resume los CSV de ambas fases y calcula la reducción de latencia."""
import argparse
import csv
from pathlib import Path
from statistics import mean


def leer(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def resumen(carpeta, fase, carga):
    detalles = [r for r in leer(carpeta / f"{fase}_solicitudes.csv")
                if int(r["carga"]) == carga]
    rondas = [r for r in leer(carpeta / f"{fase}_rondas.csv")
              if int(r["carga"]) == carga]
    tiempos = [float(r["respuesta_ms"]) for r in detalles]
    return (mean(tiempos), max(tiempos),
            mean(float(r["total_ms"]) for r in rondas),
            sum(r["estado"] == "APROBADO" for r in detalles),
            sum(int(r["intentos"]) for r in rondas), len(detalles))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("carpeta", type=Path)
    args = parser.parse_args()
    for carga in (1, 10):
        antes = resumen(args.carpeta, "antes", carga)
        despues = resumen(args.carpeta, "despues", carga)
        print(f"\nCARGA: {carga} compra(s) simultánea(s)")
        print("Indicador                 Antes      Después    Reducción")
        for label, a, d in zip(("Respuesta media (ms)", "Respuesta máxima (ms)",
                                "Lote medio (ms)"), antes[:3], despues[:3]):
            print(f"{label:24} {a:10.2f} {d:10.2f} {(a-d)/a*100:10.2f}%")
        print(f"Aprobadas: {antes[3]}/{antes[5]} -> {despues[3]}/{despues[5]}")
        print(f"Autorizaciones: {antes[4]} -> {despues[4]}")


if __name__ == "__main__":
    main()
