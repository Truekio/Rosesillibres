# Bot de trading automático (acciones / ETFs)

Estrategia: cruce de medias (20/50) + filtro RSI + stop-loss del 5%, solo largos,
riesgo del 1% del capital por operación (máx. 25% en un valor). Todo se edita en `config.py`.

## Pasos

1. `pip install -r requirements.txt`
2. **Backtest:** `python backtest.py --start 2015-01-01` (compara con comprar y mantener)
3. Crea una cuenta gratis en alpaca.markets, activa *Paper Trading* y genera las claves API.
4. `export ALPACA_KEY=... ALPACA_SECRET=...`
5. `python bot.py --dry-run` (solo muestra lo que haría)
6. `python bot.py` (paper trading con dinero ficticio). Prográmalo una vez al día tras el cierre
   (por ejemplo, cron a las 22:30 hora de España en días laborables).

## Seguridad

- Por defecto opera en paper trading. `--live` pide confirmación escrita.
- Para parar el bot: crea un archivo vacío llamado `STOP` en la carpeta.
- Prueba al menos 1-3 meses en paper antes de plantearte dinero real, y empieza con poco.

## Aviso

Esto es un proyecto educativo, no asesoramiento financiero. Un backtest bueno no garantiza
beneficios futuros y se puede perder dinero. El backtest usa comisiones simplificadas
(0,05% por operación) y no incluye impuestos.
