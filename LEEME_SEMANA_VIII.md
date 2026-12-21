# GlowCare - Semana VIII: monitoreo y optimización

Esta copia de trabajo fue preparada a partir del ZIP de `main` (commit de origen
`8b7c0eba05e5488cd558c1840996807b4ab495c6`, correspondiente a la base de la semana VII).
No se han hecho cambios en el repositorio remoto. La prueba usa datos de demostración
y una pasarela simulada; no utiliza tarjetas ni realiza cobros reales.

## Cómo comprobar la práctica (Python 3.10+)

Desde Git Bash, abre la carpeta de este proyecto y ejecuta:

```bash
cd backend
python validar.py
python reproducir_monitoreo.py
```

Si el comando python no funciona en Windows, prueba `py`. No se necesitan
dependencias externas. Usa una terminal con UTF-8.

La validación ejecuta las 20 pruebas anteriores y 5 nuevas. La reproducción
usa una copia temporal del código base guardado en evidencias, sin reemplazar
tu código optimizado. Los registros nuevos se guardan en una carpeta
`evidencias/semana_viii/repeticion_...`; no sustituyen los registros originales.
Los tiempos pueden variar según el equipo.

## Evidencias originales

En `evidencias/semana_viii/`:

- 01_validacion_antes.txt: salida de 20 pruebas originales.
- 02_monitoreo_antes.txt: salida real antes de modificar el código.
- 03_validacion_despues.txt: salida real de 25 pruebas.
- 04_monitoreo_despues.txt: salida real posterior.
- 05_comparacion.txt: cálculo a partir de los CSV originales.
- 06_cambio.diff: cambios en los dos módulos.
- antes/despues_solicitudes.csv y antes/despues_rondas.csv: datos sin redondear.
- base_v0.2.0/: copia de los dos módulos originales del ZIP, para reproducción.

El experimento mide Compras.comprar en una instancia compartida en memoria,
con 5 rondas para 1 pedido y 5 rondas para 10 pedidos concurrentes por fase.
Cada ronda reinicia el inventario y la pasarela; los pedidos son distintos y
hay stock suficiente. Se simulan 100 ms de espera de autorización. Se realiza
una ronda de calentamiento por carga, excluida de los datos. No es una prueba
de una API desplegada, una base de datos ni un proveedor real de pagos.

## Archivos de código cambiados o incorporados

- backend/compra.py: reduce la sección protegida por Lock; Event por pedido.
- backend/semana_iii/GlowCare_Pagos_Strategy.py: protege el contador de intentos.
- backend/test_concurrencia_compra.py: casos CP-14 a CP-18.
- backend/monitoreo_compra.py: medición.
- backend/comparar_monitoreo.py: cálculo de comparación.
- backend/reproducir_monitoreo.py: repetición segura de ambas fases.

No modifica la configuración existente de GitHub Actions. Su comando
`python validar.py` descubre las cinco nuevas pruebas automáticamente.

## Integrar los cambios en tu repositorio (opcional para la evidencia del curso)

En tu clon de GitHub actualizado, primero verifica `git status` y que estás
en la rama main. Confirma que no hay cambios sin guardar. Crea una rama nueva
(`git switch -c mejora/monitoreo-semana-viii`). Copia los seis archivos de
código indicados, este LEEME y la carpeta de evidencias (no copies __pycache__
ni las rondas de repetición). Repite la validación. Revisa `git diff` y
`git status`, agrega solo estos cambios, crea un commit y sube la rama:

```bash
git add backend/compra.py backend/semana_iii/GlowCare_Pagos_Strategy.py backend/test_concurrencia_compra.py backend/monitoreo_compra.py backend/comparar_monitoreo.py backend/reproducir_monitoreo.py LEEME_SEMANA_VIII.md evidencias/semana_viii
git commit -m "Optimizar concurrencia y monitorear compras"
git push -u origin mejora/monitoreo-semana-viii
```

Abre un Pull Request a main en GitHub y comprueba el resultado de Actions
antes de fusionarlo. No es necesario afirmar que se ha publicado hasta tener
evidencia real de la ejecución remota.
