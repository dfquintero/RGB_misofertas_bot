# RGB_misofertas_bot

Bot de Discord que revisa automáticamente cada 6 horas los **juegos gratis permanentes** en **Epic Games Store** y **Steam** (vía GamerPower) y los publica en el canal que elijas.

- Solo publica en un canal fijo: no lee mensajes ni necesita comandos.
- No requiere **Privileged Gateway Intents**.
- No repite juegos ya anunciados (guarda el historial localmente en `posted.json`).

## ¿Qué necesitas?

- [Python 3.10 o superior](https://www.python.org/downloads/) instalado en el equipo donde correrá el bot.
- Permisos de administrador en el servidor de Discord donde lo vas a invitar.

---

## Cómo usarlo paso a paso

### 1. Crea el bot en Discord y obtén su token

1. Entra al [Discord Developer Portal](https://discord.com/developers/applications) y haz clic en **New Application**.
2. Ponle un nombre (por ejemplo, `MisOfertas Bot`) y créala.
3. En el menú izquierdo entra a **Bot**:
   - Haz clic en **Reset Token** y copia el token generado (guárdalo, lo usarás en el paso 5).
   - No actives ningún **Privileged Gateway Intent**.

### 2. Invita el bot a tu servidor

1. En el menú izquierdo ve a **OAuth2 → URL Generator**.
2. En **Scopes**, marca únicamente **`bot`**.
3. En **Bot Permissions**, marca solo estos tres permisos:
   - **View Channels**
   - **Send Messages**
   - **Embed Links**
4. Copia la URL generada al final de la página, ábrela en tu navegador, elige tu servidor y autoriza el bot.

### 3. Obtén el ID del canal donde publicará

1. En Discord abre **Ajustes de usuario → Avanzado** y activa el **Modo desarrollador**.
2. Haz clic derecho sobre el canal de texto donde quieres recibir los juegos gratis y elige **Copiar ID del canal**.

### 4. Descarga el proyecto e instala las dependencias

```bash
git clone https://github.com/dfquintero/RGB_misofertas_bot.git
cd RGB_misofertas_bot
```

*(Opcional, recomendado)* Crea y activa un entorno virtual:

```bash
python -m venv venv
# En Linux / macOS:
source venv/bin/activate
# En Windows (PowerShell):
venv\Scripts\Activate.ps1
```

Instala las dependencias:

```bash
pip install -r requirements.txt
```

### 5. Configura tus credenciales

Crea tu archivo `.env` a partir de la plantilla:

```bash
# En Linux / macOS:
cp .env.example .env
# En Windows (PowerShell):
Copy-Item .env.example .env
```

Abre `.env` y pega tus datos:

```env
DISCORD_TOKEN=tu_token_del_paso_1
CHANNEL_ID=el_id_del_canal_del_paso_3
```

> **Importante:** nunca compartas ni subas tu archivo `.env` a GitHub (ya está excluido en `.gitignore`).

### 6. Ejecuta el bot

```bash
python bot.py
```

Al iniciarse verás en consola la confirmación de conexión (`Bot conectado como ...`) y hará la primera revisión de inmediato. A partir de ahí volverá a revisar automáticamente cada 6 horas.

---

## Notas útiles

- **¿Si reinicio el bot vuelve a publicar juegos viejos?** No. Cada juego publicado se guarda en `posted.json` en la misma carpeta para evitar duplicados.
- **¿Debe quedar encendido?** Sí. Mientras `python bot.py` siga ejecutándose (en tu PC, una Raspberry Pi, un VPS o un servicio como Railway/Render), el bot seguirá publicando automáticamente.
