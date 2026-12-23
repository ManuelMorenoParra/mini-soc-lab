# Informe de Remediación — Consultas Parametrizadas en `/login`

## Objetivo
Eliminar la vulnerabilidad de SQL Injection (CWE-89) detectada en `/login` y verificar que el ataque queda bloqueado y registrado correctamente para su monitorización.

## Solución aplicada (`app-hardened/app.py`)
Se creó una versión corregida de la API desplegada en `http://127.0.0.1:5001/login` para poder comparar ambos entornos en paralelo. En el endpoint `POST /login` se sustituyó la concatenación de cadenas por una **consulta parametrizada** con marcadores de posición (`?`) en SQLite:

```python
# VERSIÓN SEGURA (consulta parametrizada: impide SQL Injection)
conn = sqlite3.connect("lab.db")
c = conn.cursor()
query = "SELECT * FROM users WHERE username = ? AND password = ?"
c.execute(query, (user, pwd))
result = c.fetchone()
conn.close()
```

Con esta técnica, el motor SQL trata el valor `admin' --` literalmente como texto plano del nombre de usuario y nunca como código SQL ejecutable.

## Verificación post-remediación
Se reconstruyó y levantó el entorno con `docker compose up -d --build` y se repitió exactamente el mismo payload contra el puerto `5001`:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:5001/login" -Method Post -ContentType "application/json" -Body '{"username":"admin'' -- ","password":"x"}'
```

- **Respuesta HTTP:** `401 Unauthorized`

```json
{
  "message": "Credenciales inválidas",
  "status": "error"
}
```

- **Registro en `logs/security.log`:**

```text
2026-12-23 15:54:14,026 | WARNING | LOGIN_FAILED user=admin' --  ip=172.18.0.1
```

- **Detección SOC (`alert_notifier.py`):** Alerta de intento fallido enviada a Discord `#alertas-soc` (`Intento de SQL Injection fallido`).