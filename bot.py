"""
DEVIA GROWTH BOT v2.0 — Stealth Edition
Crecimiento orgánico para Agencia de IA
Compatible con Termux (Android) — Sin navegador

Dependencias: pip install instagrapi
"""

import time
import random
import json
import sys
import signal
import socket
import uuid
import math
from datetime import datetime, timedelta
from pathlib import Path

try:
    from instagrapi import Client
    from instagrapi.exceptions import (
        LoginRequired, ChallengeRequired, FeedbackRequired,
        PleaseWaitFewMinutes, ClientThrottledError,
        ClientError, ClientLoginRequired,
    )
except ImportError:
    print("[!] Instala instagrapi: pip install instagrapi")
    sys.exit(1)

# ==================== CONFIGURACIÓN ====================

# Credenciales: crea credenciales.py (no se sube a GitHub) con USERNAME y PASSWORD,
# o usa las variables de entorno IG_USERNAME / IG_PASSWORD.
try:
    from credenciales import USERNAME, PASSWORD
except ImportError:
    import os
    USERNAME = os.environ.get("IG_USERNAME", "")
    PASSWORD = os.environ.get("IG_PASSWORD", "")

# Proxy (opcional pero recomendado)
# Formato: http://user:pass@host:port  o  socks5://user:pass@host:port
PROXY = ""

TARGET_ACCOUNTS = {
    "potenciales_clientes": [
        "foundr", "entrepreneur", "forbes", "incmagazine",
        "harvard_business_review", "businessinsider",
    ],
    "ia_tech": [
        "openai", "anthropicai", "nvidiaai", "googleai",
        "microsoft", "deeplearningai", "theresanaiforthat",
    ],
    "automatizacion": [
        "zapier", "make", "n8n_io", "airtable",
        "bubble", "webflow", "retool",
    ],
    "software_saas": [
        "notionhq", "linear_app", "figma", "vercel",
        "supabase", "planetscale", "stripe", "intercom",
    ],
    "marketing_b2b": [
        "hubspot", "salesforce", "marketo", "mailchimp",
        "semrush", "ahrefs",
    ],
    "startups": [
        "ycombinator", "producthunt", "indiehackers", "techcrunch",
    ],
}

COMMENTS = [
    "Excelente contenido para empresas 🔥",
    "La automatización está transformando los negocios",
    "Muy relevante para equipos de tecnología",
    "¿Tienen más recursos sobre implementación de IA?",
    "Implementando esto con nuestros clientes",
    "El ROI de la automatización es increíble",
    "Justo lo que necesitábamos escuchar",
    "Gran insight sobre transformación digital",
    "Compartiendo con mi equipo de desarrollo",
    "¿Podrías hablar más sobre casos de uso?",
    "La IA empresarial es el futuro",
    "Contenido de alto valor para B2B",
    "Esto aplica perfecto a medianas empresas",
    "Gracias por compartir estos casos",
    "Muy útil para la estrategia tech",
]

# Límites ultra-conservadores (anti-ban)
LIMITS = {
    "follows_per_day": 40,       # Máx absoluto/día
    "follows_per_hour": 10,      # Máx por hora
    "likes_per_day": 60,         # Máx likes/día
    "comments_per_day": 8,       # Máx comentarios/día
    "min_delay_action": 45,      # Seg mínimo entre acciones
    "max_delay_action": 180,     # Seg máximo entre acciones
    "warmup_days": 7,            # Días de calentamiento
    "active_hours_start": 7,     # Hora inicio actividad
    "active_hours_end": 23,      # Hora fin actividad
}

# Factor de actividad por día de la semana (0=Lunes ... 6=Domingo)
# Los humanos usan MENOS Instagram entre semana y MÁS el fin de semana
WEEKDAY_FACTOR = {
    0: 0.70,  # Lunes — bajo
    1: 0.75,  # Martes
    2: 0.80,  # Miércoles
    3: 0.85,  # Jueves
    4: 0.95,  # Viernes
    5: 1.00,  # Sábado — máximo
    6: 0.90,  # Domingo
}


# ==================== DELAYS HUMANOS ====================

def human_delay(min_s, max_s):
    """Delay con distribución gaussiana — más natural que uniform."""
    mean = (min_s + max_s) / 2
    std = (max_s - min_s) / 4
    delay = random.gauss(mean, std)
    # Clamp al rango válido, nunca menor a 1 segundo
    delay = max(max(1.0, min_s), min(max_s * 1.2, delay))
    time.sleep(delay)


def action_delay():
    """Pausa entre acciones principales."""
    human_delay(LIMITS["min_delay_action"], LIMITS["max_delay_action"])


def short_delay():
    """Pausa corta para simular lectura o transición de pantalla (3-15s)."""
    human_delay(3, 15)

def micro_delay():
    """Pausa minúscula para simular tiempo de reacción humana (1-4s)."""
    human_delay(1, 4)


# ==================== CLASE PRINCIPAL ====================

class DeviaBot:

    def __init__(self, username, password, proxy=""):
        self.username = username
        self.password = password
        self.proxy = proxy
        self.cl = Client()
        self.running = True

        # Directorio de datos — debe ir ANTES de _configure_client y _log
        self.data_dir = Path("devia_data")
        self.data_dir.mkdir(exist_ok=True)
        self.session_file  = self.data_dir / "session.json"
        self.stats_file    = self.data_dir / "stats.json"
        self.followed_file = self.data_dir / "followed.json"
        self.log_file      = self.data_dir / "activity.log"
        self.device_file   = self.data_dir / "device.json"

        # Cargar datos
        self.stats = self._load_json(self.stats_file, self._default_stats())
        self.followed_users = set(self._load_json(self.followed_file, []))

        # Cargar o generar identidad de dispositivo persistente
        self.device_identity = self._load_device_identity()

        # Configurar cliente (después de log_file para evitar crash)
        self._configure_client()

        # Señal de interrupción segura
        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

    def _handle_signal(self, sig, frame):
        print("\n[!] Deteniendo de forma segura...")
        self.running = False

    def _default_stats(self):
        return {
            "follows_today": 0,
            "likes_today": 0,
            "comments_today": 0,
            "follows_hour": 0,
            "current_hour": datetime.now().hour,
            "last_reset": datetime.now().date().isoformat(),
            "last_action": 0,
            "total_follows": 0,
            "total_likes": 0,
            "day_streak": 0,
            "sessions_today": 0,
            "account_age_days": 0,
            "first_run": datetime.now().isoformat(),
        }

    def _load_device_identity(self):
        """
        Carga o genera una identidad de dispositivo persistente.
        Al ser siempre la misma, Instagram ve siempre el mismo teléfono físico.
        """
        if self.device_file.exists():
            try:
                with open(self.device_file, "r") as f:
                    identity = json.load(f)
                return identity
            except Exception:
                pass

        # Generar identidad nueva (solo ocurre la primera vez)
        identity = {
            "device_id":   str(uuid.uuid4()),          # Único por instalación
            "phone_id":    str(uuid.uuid4()),
            "uuid":        str(uuid.uuid4()),
            "advertising_id": str(uuid.uuid4()),
        }
        try:
            with open(self.device_file, "w") as f:
                json.dump(identity, f, indent=2)
        except Exception:
            pass
        return identity

    def _configure_client(self):
        """
        Configura el cliente para emular exactamente un Samsung Galaxy A35 5G.
        Modelo: SM-A356B | CPU: Exynos 1380 | Android 14 (API 34)
        La identidad de dispositivo es persistente entre sesiones.
        """
        # Delays internos de instagrapi — variar por sesión para romper patrones
        base_delay = random.uniform(1.5, 3.0)
        self.cl.delay_range = [base_delay, base_delay + random.uniform(2.0, 4.0)]

        # Proxy
        if self.proxy:
            self.cl.set_proxy(self.proxy)
            self._log("Proxy configurado")

        # ── Samsung Galaxy A35 5G — SM-A356B ──
        # Versión de Instagram real para Android 14 (Enero 2026)
        APP_VER  = "334.0.0.42.95"
        VER_CODE = "626617767"

        self.cl.set_device({
            "app_version":      APP_VER,
            "android_version":  34,
            "android_release":  "14",
            "dpi":              "390dpi",
            "resolution":       "1080x2340",
            "manufacturer":     "samsung",
            "device":           "a35x",
            "model":            "SM-A356B",
            "cpu":              "exynos1380",
            "version_code":     VER_CODE,
        })

        self.cl.set_user_agent(
            f"Instagram {APP_VER} Android "
            f"(34/14; 390dpi; 1080x2340; samsung; SM-A356B; a35x; "
            f"exynos1380; es_ES; {VER_CODE})"
        )

        # Inyectar UUIDs persistentes del dispositivo
        self.cl.device_id       = self.device_identity["device_id"]
        self.cl.phone_id        = self.device_identity["phone_id"]
        self.cl.uuid            = self.device_identity["uuid"]
        self.cl.advertising_id  = self.device_identity["advertising_id"]

    # ==================== PERSISTENCIA ====================

    def _load_json(self, path, default):
        if path.exists():
            try:
                with open(path, "r") as f:
                    return json.load(f)
            except Exception:
                return default
        return default

    def _save_json(self, path, data):
        try:
            with open(path, "w") as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            self._log(f"Error guardando {path.name}: {e}")

    def _save_all(self):
        self._save_json(self.stats_file, self.stats)
        self._save_json(self.followed_file, list(self.followed_users))

    def _log(self, msg):
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        print(line)
        try:
            # Rotación: máx 500KB de log
            if self.log_file.exists() and self.log_file.stat().st_size > 512_000:
                old = self.data_dir / "activity.old.log"
                try:
                    old.unlink(missing_ok=True)
                except Exception:
                    pass
                self.log_file.rename(old)
            with open(self.log_file, "a") as f:
                f.write(line + "\n")
        except Exception:
            pass

    # ==================== WARM-UP ====================

    def _get_warmup_factor(self):
        """Retorna un factor 0.0-1.0 según la antigüedad de la cuenta en el bot."""
        first = self.stats.get("first_run", datetime.now().isoformat())
        try:
            start = datetime.fromisoformat(first)
        except Exception:
            start = datetime.now()
        days = (datetime.now() - start).days
        self.stats["account_age_days"] = days
        warmup = LIMITS["warmup_days"]
        if days >= warmup:
            return 1.0
        # Curva suave de 0.2 a 1.0
        return 0.2 + 0.8 * (days / warmup)

    def _effective_limit(self, key):
        """
        Calcula el límite real considerando:
        - Warm-up gradual (primeros días)
        - Día de la semana (fines de semana más activo)
        - Jitter diario (±15% aleatorio por día para no repetir patrones)
        """
        base = LIMITS[key]
        warmup = self._get_warmup_factor()
        weekday = WEEKDAY_FACTOR.get(datetime.now().weekday(), 0.80)
        # Jitter basado en el día del año (consistente dentro del mismo día)
        day_seed = datetime.now().timetuple().tm_yday
        rng = random.Random(day_seed + hash(key))
        jitter = rng.uniform(0.85, 1.15)
        return max(1, int(base * warmup * weekday * jitter))

    # ==================== VERIFICACIONES ====================

    def _is_active_hours(self):
        hour = datetime.now().hour
        return LIMITS["active_hours_start"] <= hour < LIMITS["active_hours_end"]

    def _reset_if_needed(self):
        today = datetime.now().date().isoformat()
        current_hour = datetime.now().hour
        changed = False

        if self.stats["last_reset"] != today:
            self._log("📅 Nuevo día — reiniciando contadores")
            prev = self.stats["follows_today"]
            old_total = self.stats["total_follows"]
            old_likes = self.stats.get("total_likes", 0)
            first_run = self.stats.get("first_run", datetime.now().isoformat())
            streak = self.stats.get("day_streak", 0)

            self.stats = self._default_stats()
            self.stats["last_reset"] = today
            self.stats["total_follows"] = old_total
            self.stats["total_likes"] = old_likes
            self.stats["first_run"] = first_run
            self.stats["day_streak"] = streak + 1 if prev > 0 else streak
            changed = True

        if self.stats["current_hour"] != current_hour:
            self.stats["follows_hour"] = 0
            self.stats["current_hour"] = current_hour
            changed = True

        if changed:
            self._save_all()

    def _can_follow(self):
        self._reset_if_needed()
        limit_day = self._effective_limit("follows_per_day")
        limit_hour = self._effective_limit("follows_per_hour")

        if self.stats["follows_today"] >= limit_day:
            return False, f"Límite diario ({self.stats['follows_today']}/{limit_day})"
        if self.stats["follows_hour"] >= limit_hour:
            return False, f"Límite/hora ({self.stats['follows_hour']}/{limit_hour})"
        elapsed = time.time() - self.stats["last_action"]
        if elapsed < LIMITS["min_delay_action"]:
            wait = int(LIMITS["min_delay_action"] - elapsed)
            return False, f"Cooldown ({wait}s)"
        return True, "OK"

    def _can_like(self):
        self._reset_if_needed()
        limit = self._effective_limit("likes_per_day")
        return self.stats["likes_today"] < limit

    def _can_comment(self):
        self._reset_if_needed()
        limit = self._effective_limit("comments_per_day")
        return self.stats["comments_today"] < limit

    # ==================== LOGIN ====================

    def _wait_for_connection(self):
        """Bloquea la ejecución hasta que haya conexión a internet."""
        self._log("📡 Detectada pérdida de conexión. Esperando reconexión...")
        attempts = 0
        while self.running:
            try:
                # Intentar múltiples DNS para no depender de uno solo
                hosts = [("8.8.8.8", 53), ("1.1.1.1", 53), ("208.67.222.222", 53)]
                socket.create_connection(random.choice(hosts), timeout=5)
                self._log("🌐 Conexión de red detectada")
                return True
            except OSError:
                attempts += 1
                wait = min(15 * (2**(min(attempts, 5) - 1)), 300)
                if attempts % 5 == 0:
                    self._log(f"📡 Sin internet... reintentando en {wait}s (intento {attempts})")
                self._sleep_interruptible(wait)
        return False

    def _is_ip_blocked(self, error):
        """Detecta si Instagram ha bloqueado la IP actual."""
        msg = str(error).lower()
        blocked_keywords = [
            "blacklist", "ip address", "spam", "suspect", "block",
            "temporarily locked", "suspicious", "unusual", "try again later",
            "consent_required", "checkpoint_required",
        ]
        return any(k in msg for k in blocked_keywords)

    def _rebuild_client(self):
        """
        Recrea el cliente de instagrapi desde cero.
        Útil cuando el estado interno se corrompe por errores repetidos.
        """
        self._log("🔧 Recreando cliente limpio...")
        self.cl = Client()
        self._configure_client()

    def _pre_login_warmup(self):
        """
        Simula el tiempo que tarda la app de Instagram en abrirse.
        Un login instantáneo (0ms) es una señal obvia de bot.
        """
        # Simular arranque de app: 3-8 segundos
        human_delay(3, 8)

    def login(self):
        """
        Login ultra-robusto con 3 niveles de autenticación.
        Maneja tanto bloqueos de IP como bloqueos de cuenta.
        """
        login_attempts = 0
        max_attempts_before_rebuild = 3

        while self.running:
            login_attempts += 1

            # Si llevamos demasiados intentos fallidos, recrear el cliente
            if login_attempts > max_attempts_before_rebuild:
                self._log(f"⚠️ {login_attempts} intentos fallidos — recreando cliente")
                self._rebuild_client()
                try:
                    self.session_file.unlink(missing_ok=True)
                except Exception:
                    pass
                login_attempts = 1
                self._log("⏳ Esperando 15 min antes de reintentar con cliente limpio...")
                self._sleep_interruptible(900)
                if not self.running:
                    return False

            # ─── NIVEL 1: Sesión pura (sin enviar contraseña) ───
            if self.session_file.exists():
                try:
                    self._log("🔐 [Nivel 1] Restaurando sesión sin credenciales...")
                    self._pre_login_warmup()
                    
                    self.cl.load_settings(self.session_file)
                    self.cl.device_id      = self.device_identity["device_id"]
                    self.cl.phone_id       = self.device_identity["phone_id"]
                    self.cl.uuid           = self.device_identity["uuid"]
                    self.cl.advertising_id = self.device_identity["advertising_id"]
                    
                    self.cl.get_timeline_feed()
                    self._log("✅ Sesión restaurada (sin enviar contraseña)")
                    try:
                        self.cl.dump_settings(self.session_file)
                    except Exception:
                        pass
                    return True

                except (LoginRequired, ClientLoginRequired):
                    self._log("⚠️ Sesión expirada — bajando a Nivel 2...")

                except (OSError, ConnectionError) as e:
                    self._log(f"📡 Sin red al restaurar sesión: {e}")
                    if not self._wait_for_connection():
                        return False
                    continue

                except Exception as e:
                    self._log(f"⚠️ Sesión inválida: {e}")
                    try:
                        self.session_file.unlink(missing_ok=True)
                    except Exception:
                        pass

            # ─── NIVEL 2: Login con credenciales ───
            try:
                self._log("🔐 [Nivel 2] Login con credenciales...")
                self._pre_login_warmup()
                
                # relogin=True fuerza un flujo limpio desde cero
                self.cl.login(self.username, self.password, relogin=True)
                self.cl.dump_settings(self.session_file)
                self._log("✅ Login exitoso — sesión guardada")
                return True

            except ChallengeRequired:
                self._log("🔒 CHALLENGE: Instagram requiere verificación")
                self._log("   ┌─────────────────────────────────────────────┐")
                self._log("   │  1. Abre Instagram en tu Samsung A35       │")
                self._log("   │  2. Loguéate con la cuenta trediax         │")
                self._log("   │  3. Completa la verificación               │")
                self._log("   │  4. Navega un poco (feed, stories)         │")
                self._log("   │  5. El bot reintentará automáticamente     │")
                self._log("   └─────────────────────────────────────────────┘")
                self._log("   Reintentando en 10 minutos...")
                self._sleep_interruptible(600)
                continue

            except FeedbackRequired as e:
                self._log(f"🚫 CUENTA BLOQUEADA TEMPORALMENTE: {e}")
                self._log("   Instagram bloqueó la cuenta por actividad sospechosa.")
                self._log("   ┌─────────────────────────────────────────────┐")
                self._log("   │  Solución:                                 │")
                self._log("   │  1. Abre Instagram en tu celular           │")
                self._log("   │  2. Verifica que puedes navegar normal     │")
                self._log("   │  3. Espera a que el bot reintente          │")
                self._log("   └─────────────────────────────────────────────┘")
                self._log("   Pausando 3 horas para que se enfríe...")
                self._sleep_interruptible(10800)
                continue

            except (PleaseWaitFewMinutes, ClientThrottledError):
                wait = random.randint(600, 1200)
                self._log(f"⏳ RATE LIMIT en login — pausando {wait // 60} min...")
                self._sleep_interruptible(wait)
                continue

            except (OSError, ConnectionError) as e:
                self._log(f"📡 Sin red durante login: {e}")
                if not self._wait_for_connection():
                    return False
                continue

            except ClientError as e:
                error_msg = str(e).lower()
                
                if self._is_ip_blocked(e):
                    # Diferenciar entre bloqueo de IP y bloqueo de cuenta
                    if "facebook" in error_msg or "password" in error_msg:
                        # Es un BLOQUEO DE CUENTA, no de IP
                        wait = min(3600 * login_attempts, 14400)  # 1h, 2h, 3h... máx 4h
                        self._log(f"🚫 CUENTA BLOQUEADA (no es IP): {e}")
                        self._log(f"   ┌─────────────────────────────────────────────┐")
                        self._log(f"   │  Tu cuenta está temporalmente bloqueada.    │")
                        self._log(f"   │                                             │")
                        self._log(f"   │  SOLUCIÓN OBLIGATORIA:                      │")
                        self._log(f"   │  1. Abre Instagram en tu Samsung A35       │")
                        self._log(f"   │  2. Loguéate manualmente                   │")
                        self._log(f"   │  3. Completa CUALQUIER verificación         │")
                        self._log(f"   │  4. Usa la app normal por 5-10 minutos     │")
                        self._log(f"   │  5. El bot reintentará en {wait // 60} min          │")
                        self._log(f"   └─────────────────────────────────────────────┘")
                        self._sleep_interruptible(wait)
                        # Tras esperar, recrear cliente limpio
                        self._rebuild_client()
                        continue
                    else:
                        # Bloqueo de IP puro
                        wait = min(1800 * login_attempts, 7200)
                        self._log(f"🚫 IP BLOQUEADA: {e}")
                        self._log(f"   => Pausando {wait // 60} min. Cambia VPN o usa datos móviles.")
                        self._sleep_interruptible(wait)
                        continue

                # Otro error de cliente
                self._log(f"❌ Error de API: {e}")
                self._log("   Reintentando en 5 minutos...")
                self._sleep_interruptible(300)
                continue

            except Exception as e:
                self._log(f"❌ Error crítico de login: {e}")
                self._log(f"   Reintentando en 10 minutos... (intento {login_attempts})")
                self._sleep_interruptible(600)
                continue

    # ==================== ACCIONES ====================

    def follow_user(self, user_id, username=""):
        """Sigue a un usuario por su ID."""
        if not self.running:
            return False, "Bot detenido"

        can, msg = self._can_follow()
        if not can:
            return False, msg

        uid_str = str(user_id)
        if uid_str in self.followed_users:
            return False, "Ya seguido"

        try:
            self.cl.user_follow(user_id)
            self.followed_users.add(uid_str)
            self.stats["follows_today"] += 1
            self.stats["follows_hour"] += 1
            self.stats["total_follows"] += 1
            self.stats["last_action"] = time.time()
            self._save_all()
            self._log(f"  ✓ Follow @{username} [{self.stats['follows_today']}/{self._effective_limit('follows_per_day')}]")
            return True, "OK"

        except FeedbackRequired:
            self._log("  🚫 Follow bloqueado — pausando 30min")
            time.sleep(1800)
            return False, "Bloqueado"
        except PleaseWaitFewMinutes:
            self._log("  ⏳ Rate limit — pausando 10min")
            time.sleep(600)
            return False, "Rate limit"
        except ClientThrottledError:
            self._log("  ⏳ Throttled — pausando 15min")
            time.sleep(900)
            return False, "Throttled"
        except (LoginRequired, ClientLoginRequired):
            self._log("  🔒 Sesión expirada — reintentando login")
            if self.login():
                # Re-login exitoso: reintentar el follow una vez
                try:
                    self.cl.user_follow(user_id)
                    self.followed_users.add(uid_str)
                    self.stats["follows_today"] += 1
                    self.stats["follows_hour"] += 1
                    self.stats["total_follows"] += 1
                    self.stats["last_action"] = time.time()
                    self._save_all()
                    self._log(f"  ✓ Follow @{username} (tras re-login)")
                    return True, "OK"
                except Exception:
                    pass
            return False, "Sesión perdida (reintentando en próximo ciclo)"
        except OSError:
            # Error de red (sin conexión en Termux)
            self._log("  📡 Sin red — esperando 5min")
            time.sleep(300)
            return False, "Sin red"
        except Exception as e:
            self._log(f"  ✗ Error follow: {e}")
            return False, str(e)

    def like_post(self, media_id):
        """Da like a un post."""
        if not self._can_like() or not self.running:
            return False

        try:
            self.cl.media_like(media_id)
            self.stats["likes_today"] += 1
            self.stats["total_likes"] = self.stats.get("total_likes", 0) + 1
            self.stats["last_action"] = time.time()
            self._save_all()
            return True

        except FeedbackRequired:
            self._log("  ⏳ Like bloqueado — pausando 5min")
            # Actualizar last_action para respetar cooldown
            self.stats["last_action"] = time.time()
            self._save_all()
            time.sleep(300)
            return False
        except (PleaseWaitFewMinutes, ClientThrottledError):
            self._log("  ⏳ Like rate limit — pausando 3min")
            self.stats["last_action"] = time.time()
            self._save_all()
            time.sleep(180)
            return False
        except OSError:
            time.sleep(60)
            return False
        except Exception:
            return False

    def comment_post(self, media_id):
        """Comenta un post con un comentario aleatorio."""
        if not self._can_comment() or not self.running:
            return False

        comment = random.choice(COMMENTS)
        try:
            self.cl.media_comment(media_id, comment)
            self.stats["comments_today"] += 1
            self.stats["last_action"] = time.time()
            self._save_all()
            self._log(f"  💬 Comentario: {comment[:30]}...")
            return True
        except Exception:
            return False

    # ==================== ESTRATEGIAS ====================

    def browse_feed(self):
        """Navega el feed y da likes — simula uso natural."""
        self._log("📱 Navegando feed...")

        try:
            feed = self.cl.get_timeline_feed()
            # instagrapi devuelve dict con 'feed_items' o lista directa
            if isinstance(feed, dict):
                items = feed.get("feed_items", [])
            elif isinstance(feed, list):
                items = feed
            else:
                items = []

            likes = 0
            for item in items[:8]:
                if not self.running or not self._can_like():
                    break

                # Extraer media del item (varía según versión de instagrapi)
                media = None
                if isinstance(item, dict):
                    media = item.get("media_or_ad") or item.get("media")
                elif hasattr(item, "pk"):
                    media = item  # Ya es un objeto Media

                if not media:
                    continue

                # Solo like al ~30% de los posts (como un humano)
                if random.random() < 0.30:
                    mid = media.get("pk") if isinstance(media, dict) else getattr(media, "pk", None)
                    if mid and self.like_post(mid):
                        likes += 1

                short_delay()

            self._log(f"📱 Feed: {likes} likes")
            return likes

        except Exception as e:
            self._log(f"📱 Error feed: {e}")
            return 0

    def view_stories(self):
        """Simula ver stories del feed principal. Muy humano."""
        self._log("👁️ Viendo stories...")
        try:
            # Obtener bandeja de stories
            reels = self.cl.reels_tray()
            if not reels:
                return 0
            
            # Seleccionar de 1 a 3 usuarios para ver sus stories
            to_view = random.sample(reels, min(random.randint(1, 3), len(reels)))
            stories_viewed = 0
            
            for reel in to_view:
                if not self.running:
                    break
                
                user_id = reel.get("user", {}).get("pk") or reel.get("id")
                if not user_id:
                    continue
                
                # Obtener stories de este usuario
                user_stories = self.cl.user_stories(user_id)
                if not user_stories:
                    continue
                
                # Ver 1 o 2 stories de este usuario
                stories_to_watch = user_stories[:random.randint(1, 2)]
                for story in stories_to_watch:
                    if not self.running:
                        break
                    
                    # Simular el tiempo que toma ver la story (foto o video corto)
                    human_delay(4, 12)
                    self.cl.story_seen([story.pk])
                    stories_viewed += 1
                
                short_delay()
                
            self._log(f"👁️ Stories vistas: {stories_viewed}")
            return stories_viewed
            
        except Exception as e:
            self._log(f"👁️ Error en stories: {e}")
            return 0

    def view_profile(self, user_id):
        """Simula entrar al perfil de alguien y cargar sus posts antes de interactuar."""
        try:
            # Llamada API para obtener info del perfil (como cuando haces tap en un nombre)
            self.cl.user_info(user_id)
            micro_delay()
            # Cargar su feed personal (como cuando scrolleas su perfil)
            self.cl.user_medias(user_id, amount=6)
            short_delay()
            return True
        except Exception:
            return False

    def explore_feed(self):
        """Simula navegar el Explore — los humanos lo hacen constantemente."""
        self._log("🔍 Explorando contenido...")
        try:
            # Buscar hashtags relevantes al nicho (como si escribieras en buscar)
            search_terms = [
                "inteligencia artificial", "automatizacion", "startups",
                "tecnologia", "marketing digital", "emprendimiento",
                "software", "innovacion", "negocios",
            ]
            term = random.choice(search_terms)
            
            # Simular que escribes en el buscador
            micro_delay()
            results = self.cl.search_hashtags(term)
            short_delay()
            
            # A veces buscar un usuario también
            if random.random() < 0.3:
                user_terms = ["tech", "ai", "startup", "business"]
                self.cl.search_users(random.choice(user_terms))
                short_delay()
            
            self._log(f"🔍 Explorado: '{term}'")
            return True
            
        except Exception as e:
            self._log(f"🔍 Error explore: {e}")
            return False

    def lazy_session(self):
        """
        Sesión perezosa: abre la app, scrollea un poco, y cierra.
        Los humanos hacen esto CONSTANTEMENTE. Rompe el patrón de
        'cada vez que abre la app hace follows'.
        """
        self._log("😴 Sesión perezosa (solo navegar, sin acciones)")
        
        activities = [
            ("feed", self.browse_feed),
            ("stories", self.view_stories),
            ("explore", self.explore_feed),
        ]
        # Hacer solo 1-2 actividades pasivas
        random.shuffle(activities)
        n = random.randint(1, 2)
        
        for name, func in activities[:n]:
            if not self.running:
                break
            func()
            human_delay(15, 45)
        
        self._log("😴 Sesión perezosa terminada (0 follows)")

    def follow_from_target(self, target_username, max_follows=8):
        """Sigue seguidores de una cuenta objetivo."""
        self._log(f"\n🎯 Target: @{target_username}")

        try:
            # Obtener ID del target
            user = self.cl.user_info_by_username(target_username)
            target_id = user.pk
            short_delay()

            # Obtener seguidores (cantidad limitada para no levantar sospechas)
            followers = self.cl.user_followers(target_id, amount=20)
            short_delay()

            followed = 0
            skipped = 0
            follower_list = list(followers.items())
            random.shuffle(follower_list)

            for uid, uinfo in follower_list:
                if not self.running or followed >= max_follows:
                    break

                can, msg = self._can_follow()
                if not can:
                    if "Cooldown" in msg:
                        wait = LIMITS["min_delay_action"]
                        self._log(f"  ⏳ Esperando {wait}s...")
                        time.sleep(wait)
                        can, msg = self._can_follow()
                        if not can:
                            self._log(f"  ⛔ {msg}")
                            break
                    else:
                        self._log(f"  ⛔ {msg}")
                        break

                uname = uinfo.username if uinfo else str(uid)

                # Filtro ligero usando datos del listado (SIN llamada extra)
                # user_followers ya trae: is_private, username
                if uinfo:
                    if getattr(uinfo, "is_private", False):
                        skipped += 1
                        continue

                # Saltar si ya lo seguimos
                if str(uid) in self.followed_users:
                    continue

                # ALTA NATURALIDAD: Entrar al perfil de la persona ANTES de seguirla (70% de las veces)
                if random.random() < 0.70:
                    self.view_profile(uid)

                success, resp = self.follow_user(uid, uname)
                if success:
                    followed += 1

                    # Like a un post reciente (solo 25% — menos API calls)
                    if random.random() < 0.25:
                        try:
                            medias = self.cl.user_medias(uid, amount=1)
                            if medias:
                                short_delay()
                                self.like_post(medias[0].pk)
                                self._log(f"    ❤️ Like a @{uname}")
                        except Exception:
                            pass

                    action_delay()
                else:
                    skipped += 1

            self._log(f"🎯 @{target_username}: {followed} seguidos, {skipped} saltados")
            return followed

        except Exception as e:
            self._log(f"🎯 Error con @{target_username}: {e}")
            return 0

    # ==================== SESIÓN PRINCIPAL ====================

    def run_session(self):
        """Ejecuta una sesión completa de crecimiento."""
        warmup = self._get_warmup_factor()
        day_limit = self._effective_limit("follows_per_day")

        self._log(f"\n{'='*50}")
        self._log(f"  DEVIA GROWTH BOT v2.0 — Stealth")
        self._log(f"  {datetime.now().strftime('%d/%m/%Y %H:%M')}")
        self._log(f"  Warm-up: {warmup:.0%} | Día {self.stats.get('account_age_days', 0)}")
        self._log(f"  Follows: {self.stats['follows_today']}/{day_limit}")
        self._log(f"  Total: {self.stats['total_follows']} follows")
        self._log(f"  Racha: {self.stats['day_streak']} días")
        self._log(f"{'='*50}")

        # Verificar horario activo
        if not self._is_active_hours():
            hour = datetime.now().hour
            wake = LIMITS["active_hours_start"]
            if hour >= LIMITS["active_hours_end"]:
                wait_h = (24 - hour) + wake
            else:
                wait_h = wake - hour
            self._log(f"😴 Fuera de horario. Próxima sesión en ~{wait_h}h")
            return

        # Login
        if not self.login():
            return

        # Preparar las fases de calentamiento (orden aleatorio)
        fases = [
            ("feed", self.browse_feed),
            ("stories", self.view_stories),
            ("explore", self.explore_feed),
        ]
        random.shuffle(fases)
        # Hacer solo 2 de las 3 fases de calentamiento (variación)
        fases = fases[:random.randint(2, 3)]

        for nombre_fase, funcion_fase in fases:
            if not self.running:
                return
            self._log(f"\n--- Calentamiento: {nombre_fase.capitalize()} ---")
            funcion_fase()
            human_delay(15, 50)

        if not self.running:
            return

        # Fase 3: Follows estratégicos (Acción principal)
        self._log("\n--- Fase principal: Follows estratégicos ---")
        all_targets = []
        for accounts in TARGET_ACCOUNTS.values():
            all_targets.extend(accounts)
        random.shuffle(all_targets)

        # Solo 2-4 targets por sesión
        targets_count = random.randint(2, min(4, len(all_targets)))
        session_targets = all_targets[:targets_count]

        for target in session_targets:
            if not self.running:
                break
            if self.stats["follows_today"] >= day_limit:
                self._log("⛔ Límite diario alcanzado")
                break

            remaining = day_limit - self.stats["follows_today"]
            per_target = min(random.randint(4, 8), remaining)

            self.follow_from_target(target, max_follows=per_target)

            if not self.running:
                break

            # Pausa muy larga y variable entre targets (para no ser un robot ametralladora)
            human_delay(90, 240)

        # Fase 4: Cierre natural (A veces cierra rápido, a veces ve feed de nuevo)
        if self.running and random.random() < 0.6: # 60% de probabilidad de ver feed al final
            self._log("\n--- Fase final: Feed de cierre ---")
            self.browse_feed()

        # Guardar sesión
        self.stats["sessions_today"] += 1
        self._save_all()
        try:
            self.cl.dump_settings(self.session_file)
        except Exception:
            pass

        self._log(f"\n{'='*50}")
        self._log(f"  ✅ Sesión completada")
        self._log(f"  Follows hoy: {self.stats['follows_today']}")
        self._log(f"  Likes hoy: {self.stats['likes_today']}")
        self._log(f"  Total follows: {self.stats['total_follows']}")
        self._log(f"{'='*50}")

    def _sleep_interruptible(self, seconds):
        """Duerme en trozos de 10s para reaccionar a Ctrl+C sin delay."""
        end = time.time() + seconds
        while self.running and time.time() < end:
            time.sleep(min(10, end - time.time()))

    def _seconds_until_active(self):
        """Segundos hasta el próximo horario activo."""
        now = datetime.now()
        start_h = LIMITS["active_hours_start"]
        end_h = LIMITS["active_hours_end"]
        if start_h <= now.hour < end_h:
            return 0  # Ya estamos en horario activo
        # Calcular cuándo empieza el próximo bloque activo
        if now.hour >= end_h:
            # Pasó medianoche: el next start es mañana
            next_start = now.replace(
                hour=start_h, minute=random.randint(0, 15),
                second=0, microsecond=0
            ) + timedelta(days=1)
        else:
            # Antes del horario: esperar a hoy
            next_start = now.replace(
                hour=start_h, minute=random.randint(0, 15),
                second=0, microsecond=0
            )
        return max(0, int((next_start - now).total_seconds()))

    def run_loop(self):
        """Ejecuta el bot en bucle 24/7 con pausas naturales y horario humano."""
        self._log("🚀 Bot iniciado en modo continuo 24/7")
        self._log("   Presiona Ctrl+C para detener\n")

        consecutive_errors = 0

        while self.running:
            try:
                # ── Horario nocturno: dormir hasta la hora activa ──
                wait_s = self._seconds_until_active()
                if wait_s > 0:
                    wake_at = datetime.now() + timedelta(seconds=wait_s)
                    self._log(f"😴 Fuera de horario — durmiendo hasta {wake_at.strftime('%H:%M')}")
                    self._sleep_interruptible(wait_s)
                    if not self.running:
                        break
                    continue  # Volver al inicio para re-evaluar

                # ── Decidir tipo de sesión ──
                # 30% de las sesiones son "perezosas" (solo navegar)
                # Esto rompe el patrón de "siempre que abre la app hace follows"
                if random.random() < 0.30:
                    if self.login():
                        self.lazy_session()
                    consecutive_errors = 0
                else:
                    self.run_session()
                    consecutive_errors = 0

                if not self.running:
                    break

                # Pausa entre sesiones: 1.5-4 horas (variación humana amplia)
                pause_min = random.randint(90, 240)
                # Añadir jitter de ±25 min
                pause_min += random.randint(-25, 25)
                pause_min = max(45, pause_min)

                next_time = datetime.now() + timedelta(minutes=pause_min)
                self._log(f"\n💤 Próxima sesión: {next_time.strftime('%H:%M')} ({pause_min} min)")
                self._sleep_interruptible(pause_min * 60)

            except KeyboardInterrupt:
                break
            except (OSError, ClientError) as e:
                error_msg = str(e).lower()
                if any(k in error_msg for k in ["blacklist", "ip address", "spam", "suspect", "block"]):
                    consecutive_errors += 1
                    self._log(f"\n🚫 IP BLOQUEADA por Instagram durante ejecución: {e}")
                    # Penalización exponencial: 1h, 2h, 3h, max 4h
                    wait = min(3600 * consecutive_errors, 14400)
                    self._log(f"   => Cambia de IP. Esperando {wait//60} min para enfriar... (bloqueo {consecutive_errors})")
                    self._sleep_interruptible(wait)
                else:
                    consecutive_errors += 1
                    self._log(f"\n📡 Error de red/conexión: {e}")
                    if self._wait_for_connection():
                        self._log("🔄 Reintentando operación tras recuperar conexión...")
                        consecutive_errors = 0
                    else:
                        break
            except Exception as e:
                consecutive_errors += 1
                wait = min(1800 * consecutive_errors, 7200)
                self._log(f"\n❌ Error inesperado: {e}")
                self._log(f"   Esperando {wait//60} min antes de reintentar...")
                self._sleep_interruptible(wait)

        self._save_all()
        self._log("\n👋 Bot detenido correctamente")


# ==================== EJECUCIÓN ====================

if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════╗
    ║       DEVIA GROWTH BOT v2.0 — Stealth       ║
    ║    Samsung Galaxy A35 5G — SM-A356B          ║
    ╠══════════════════════════════════════════════╣
    ║  🛡️  Anti-detección — dispositivo único      ║
    ║  🔄  Modo continuo 24/7                      ║
    ║  📡  Auto-reconexión si se pierde internet   ║
    ║  ⏱️  Warm-up gradual automático              ║
    ╚══════════════════════════════════════════════╝
    """)
    bot = DeviaBot(USERNAME, PASSWORD, PROXY)
    bot.run_loop()