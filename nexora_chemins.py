"""Chemins partagés par la version web et l'application de bureau.

En mode source, les ressources sont dans le dossier du projet. Une fois
l'application construite avec PyInstaller, elles sont extraites dans
``sys._MEIPASS``. Les données de l'utilisateur, elles, restent hors du paquet
dans un dossier persistant.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

NOM_APPLICATION = "NEXORA"


def dossier_application() -> Path:
    """Dossier des modules Python, en mode source."""
    return Path(__file__).resolve().parent


def dossier_ressources() -> Path:
    """Dossier des ressources (interface, documents, logo, indices)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS).resolve()
    return dossier_application()


def dossier_donnees() -> Path:
    """Dossier persistant de l'utilisateur : historique, configuration, journaux."""
    force = os.environ.get("NEXORA_DATA_DIR", "").strip()
    if force:
        return Path(force).expanduser()

    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / NOM_APPLICATION

    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.environ.get("LOCALAPPDATA")
        if base:
            return Path(base) / NOM_APPLICATION
        return Path.home() / "AppData" / "Roaming" / NOM_APPLICATION

    base = os.environ.get("XDG_DATA_HOME", "").strip()
    return (Path(base).expanduser() if base else Path.home() / ".local" / "share") / NOM_APPLICATION


def fichier_configuration() -> Path:
    """Fichier .env propre à l'utilisateur de l'application de bureau."""
    return dossier_donnees() / ".env"


def dossier_webview() -> Path:
    """Profil du moteur de rendu : conserve le localStorage de l'historique."""
    return dossier_donnees() / "webview"


def fichier_journal() -> Path:
    """Journal technique de l'application de bureau."""
    return dossier_donnees() / "nexora.log"
