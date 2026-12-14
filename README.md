# Cazador Google AI — Fase 1 (100% Gratuita)

Monitor legal y gratuito ($0 USD) para detectar novedades, lanzamientos y promociones de **Google AI Ultra / Pro**, filtrando solo alertas clasificadas como **`REAL`** y enviándolas por **Telegram** y **Correo electrónico**.

## Fuentes incluidas
1. **Telegram público (`https://t.me/s/<canal>`)** cada 30 min (sin API key ni login).
2. **Google Alerts (RSS)** cada 30 min (opcional, agregando tus feeds RSS en `.env`).
3. **SerpApi (Free Tier — 250 búsquedas/mes gratis)** cada 2 horas entre `06:30` y `21:30 America/Bogota`, con tope local de seguridad (`SERPAPI_MONTHLY_LIMIT=240`).

## Instalación

```powershell
cd C:\Users\treeee\cazador-google-ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

## Configuración (`.env`)
Edita `.env` con tus datos (nunca subas `.env` a Git):
- **Telegram:** `TELEGRAM_BOT_TOKEN` (de `@BotFather`) y `TELEGRAM_CHAT_ID` (de `@userinfobot`).
- **Correo (Gmail):** `SMTP_USER`, `SMTP_PASS` (*Contraseña de aplicación* de Google) y `ALERT_EMAIL_TO`.
- **SerpApi:** `SERPAPI_API_KEY` (cuenta gratuita en `serpapi.com`, sin tarjeta).
- **Enfriamiento:** `TOPIC_COOLDOWN_HOURS=24` → máximo **1 alerta por tema** cada 24 h (ej. `google_ai_ultra_promo`), aunque aparezcan varios enlaces distintos. Evita recibir el mismo aviso 4 veces al día.

## Uso

1. **Probar envío de alertas (Telegram + Correo):**
   ```powershell
   python -m src.main --test-alerts
   ```

2. **Ejecutar una sola revisión manual:**
   ```powershell
   python -m src.main --once
   ```
   *(Para forzar también SerpApi fuera de horario, usa `python -m src.main --once --include-serpapi`).*

3. **Ejecutar monitor continuo:**
   ```powershell
   python -m src.main
   ```

## Pruebas unitarias
```powershell
python -m unittest discover -s tests
```
