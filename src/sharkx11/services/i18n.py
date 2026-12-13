"""Small string catalogue for the CLI and notifications.

The Qt UI uses real .ts/.qm translations (resources/translations). This table
covers the strings the CLI prints and the tray notifications, which do not run
through QTranslator.
"""

from __future__ import annotations

import os

LANG = os.environ.get("SHARKX11_LANG") or os.environ.get("LANGUAGE") or os.environ.get("LANG") or "es"

ES = {
    "app.name": "SharkX11",
    "device.none": "No se encontró el Attack Shark X11.",
    "device.asleep": "El ratón está dormido. Muévelo y vuelve a intentarlo.",
    "device.asleep_retry": "El ratón está dormido. Muévelo; reintentaré la última acción.",
    "device.retrying": "Moviendo… reintentando el último cambio.",
    "device.wrong_model": "El dispositivo conectado no es un X11 (modelo 0x55).",
    "device.permission": "Sin permiso para /dev/hidraw. Instala la regla udev y reconecta el ratón.",
    "apply.done": "Cambios aplicados y verificados.",
    "apply.nothing": "No hay cambios que aplicar.",
    "apply.verify_failed": "La lectura de verificación no coincide; no se confirma el cambio.",
    "battery.low": "Batería baja: {percent} %.",
    "battery.critical": "Batería crítica: {percent} %. Conecta el cable.",
    "battery.charging": "Cargando: {percent} %.",
    "profile.saved": "Perfil «{name}» guardado.",
    "profile.applied": "Perfil «{name}» aplicado: {sections}.",
    "profile.deleted": "Perfil «{name}» eliminado.",
    "backup.saved": "Copia de seguridad guardada en {path}.",
    "backup.restored": "Copia restaurada: {kind}.",
    "macro.recording": "Grabando macro… pulsa Detener al terminar.",
    "macro.saved": "Macro «{name}» guardada en el botón {button}.",
    "tray.battery": "Batería: {percent} %",
    "tray.profile": "Perfil: {name}",
    "tray.open": "Abrir SharkX11",
    "tray.quit": "Salir",
    "status.ready": "Listo",
    "status.connected": "Ratón conectado y leído.",
    "status.diagnostics": "Diagnóstico leído.",
    "macro.recorded": "Grabación terminada: {count} eventos.",
}

EN = {
    "app.name": "SharkX11",
    "device.none": "Attack Shark X11 not found.",
    "device.asleep": "The mouse is asleep. Move it and try again.",
    "device.asleep_retry": "The mouse is asleep. Move it; I will retry the last action.",
    "device.retrying": "Move the mouse… retrying the last change.",
    "device.wrong_model": "The connected device is not an X11 (model 0x55).",
    "device.permission": "No permission for /dev/hidraw. Install the udev rule and reconnect the mouse.",
    "apply.done": "Changes applied and verified.",
    "apply.nothing": "There is nothing to apply.",
    "apply.verify_failed": "The read-back does not match; the change is not confirmed.",
    "battery.low": "Low battery: {percent} %.",
    "battery.critical": "Critical battery: {percent} %. Plug the cable.",
    "battery.charging": "Charging: {percent} %.",
    "profile.saved": "Profile “{name}” saved.",
    "profile.applied": "Profile “{name}” applied: {sections}.",
    "profile.deleted": "Profile “{name}” deleted.",
    "backup.saved": "Backup saved to {path}.",
    "backup.restored": "Backup restored: {kind}.",
    "macro.recording": "Recording macro… press Stop when done.",
    "macro.saved": "Macro “{name}” saved on button {button}.",
    "tray.battery": "Battery: {percent} %",
    "tray.profile": "Profile: {name}",
    "tray.open": "Open SharkX11",
    "tray.quit": "Quit",
    "status.ready": "Ready",
    "status.connected": "Mouse connected and read.",
    "status.diagnostics": "Diagnostics read.",
    "macro.recorded": "Recording finished: {count} events.",
}

_TABLES = {"es": ES, "en": EN}


def language() -> str:
    code = LANG.split(":")[0].split(".")[0].lower()
    return "es" if code.startswith("es") else "en"


def tr(key: str, **values: object) -> str:
    table = _TABLES[language()]
    text = table.get(key) or ES.get(key) or key
    return text.format(**values) if values else text
