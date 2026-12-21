"""Semana VIII: prueba controlada de Compras.comprar, sin cobros reales."""
import argparse
import csv
import hashlib
import platform
import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from threading import Barrier
from time import perf_counter, sleep

from compra import Compras
from semana_iii.GlowCare_Pagos_Strategy import PasarelaSimulada, SolicitudPago


class PasarelaConLatencia(PasarelaSimulada):
    """Reutiliza la pasarela del proyecto y simula 100 ms de espera de red."""
    def autorizar(self, monto, referencia_demo):
        sleep(0.100)
        return super().autorizar(monto, referencia_demo)


def medir(carga, ronda):
    pasarela = PasarelaConLatencia()
    compras = Compras({"solar": carga}, pasarela)
    solicitud = SolicitudPago(Decimal("1250"), "DEMO-APRUEBA")
    inicio = Barrier(carga + 1)

    def ejecutar(i):
        inicio.wait(timeout=10)
        t0 = perf_counter()
        estado = compras.comprar(f"GC-{i:03d}", "solar", 1, solicitud)
        t1 = perf_counter()
        return i, estado, t0, t1

    with ThreadPoolExecutor(max_workers=carga) as grupo:
        futuros = [grupo.submit(ejecutar, i) for i in range(carga)]
        inicio.wait(timeout=10)
        respuestas = [f.result(timeout=30) for f in futuros]

    total_ms = (max(r[3] for r in respuestas) -
                min(r[2] for r in respuestas)) * 1000
    registros = [
        {"carga": carga, "ronda": ronda, "pedido": f"GC-{i:03d}",
         "estado": estado, "respuesta_ms": (t1 - t0) * 1000}
        for i, estado, t0, t1 in respuestas
    ]
    aprobadas = sum(r["estado"] == "APROBADO" for r in registros)
    assert aprobadas == carga, registros
    assert pasarela.intentos == carga, pasarela.intentos
    assert compras.stock["solar"] == 0, compras.stock
    assert len(compras.pedidos) == carga
    tiempos = [r["respuesta_ms"] for r in registros]
    resumen = dict(carga=carga, ronda=ronda,
                   promedio_ms=statistics.mean(tiempos),
                   maximo_ms=max(tiempos), total_ms=total_ms,
                   aprobadas=aprobadas, intentos=pasarela.intentos,
                   stock_final=compras.stock["solar"])
    return registros, resumen


def guardar(path, filas):
    with path.open("w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fase", required=True, choices=["antes", "despues"])
    parser.add_argument("--salida", type=Path, default=Path("../evidencias/semana_viii"))
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=True)
    print(f"GlowCare | Monitoreo {args.fase.upper()} | {datetime.now(timezone.utc).isoformat()}")
    print(f"Python {platform.python_version()} | {platform.system()} {platform.machine()}")
    for nombre in ("compra.py", "semana_iii/GlowCare_Pagos_Strategy.py", "monitoreo_compra.py"):
        path = Path(__file__).resolve().parent / nombre
        print(f"SHA256 {nombre}: {hashlib.sha256(path.read_bytes()).hexdigest()}")
    print("Pasarela simulada: 100 ms | 5 rondas por carga | pedidos distintos")
    print("Carga Ronda  Promedio(ms)  Maximo(ms)  Lote(ms)  OK  Intentos  Stock")
    detalles, resumenes = [], []
    for carga in (1, 10):
        medir(carga, 0)  # calentamiento, no incluido en resultados
        for ronda in range(1, 6):
            registros, resumen = medir(carga, ronda)
            detalles.extend(registros)
            resumenes.append(resumen)
            r = resumen
            print(f"{carga:5} {ronda:5} {r['promedio_ms']:13.2f} {r['maximo_ms']:11.2f} "
                  f"{r['total_ms']:9.2f} {r['aprobadas']:3} {r['intentos']:9} {r['stock_final']:6}")
    guardar(args.salida / f"{args.fase}_solicitudes.csv", detalles)
    guardar(args.salida / f"{args.fase}_rondas.csv", resumenes)
    for carga in (1, 10):
        rs = [r for r in resumenes if r["carga"] == carga]
        ds = [d for d in detalles if d["carga"] == carga]
        print(f"Carga {carga}: {len(ds)} solicitudes; "
              f"media {statistics.mean(d['respuesta_ms'] for d in ds):.2f} ms; "
              f"maximo {max(d['respuesta_ms'] for d in ds):.2f} ms; "
              f"tiempo medio de lote {statistics.mean(r['total_ms'] for r in rs):.2f} ms; "
              f"aprobadas {sum(r['aprobadas'] for r in rs)}/{len(ds)}; "
              f"autorizaciones {sum(r['intentos'] for r in rs)}")
    print("CSV guardados. Validaciones de inventario y aprobaciones: OK.")


if __name__ == "__main__":
    main()
