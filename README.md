# RGB_misofertas_bot

Bot de Discord en Python que revisa automáticamente cada 6 horas los juegos gratis permanentes en **Epic Games Store** y **Steam** (vía GamerPower) y publica un embed por cada juego nuevo en un canal fijo.

- Solo envía mensajes al canal configurado; no lee mensajes ni registra comandos.
- No requiere **Privileged Gateway Intents**.
- Guarda los IDs ya publicados en `posted.json` para evitar duplicados.

## Requisitos

- Python 3.10 o superior
- Una cuenta de Discord con permisos de administrador en el servidor donde se invitará al bot

## Configuración en Discord Developer Portal

1. Entra al [Discord Developer Portal](https://discord.com/developers/applications) y haz clic en **New Application**.
2. En el menú lateral ve a **Bot**:
   - Haz clic en **Reset Token** y guarda el token (lo necesitarás para `DISCORD_TOKEN`).
   - No es necesario activar ningún **Privileged Gateway Intent**.
3. En el menú lateral ve a **OAuth2 → URL Generator**:
   - En **Scopes**, marca únicamente **`bot`**.
   - En **Bot Permissions**, marca:
     - **View Channels** (`View Channel`)
     - **Send Messages**
     - **Embed Links**
   - Copia la URL generada al final de la página, ábrela en tu navegador e invita al bot a tu servidor.
4. Obtén el ID del canal destino:
   - En Discord, ve a **Ajustes de usuario → Avanzado** y activa el **Modo desarrollador**.
   - Haz clic derecho sobre el canal de texto donde publicará el bot y selecciona **Copiar ID del canal**.

## Instalación y ejecución

```bash
# 1. Clonar el repositorio
git clone https://github.com/dfquintero/RGB_misofertas_bot.git
cd RGB_misofertas_bot

# 2. (Opcional) Crear y activar un entorno virtual
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables de entorno
cp .env.example .env
```

Edita `.env` con tus valores:

```env
DISCORD_TOKEN=tu_token_del_bot
CHANNEL_ID=123456789012345678
```

Ejecuta el bot:

```bash
python bot.py
```

Al conectarse imprimirá una confirmación en consola y ejecutará la primera revisión de inmediato, repitiéndola cada 6 horas.

## Estructura del proyecto

- `bot.py`: lógica del cliente de Discord, loop cada 6 horas, parsers de Epic Games y GamerPower, y persistencia en `posted.json`.
- `requirements.txt`: dependencias (`discord.py`, `aiohttp`, `python-dotenv`).
- `.env.example`: plantilla de configuración.
- `posted.json`: archivo local generado automáticamente (ignorado por Git) con los IDs ya publicados.
