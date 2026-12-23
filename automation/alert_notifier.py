import os
import re
import time
import json
import urllib.request
from collections import defaultdict, deque
from pathlib import Path

LOG_PATH = Path(__file__).resolve().parent.parent / "logs" / "security.log"
WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "").strip()

# Patrones básicos de SQL Injection en el campo user
SQLI_REGEX = re.compile(r"('|--|;|/\*|\*/|\bor\b\s+\d+=\d+|\bunion\b\s+\bselect\b)", re.IGNORECASE)
LOGIN_FAILED_REGEX = re.compile(r"LOGIN_FAILED\s+user=(?P<user>.*)\s+ip=(?P<ip>\S+)")
LOGIN_SUCCESS_REGEX = re.compile(r"LOGIN_SUCCESS\s+user=(?P<user>.*)\s+ip=(?P<ip>\S+)")

BRUTE_FORCE_THRESHOLD = 3
WINDOW_SECONDS = 60
failed_attempts = defaultdict(deque)


def send_alert(title: str, description: str, color: int = 0xE74C3C):
    print(f"\n[ALERTA] {title}\n{description}\n")
    if not WEBHOOK_URL:
        return

    payload = {
        "embeds": [{
            "title": f"🚨🚨🚨 {title}",
            "description": description,
            "color": color,
        }]
    }
    req = urllib.request.Request(
        WEBHOOK_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "mini-soc-lab/1.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5):
            pass
    except Exception as exc:
        print(f"[ERROR] No se pudo enviar a Discord: {exc}")


def analyze_line(line: str):
    now = time.time()

    if match := LOGIN_SUCCESS_REGEX.search(line):
        user = match.group("user").strip()
        ip = match.group("ip")
        if SQLI_REGEX.search(user):
            send_alert(
                "Posible SQL Injection detectado (LOGIN BYPASS)",
                f"**IP:** `{ip}`\n**Payload en usuario:** `{user}`\n**Estado:** Autenticación exitosa anómala",
                color=0xE74C3C,
            )

    elif match := LOGIN_FAILED_REGEX.search(line):
        user = match.group("user").strip()
        ip = match.group("ip")
        if SQLI_REGEX.search(user):
            send_alert(
                "Intento de SQL Injection fallido",
                f"**IP:** `{ip}`\n**Payload en usuario:** `{user}`",
                color=0xE67E22,
            )

        attempts = failed_attempts[ip]
        attempts.append(now)
        while attempts and now - attempts[0] > WINDOW_SECONDS:
            attempts.popleft()

        if len(attempts) >= BRUTE_FORCE_THRESHOLD:
            send_alert(
                "Posible fuerza bruta en /login",
                f"**IP:** `{ip}`\n**Fallos:** `{len(attempts)}` en menos de `{WINDOW_SECONDS}s`\n**Último usuario:** `{user}`",
                color=0xF1C40F,
            )
            attempts.clear()


def follow(path: Path):
    with path.open("r", encoding="utf-8", errors="ignore") as f:
        f.seek(0, os.SEEK_END)  # lee solo las líneas nuevas
        while True:
            line = f.readline()
            if not line:
                time.sleep(0.5)
                continue
            yield line


if __name__ == "__main__":
    print(f"[*] Monitorizando {LOG_PATH} (Ctrl+C para salir)...")
    for line in follow(LOG_PATH):
        analyze_line(line)