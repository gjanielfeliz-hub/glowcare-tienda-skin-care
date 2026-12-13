import subprocess
import sys

grupos = [
    ["pruebas_semana_iii.py", "semana_iii"],
    ["semana_iii/GlowCare_Pagos_Strategy.py", "-v"],
    ["-m", "unittest", "discover", "-v"],
]
for argumentos in grupos:
    subprocess.run([sys.executable, *argumentos], check=True)
print("GlowCare | Validación completa")
