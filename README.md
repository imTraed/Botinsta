# Botinsta — Bot de crecimiento orgánico para Instagram

> ⚠️ **Proyecto con fines educativos.** Automatizar acciones en Instagram va contra sus Términos de Servicio y puede provocar el bloqueo de la cuenta. Este código se publica para estudiar cómo funciona la automatización con APIs privadas y cómo simular un comportamiento humano. Úsalo bajo tu propia responsabilidad.

Bot en Python que hace crecer una cuenta de Instagram de forma "orgánica": sigue, da like, comenta y navega como lo haría una persona. Está pensado para correr en un celular Android con **Termux**, sin navegador.

## ¿Qué hace?

- **Sigue a la audiencia de cuentas objetivo** agrupadas por nicho (negocios, IA, automatización, SaaS, marketing B2B).
- **Da likes, comenta y ve historias** con límites diarios y por hora.
- **Simula a un humano**: pausas aleatorias entre acciones, sesiones "perezosas" de solo navegar el feed y el explorador, horario activo (7:00 a 23:00) y menos actividad según el día de la semana.
- **Calentamiento de cuenta**: durante los primeros 7 días los límites suben poco a poco.
- **Identidad de dispositivo fija**: genera un dispositivo único por instalación y lo reutiliza, así cada sesión parece el mismo teléfono.
- **Resistente a errores**: detecta bloqueos de IP, challenges y avisos de "espera unos minutos". Espera conexión, reconstruye el cliente y retoma.
- **Estado persistente**: guarda estadísticas, seguidos y registro de actividad entre ejecuciones.

## Tecnologías

- Python 3
- [instagrapi](https://github.com/subzeroid/instagrapi): cliente de la API privada de Instagram
- Termux (Android)

## Uso

```bash
bash setup_termux.sh              # en Termux: instala Python e instagrapi
cp credenciales.example.py credenciales.py   # pon tu usuario y contraseña
python bot.py
```

También puedes usar las variables de entorno `IG_USERNAME` e `IG_PASSWORD`. El archivo `credenciales.py` está en `.gitignore` y nunca se sube.

Los límites (`LIMITS`) y las cuentas objetivo (`TARGET_ACCOUNTS`) se configuran al inicio de `bot.py`.
