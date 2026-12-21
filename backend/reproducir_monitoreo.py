"""Repite antes/después en un directorio nuevo sin alterar el código original."""
from datetime import datetime
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile


def main():
    backend = Path(__file__).resolve().parent
    evidencia = backend.parent / "evidencias" / "semana_viii"
    destino = evidencia / ("repeticion_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    destino.mkdir()
    with tempfile.TemporaryDirectory() as temporal:
        base = Path(temporal) / "base"
        shutil.copytree(evidencia / "base_v0.2.0", base)
        shutil.copy2(backend / "monitoreo_compra.py", base)
        for fase, origen in (("antes", base), ("despues", backend)):
            salida = subprocess.run(
                [sys.executable, str(origen / "monitoreo_compra.py"),
                 "--fase", fase, "--salida", str(destino)],
                cwd=origen, check=True, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"}
            )
            (destino / f"monitoreo_{fase}.txt").write_text(salida.stdout, encoding="utf-8")
            print(salida.stdout)
    resumen = subprocess.run(
        [sys.executable, str(backend / "comparar_monitoreo.py"), str(destino)],
        check=True, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"}
    )
    (destino / "comparacion.txt").write_text(resumen.stdout, encoding="utf-8")
    print(resumen.stdout)
    print("Registros nuevos:", destino)


if __name__ == "__main__":
    main()
