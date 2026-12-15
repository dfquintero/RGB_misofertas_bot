# RGB_misofertas_bot

Bot de Discord que revisa automáticamente cada 6 horas los **juegos gratis permanentes** en **Epic Games Store** y **Steam** (vía GamerPower) y los publica en el canal que elijas.

- Solo publica en un canal fijo: no lee mensajes ni necesita comandos.
- No requiere **Privileged Gateway Intents**.
- No repite juegos ya anunciados (guarda el historial en `posted.json`).

---

## Paso 1: Prepara tu bot en Discord

### 1.1 Crea la aplicación y obtén el token

1. Entra al [Discord Developer Portal](https://discord.com/developers/applications) y haz clic en **New Application**.
2. Ponle un nombre (por ejemplo, `MisOfertas Bot`) y créala.
3. En el menú izquierdo entra a **Bot**:
   - Haz clic en **Reset Token** y guarda el token generado (será tu `DISCORD_TOKEN`).
   - No actives ningún **Privileged Gateway Intent**.

### 1.2 Invita el bot a tu servidor

1. En el menú izquierdo ve a **OAuth2 → URL Generator**.
2. En **Scopes**, marca únicamente **`bot`**.
3. En **Bot Permissions**, marca solo estos tres permisos:
   - **View Channels**
   - **Send Messages**
   - **Embed Links**
4. Copia la URL generada al final de la página, ábrela en tu navegador, elige tu servidor y autoriza el bot.

### 1.3 Copia el ID del canal destino

1. En Discord abre **Ajustes de usuario → Avanzado** y activa el **Modo desarrollador**.
2. Haz clic derecho sobre el canal de texto donde quieres recibir los avisos y elige **Copiar ID del canal** (será tu `CHANNEL_ID`).

---

## Paso 2: Elige dónde correr el bot

### Opción A (recomendada, gratis y sin servidor): GitHub Actions

El repositorio incluye un workflow (`.github/workflows/check-free-games.yml`) que ejecuta `python bot.py --once` automáticamente cada 6 horas y guarda `posted.json` en el propio repo para no repetir juegos.

1. Si estás usando este repositorio como base, haz un **Fork** en tu cuenta de GitHub (o úsalo directamente si es tu repo).
2. En tu repositorio de GitHub, ve a **Settings → Secrets and variables → Actions**.
3. Haz clic en **New repository secret** y crea estos dos secrets:
   - `DISCORD_TOKEN`: el token del paso 1.1.
   - `CHANNEL_ID`: el ID numérico del canal del paso 1.3.
4. Ve a la pestaña **Actions** (si GitHub te pide habilitar los workflows, haz clic en **I understand my workflows, go ahead and enable them**).
5. Selecciona **Revisar juegos gratis** en la izquierda y haz clic en **Run workflow** para hacer la primera prueba al instante.

Listo: a partir de ahí se ejecutará solo cada 6 horas.

> **Nota:** puedes ajustar la frecuencia editando `cron: "0 */6 * * *"` en `.github/workflows/check-free-games.yml`.

---

### Opción B: En tu propio PC, Raspberry Pi o VPS

Requiere [Python 3.10 o superior](https://www.python.org/downloads/).

1. Clona el repositorio e instala dependencias:

```bash
git clone https://github.com/dfquintero/RGB_misofertas_bot.git
cd RGB_misofertas_bot
python -m venv venv
# En Linux / macOS:
source venv/bin/activate
# En Windows (PowerShell):
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Configura `.env`:

```bash
# En Linux / macOS:
cp .env.example .env
# En Windows (PowerShell):
Copy-Item .env.example .env
```

Edita `.env` con tus datos:

```env
DISCORD_TOKEN=tu_token_del_paso_1
CHANNEL_ID=el_id_del_canal_del_paso_1
```

> **Importante:** nunca subas tu archivo `.env` a GitHub (ya está excluido en `.gitignore`).

3. Ejecuta el bot:

```bash
# Modo continuo (revisa al iniciar y luego cada 6 horas):
python bot.py

# O una sola revisión y salir (útil para cron del sistema):
python bot.py --once
```

---

## Notas útiles

- **¿Si se reinicia el bot vuelve a publicar juegos viejos?** No. Cada juego publicado queda registrado en `posted.json` para evitar duplicados.
- **¿Puedo dejar el repo privado con GitHub Actions?** Sí. En repos privados tienes 2,000 minutos/mes gratis y este workflow consume ~60 minutos/mes corriendo cada 6 horas.
