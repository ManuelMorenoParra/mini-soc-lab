# Mini SOC Lab — Explotación, Detección y Remediación de SQL Injection

Laboratorio práctico de ciberseguridad en **Docker** que simula el ciclo completo de un incidente real: **explotación (Red Team) → monitorización y alerta automatizada (Blue Team / SOC) → remediación (AppSec)**.

Proyecto diseñado para integrar conocimientos de **administración de sistemas/redes (SMR)** y **desarrollo de software (DAM)** en un entorno aislado y reproducible.

---

## Arquitectura del laboratorio

```mermaid
flowchart LR
    A[Atacante / PowerShell] -->|POST /login SQLi| B[api-vulnerable :5000]
    A -->|POST /login SQLi| C[api-hardened :5001]
    B -->|Escribe eventos| D[(logs/security.log)]
    C -->|Escribe eventos| D
    D -->|Lectura en tiempo real| E[alert_notifier.py]
    E -->|Webhook JSON| F[Discord #alertas-soc]
```

## Estructura del repositorio

```text
mini-soc-lab/
├── README.md
├── docker-compose.yml          # Levanta ambos entornos aislados en 127.0.0.1
├── app-vulnerable/             # API Flask + SQLite vulnerable a SQL Injection (puerto 5000)
│   ├── app.py
│   ├── Dockerfile
│   └── requirements.txt
├── app-hardened/               # API corregida con consultas parametrizadas (puerto 5001)
│   ├── app.py
│   ├── Dockerfile
│   └── requirements.txt
├── automation/
│   ├── alert_notifier.py       # Monitor de logs y envío de alertas a Discord (solo stdlib)
│   └── .env.example            # Plantilla de configuración (sin secretos reales)
├── docs/
│   ├── arquitectura.png
│   ├── informe-ataque.md       # Análisis técnico del fallo y PoC
│   └── remediacion.md          # Solución aplicada y verificación
└── screenshots/                # Evidencias de explotación, alerta y bloqueo
```

## Tecnologías utilizadas

- **Infraestructura:** Docker y Docker Compose (redes aisladas, publicación únicamente en `127.0.0.1`).
- **Backend:** Python 3.12, Flask 3.1, SQLite.
- **Detección y automatización:** Python (expresiones regulares, lectura en tiempo real de logs, `urllib`), Discord Webhooks.
- **Análisis estático:** SonarQube (VS Code).

---

## Puesta en marcha

### 1. Levantar las APIs con Docker
Asegúrate de tener **Docker Desktop** iniciado y ejecuta en la raíz del proyecto:

```powershell
docker compose up -d --build
```

- **API vulnerable:** `http://127.0.0.1:5000/login`
- **API segura:** `http://127.0.0.1:5001/login`

### 2. Iniciar el monitor de alertas (Blue Team)
En una segunda terminal, configura tu webhook de Discord (opcional; sin él las alertas se imprimen igualmente en consola) y arranca el script:

```powershell
$env:DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/ID/TOKEN"
py .\automation\alert_notifier.py
```

---

## Pruebas y evidencias

### 1. Explotación — Bypass de autenticación (puerto `5000`)
Payload de SQL Injection en el campo `username`:

```powershell
Invoke-RestMethod -Uri "[http://127.0.0.1:5000/login](http://127.0.0.1:5000/login)" -Method Post -ContentType "application/json" -Body '{"username":"admin'' -- ","password":"x"}'
```

- **Resultado:** `200 OK` — `{"status": "ok", "message": "Bienvenido admin"}`
- **Log:** `LOGIN_SUCCESS user=admin' --  ip=172.18.0.1`
- **Evidencia:** `screenshots/01-sqli-poc.png`

### 2. Detección y alerta en Discord
El script `alert_notifier.py` analiza `logs/security.log` en tiempo real y detecta:
- **SQL Injection (bypass o intento fallido):** mediante expresiones regulares sobre el campo `user`.
- **Fuerza bruta:** 3 o más eventos `LOGIN_FAILED` desde la misma IP en menos de 60 segundos.

- **Evidencia:** `screenshots/02-alerta-soc.png`

### 3. Remediación — Consultas parametrizadas (puerto `5001`)
En `app-hardened/app.py` se reemplazó la concatenación directa de cadenas por una consulta parametrizada en SQLite:

```python
query = "SELECT * FROM users WHERE username = ? AND password = ?"
c.execute(query, (user, pwd))
```

Al repetir el mismo payload contra `http://127.0.0.1:5001/login`:
- **Resultado:** `401 Unauthorized` — `{"message": "Credenciales inválidas", "status": "error"}`
- **Log:** `LOGIN_FAILED user=admin' --  ip=172.18.0.1`
- **Alerta:** Notificación automática de *Intento de SQL Injection fallido* en `#alertas-soc`.
- **Evidencia:** `screenshots/03-remediacion.png`

---

## Documentación técnica y lecciones aprendidas

- [Informe de ataque (PoC e impacto)](docs/informe-ataque.md)
- [Informe de remediación y mejoras](docs/remediacion.md)

### Decisiones y aprendizajes clave
- Montar `./logs:/app/logs` en lugar de `./logs:/app` evitó sobrescribir el código fuente dentro del contenedor.
- Exponer los puertos en `127.0.0.1` limita el alcance al equipo local pese a que Flask escuche en `0.0.0.0` dentro de Docker.
- Las credenciales y URLs de webhook se gestionan mediante variables de entorno y nunca se suben al repositorio (`.env` y `logs/` están incluidos en `.gitignore`).

## Próximos pasos
- [ ] Hashear contraseñas con `werkzeug.security` (`generate_password_hash` / `check_password_hash`).
- [ ] Añadir *rate limiting* en `/login`.
- [ ] Integrar **Wazuh** como SIEM para correlación centralizada de logs.
- [ ] Automatizar escaneos SAST / contenedores con **GitHub Actions** (Bandit / Trivy).

---

> **Aviso legal:** Este proyecto es exclusivamente educativo y está diseñado para ejecutarse en un entorno local aislado. No utilices estas técnicas contra sistemas sin autorización explícita.