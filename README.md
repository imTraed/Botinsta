# Botinsta

Organic growth bot for Instagram that behaves like a human. Built in Python to run on Android with Termux.

[English](#english) | [Español](#español)

> **Educational purposes only.** Automating actions on Instagram goes against its Terms of Service and can get an account blocked. This code is published to study private-API automation and human-behavior simulation. Use it at your own risk.
>
> **Solo con fines educativos.** Automatizar acciones en Instagram va contra sus Términos de Servicio y puede provocar el bloqueo de la cuenta. Este código se publica para estudiar la automatización con APIs privadas y la simulación de comportamiento humano. Úsalo bajo tu propia responsabilidad.

```mermaid
flowchart LR
    A[Start / Inicio] --> B{Active hours?<br/>Horario activo?}
    B -- No --> W[Sleep until 7:00<br/>Dormir hasta las 7:00]
    W --> B
    B -- Yes / Sí --> C[Login with saved device<br/>Login con dispositivo guardado]
    C --> D[Session / Sesión]
    D --> E[Browse feed and explore<br/>Navegar feed y explorar]
    D --> F[Follow audience of target accounts<br/>Seguir audiencia de cuentas objetivo]
    D --> G[Likes, comments, stories<br/>Likes, comentarios, historias]
    E & F & G --> H{Daily / hourly limits<br/>Límites diarios / por hora}
    H -- Reached / Alcanzado --> I[Long human pause<br/>Pausa humana larga]
    H -- OK --> J[Random delay 45-180 s<br/>Pausa aleatoria 45-180 s]
    J --> D
    I --> B
    C -. Challenge / IP block .-> K[Wait, rebuild client, retry<br/>Esperar, reconstruir cliente, reintentar]
    K --> C
```

---

## English

### What it does

- **Follows the audience of target accounts**, grouped by niche (business, AI, automation, SaaS, B2B marketing).
- **Likes, comments and watches stories**, with daily and hourly limits.
- **Simulates a human**: random pauses between actions, "lazy" sessions that only browse the feed and explore page, active hours (7:00 to 23:00) and less activity depending on the day of the week.
- **Account warm-up**: limits increase gradually during the first 7 days.
- **Persistent device identity**: generates one device per installation and reuses it, so every session looks like the same phone.
- **Error resilience**: detects IP blocks, challenges and "please wait a few minutes" responses. It waits for connection, rebuilds the client and resumes.
- **Persistent state**: keeps stats, followed users and an activity log between runs.

### Tech stack

- Python 3
- [instagrapi](https://github.com/subzeroid/instagrapi) (Instagram private API client)
- Termux (Android)

### Usage

```bash
bash setup_termux.sh                          # on Termux: installs Python and instagrapi
cp credenciales.example.py credenciales.py    # add your username and password
python bot.py
```

You can also use the `IG_USERNAME` and `IG_PASSWORD` environment variables. `credenciales.py` is in `.gitignore` and is never uploaded.

Limits (`LIMITS`) and target accounts (`TARGET_ACCOUNTS`) are set at the top of `bot.py`.

---

## Español

### Qué hace

- **Sigue a la audiencia de cuentas objetivo**, agrupadas por nicho (negocios, IA, automatización, SaaS, marketing B2B).
- **Da likes, comenta y ve historias**, con límites diarios y por hora.
- **Simula a un humano**: pausas aleatorias entre acciones, sesiones "perezosas" de solo navegar el feed y el explorador, horario activo (7:00 a 23:00) y menos actividad según el día de la semana.
- **Calentamiento de cuenta**: durante los primeros 7 días los límites suben poco a poco.
- **Identidad de dispositivo fija**: genera un dispositivo por instalación y lo reutiliza, así cada sesión parece el mismo teléfono.
- **Resistente a errores**: detecta bloqueos de IP, challenges y avisos de "espera unos minutos". Espera conexión, reconstruye el cliente y retoma.
- **Estado persistente**: guarda estadísticas, seguidos y registro de actividad entre ejecuciones.

### Tecnologías

- Python 3
- [instagrapi](https://github.com/subzeroid/instagrapi) (cliente de la API privada de Instagram)
- Termux (Android)

### Uso

```bash
bash setup_termux.sh                          # en Termux: instala Python e instagrapi
cp credenciales.example.py credenciales.py    # pon tu usuario y contraseña
python bot.py
```

También puedes usar las variables de entorno `IG_USERNAME` e `IG_PASSWORD`. El archivo `credenciales.py` está en `.gitignore` y nunca se sube.

Los límites (`LIMITS`) y las cuentas objetivo (`TARGET_ACCOUNTS`) se configuran al inicio de `bot.py`.
