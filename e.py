import requests
from flask import Flask, request, jsonify
from datetime import datetime, time


# ===== INPUT =====
INSTRUMENTO = "BTCUSD"
#BTCUSD, GOLD, US100

BASE_URL = "https://demo-api-capital.backend-capital.com"
# DEMO = https://demo-api-capital.backend-capital.com
# REAL = https://api-capital.backend-capital.com

HORA_INICIO = "06:00"
HORA_CIERRE = "15:55"

FACTOR_ORDEN = 0.0001
PERDIDA_MAX = 0.50   # 50%
# =================



EMAIL = "andresamat.n@gmail.com"
API_KEY = "dMCouwTwrrfCo8d0"
API_PASSWORD = "Fo6715lag."

app = Flask(__name__)

TAMANO_ORDEN = None
FECHA_CALCULO = None
CAPITAL_INICIAL = None
CAPITAL_MINIMO = None

def crear_sesion():
    r = requests.post(
        f"{BASE_URL}/api/v1/session",
        json={
            "identifier": EMAIL,
            "password": API_PASSWORD,
            "encryptedPassword": False
        },
        headers={
            "X-CAP-API-KEY": API_KEY,
            "Content-Type": "application/json"
        }
    )
    if r.status_code == 200:
        return r.headers.get("CST"), r.headers.get("X-SECURITY-TOKEN"), r.json()
    return None, None, None

def obtener_epic(cst, xst):
    r = requests.get(
        f"{BASE_URL}/api/v1/markets?searchTerm={INSTRUMENTO}",
        headers={
            "CST": cst,
            "X-SECURITY-TOKEN": xst,
            "Content-Type": "application/json"
        }
    )
    if r.status_code == 200:
        for m in r.json().get("markets", []):
            if INSTRUMENTO in m.get("epic", ""):
                return m.get("epic")
    return None

def enviar_orden(tipo, epic, size, cst, xst):
    r = requests.post(
        f"{BASE_URL}/api/v1/positions",
        json={
            "epic": epic,
            "size": size,
            "direction": tipo.upper(),
            "orderType": "MARKET",
            "expiry": "DFB"
        },
        headers={
            "CST": cst,
            "X-SECURITY-TOKEN": xst,
            "Content-Type": "application/json"
        }
    )
    return r.status_code, r.text

def cerrar_posiciones(epic, cst, xst):
    requests.post(
        f"{BASE_URL}/api/v1/positions/close",
        json={"epic": epic},
        headers={
            "CST": cst,
            "X-SECURITY-TOKEN": xst,
            "Content-Type": "application/json"
        }
    )

@app.route("/alert", methods=["POST"])
def alert():
    global TAMANO_ORDEN, FECHA_CALCULO, CAPITAL_INICIAL, CAPITAL_MINIMO

    ahora = datetime.now()
    inicio = time.fromisoformat(HORA_INICIO)
    cierre = time.fromisoformat(HORA_CIERRE)

    cst, xst, info = crear_sesion()
    if not cst:
        return jsonify({"status": 400, "response": "Sesión fallida"})

    epic = obtener_epic(cst, xst)
    if not epic:
        return jsonify({"status": 400, "response": "Epic no disponible"})

    capital_actual = info["accountInfo"]["balance"]

    if FECHA_CALCULO != ahora.date():
        CAPITAL_INICIAL = capital_actual
        CAPITAL_MINIMO = CAPITAL_INICIAL * (1 - PERDIDA_MAX)
        TAMANO_ORDEN = round(CAPITAL_INICIAL * FACTOR_ORDEN, 4)
        FECHA_CALCULO = ahora.date()

    if capital_actual <= CAPITAL_MINIMO:
        cerrar_posiciones(epic, cst, xst)
        return jsonify({"status": 200, "response": "Bloqueado por pérdida máxima diaria"})

    if ahora.time() >= cierre:
        cerrar_posiciones(epic, cst, xst)
        return jsonify({"status": 200, "response": "Cierre por horario"})

    if ahora.time() < inicio:
        return jsonify({"status": 200, "response": "Fuera de horario"})

    data = request.get_json()
    signal = data.get("signal", "").lower()

    if signal not in ["buy", "sell"]:
        return jsonify({"status": 400, "response": "Señal inválida"})

    status, response = enviar_orden(signal, epic, TAMANO_ORDEN, cst, xst)
    return jsonify({"status": status, "response": response})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)