import json
import os
import re
from typing import Dict, Optional, Tuple

import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters

DEFAULT_BASE_URL = "http://localhost:8069"
# Si prefieres no usar variables de entorno, puedes fijar el token aquí
# (recomendado solo para pruebas locales).
DEFAULT_TELEGRAM_TOKEN = ""


def parse_command(text: str) -> Tuple[Optional[str], Dict[str, str]]:
    """
    Parse command text like:
    "Crear, nombre=\"Juan\", apellidos=\"Pérez\", num_socio=\"2\""
    Returns (accion, params).
    """
    if not text:
        return None, {}

    parts = text.split(",", 1)
    accion = parts[0].strip().lower()
    if not accion:
        return None, {}

    params_text = parts[1] if len(parts) > 1 else ""
    params: Dict[str, str] = {}

    # Matches clave="valor" or clave=valor
    for match in re.finditer(r"(\w+)\s*=\s*(?:\"([^\"]*)\"|([^,]+))", params_text):
        key = match.group(1).strip().lower()
        value = (match.group(2) or match.group(3) or "").strip()
        params[key] = value

    return accion, params


def build_url(base_url: str) -> str:
    return f"{base_url.rstrip('/')}/gestion/apirest/socio"


def api_post(base_url: str, payload: dict) -> dict:
    url = build_url(base_url)
    response = requests.post(url, json=payload, timeout=10)
    response.raise_for_status()
    return response.json()


def api_put(base_url: str, payload: dict) -> dict:
    url = build_url(base_url)
    response = requests.put(url, json=payload, timeout=10)
    response.raise_for_status()
    return response.json()


def api_get(base_url: str, num_socio: int) -> dict:
    url = build_url(base_url)
    params = {"data": json.dumps({"num_socio": num_socio})}
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


def api_delete(base_url: str, num_socio: int) -> dict:
    url = build_url(base_url)
    params = {"data": json.dumps({"num_socio": num_socio})}
    response = requests.delete(url, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (update.message.text or "").strip() if update.message else ""
    accion, params = parse_command(text)

    base_url = os.getenv("ODOO_BASE_URL", DEFAULT_BASE_URL)

    if accion in {"crear", "modificar", "consultar", "borrar"}:
        try:
            if accion == "crear":
                payload = {
                    "num_socio": int(params.get("num_socio", "0")),
                    "nombre": params.get("nombre", ""),
                    "apellidos": params.get("apellidos", ""),
                }
                if not payload["num_socio"] or not payload["nombre"] or not payload["apellidos"]:
                    await update.message.reply_text("Datos incompletos para crear")
                    return
                result = api_post(base_url, payload)
                await update.message.reply_text(json.dumps(result, ensure_ascii=False))
                return

            if accion == "modificar":
                payload = {
                    "num_socio": int(params.get("num_socio", "0")),
                }
                if "nombre" in params:
                    payload["nombre"] = params["nombre"]
                if "apellidos" in params:
                    payload["apellidos"] = params["apellidos"]
                if not payload["num_socio"]:
                    await update.message.reply_text("num_socio es obligatorio")
                    return
                result = api_put(base_url, payload)
                await update.message.reply_text(json.dumps(result, ensure_ascii=False))
                return

            if accion == "consultar":
                num_socio = int(params.get("num_socio", "0"))
                if not num_socio:
                    await update.message.reply_text("num_socio es obligatorio")
                    return
                result = api_get(base_url, num_socio)
                await update.message.reply_text(json.dumps(result, ensure_ascii=False))
                return

            if accion == "borrar":
                num_socio = int(params.get("num_socio", "0"))
                if not num_socio:
                    await update.message.reply_text("num_socio es obligatorio")
                    return
                result = api_delete(base_url, num_socio)
                await update.message.reply_text(json.dumps(result, ensure_ascii=False))
                return

        except requests.HTTPError as exc:
            await update.message.reply_text(f"Error HTTP: {exc}")
            return
        except Exception as exc:  # noqa: BLE001
            await update.message.reply_text(f"Error: {exc}")
            return

    await update.message.reply_text("Orden no soportada")


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN") or DEFAULT_TELEGRAM_TOKEN
    if not token:
        raise SystemExit("Falta TELEGRAM_BOT_TOKEN")

    app = ApplicationBuilder().token(token).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()


if __name__ == "__main__":
    main()
