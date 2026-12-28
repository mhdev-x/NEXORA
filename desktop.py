"""Application de bureau NEXORA pour macOS et Windows.

Le même moteur Python sert l'interface locale avec FastAPI. PyWebView affiche
cette interface dans une fenêtre native. Le serveur n'écoute que sur
127.0.0.1 : aucune adresse ni aucun hébergement payant n'est nécessaire.

Pour lancer depuis les sources :  python desktop.py
Pour construire les paquets :    python scripts/build_desktop.py
"""

from __future__ import annotations

import html
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

from nexora_chemins import (
    dossier_donnees,
    dossier_webview,
    fichier_journal,
)

TITRE = "NEXORA - Agent Mentor de Conception"
PORT_BUREAU = 17860


def _configurer_journal() -> logging.Logger:
    donnees = dossier_donnees()
    donnees.mkdir(parents=True, exist_ok=True)
    journal = logging.getLogger("nexora.bureau")
    if journal.handlers:
        return journal
    journal.setLevel(logging.INFO)
    journal.propagate = False
    gestionnaire = RotatingFileHandler(
        fichier_journal(),
        maxBytes=1_000_000,
        backupCount=2,
        encoding="utf-8",
    )
    gestionnaire.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    journal.addHandler(gestionnaire)
    return journal


def _preparer_environnement() -> Path:
    """Fixe les dossiers de données avant le premier import du moteur NEXORA."""
    donnees = dossier_donnees()
    donnees.mkdir(parents=True, exist_ok=True)
    dossier_webview().mkdir(parents=True, exist_ok=True)
    os.environ["NEXORA_DESKTOP"] = "1"
    os.environ["NEXORA_DATA_DIR"] = str(donnees)
    return donnees


def _ouvrir_socket(port: int) -> socket.socket:
    """Réserve le port local avant de démarrer Uvicorn, sans course entre deux essais."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if os.name != "nt":
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(("127.0.0.1", port))
        sock.listen(128)
    except OSError:
        sock.close()
        raise
    return sock


def _attendre_serveur(url: str, fil: threading.Thread, etat: dict, delai: float = 45.0) -> None:
    """Attend que l'API locale réponde avant d'afficher la fenêtre."""
    limite = time.monotonic() + delai
    while time.monotonic() < limite:
        if etat.get("erreur") is not None:
            raise RuntimeError("Le serveur local n'a pas pu démarrer.") from etat["erreur"]
        if not fil.is_alive():
            raise RuntimeError("Le serveur local s'est arrêté avant d'être prêt.")
        try:
            with urllib.request.urlopen(url, timeout=2) as reponse:
                if reponse.status == 200:
                    return
        except (OSError, urllib.error.URLError):
            time.sleep(0.2)
    raise RuntimeError("Le serveur local n'a pas répondu dans le délai prévu.")


def _demarrer_serveur(port: int, sock: socket.socket, journal: logging.Logger):
    """Démarre Uvicorn dans un thread et renvoie le serveur, le thread et son état."""
    import uvicorn
    import web_server

    etat: dict = {"erreur": None}
    serveur: dict = {"instance": None}

    def travail() -> None:
        try:
            configuration = uvicorn.Config(
                web_server.app,
                host="127.0.0.1",
                port=port,
                loop="asyncio",
                http="h11",
                ws="none",
                log_config=None,
                access_log=False,
            )
            instance = uvicorn.Server(configuration)
            serveur["instance"] = instance
            instance.run(sockets=[sock])
        except BaseException as erreur:  # noqa: BLE001 - le thread doit signaler tout échec au thread principal
            etat["erreur"] = erreur
            journal.exception("Échec du serveur local")

    fil = threading.Thread(target=travail, name="nexora-serveur-local", daemon=True)
    fil.start()
    return serveur, fil, etat


def _arreter_serveur(serveur: dict, fil: threading.Thread, journal: logging.Logger) -> None:
    instance = serveur.get("instance")
    if instance is not None:
        instance.should_exit = True
    fil.join(timeout=10)
    if fil.is_alive():
        journal.warning("Le serveur local n'a pas rendu la main dans le délai prévu.")


def _installer_permission_micro_macos(journal: logging.Logger) -> None:
    """Autorise le micro pour la seule page locale, sans autoriser la caméra.

    WKWebView passe par le délégué d'interface de PyWebView. Sans cette réponse,
    la dictée peut être refusée avant même la demande d'autorisation macOS.
    """
    if sys.platform != "darwin":
        return
    try:
        import WebKit
        from webview.platforms import cocoa

        base = cocoa.BrowserView.BrowserDelegate
        if getattr(base, "_nexora_micro_installe", False):
            return

        class DelegateNexora(base):
            _nexora_micro_installe = True

            def webView_requestMediaCapturePermissionForOrigin_initiatedByFrame_type_decisionHandler_(
                self, webview, origin, frame, media_type, decision_handler
            ):
                autorise = False
                try:
                    type_micro = int(WebKit.WKMediaCaptureTypeMicrophone)
                    adresse = str(frame.request().URL()) if frame is not None else ""
                    autorise = int(media_type) == type_micro and adresse.startswith(
                        ("http://127.0.0.1:", "http://localhost:")
                    )
                except Exception:  # noqa: BLE001 - une erreur de permission ne doit pas arrêter l'application
                    journal.exception("Lecture de la demande de micro impossible")
                decision = (
                    WebKit.WKPermissionDecisionGrant
                    if autorise
                    else WebKit.WKPermissionDecisionDeny
                )
                decision_handler(decision)

        cocoa.BrowserView.BrowserDelegate = DelegateNexora
    except Exception:  # noqa: BLE001 - la fenêtre principale reste utilisable sans dicter
        journal.exception("Installation de l'autorisation micro macOS impossible")


def _message_erreur(titre: str, detail: str) -> str:
    return (
        "<!doctype html><html lang='fr'><meta charset='utf-8'>"
        "<title>NEXORA</title>"
        "<style>body{margin:0;padding:2rem;background:#edf4f4;color:#202936;"
        "font:16px/1.6 system-ui,sans-serif}main{max-width:38rem;margin:8vh auto;"
        "background:#fff;border:1px solid #d5e2e4;border-radius:16px;padding:2rem}"
        "h1{font-size:1.35rem}code{background:#f1f6f7;padding:.15rem .35rem;"
        "border-radius:.3rem;word-break:break-all}p{white-space:pre-wrap}</style>"
        "<main><h1>" + html.escape(titre) + "</h1><p>" + html.escape(detail) + "</p>"
        "<p>Ferme cette fenêtre, vérifie le point ci-dessus puis relance NEXORA.</p></main>"
    )


def _afficher_erreur_native(message: str, journal: logging.Logger) -> None:
    """Affiche une erreur même si PyWebView n'a pas pu être importé."""
    journal.error(message)
    if os.name == "nt":
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(0, message, TITRE, 0x10)
        except Exception:  # noqa: BLE001
            pass
    elif sys.platform == "darwin":
        try:
            script = 'display alert "NEXORA" message ' + _chaine_applescript(message) + " as critical"
            subprocess.run(["osascript", "-e", script], check=False, timeout=30)
        except Exception:  # noqa: BLE001
            pass


def _chaine_applescript(texte: str) -> str:
    return '"' + texte.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _montrer_erreur(message: str, journal: logging.Logger) -> None:
    """Présente l'erreur dans une fenêtre lisible, avec repli natif."""
    journal.error(message)
    journal.info("Journal technique : %s", fichier_journal())
    try:
        import webview

        webview.create_window(
            "NEXORA - démarrage impossible",
            html=_message_erreur("NEXORA n'a pas pu démarrer", message),
            width=720,
            height=480,
            min_size=(480, 320),
            text_select=True,
        )
        webview.start()
    except Exception:  # noqa: BLE001
        _afficher_erreur_native(message, journal)


def _lancer_fenetre(url: str, journal: logging.Logger) -> None:
    import webview

    webview.settings["ALLOW_DOWNLOADS"] = True
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    _installer_permission_micro_macos(journal)
    webview.create_window(
        TITRE,
        url=url,
        width=1400,
        height=940,
        min_size=(1024, 700),
        background_color="#EDF4F4",
        text_select=True,
        zoomable=True,
        confirm_close=False,
    )
    journal.info("Ouverture de la fenêtre NEXORA sur %s", url)
    webview.start(
        private_mode=False,
        storage_path=str(dossier_webview()),
        debug=False,
    )
    journal.info("Fenêtre NEXORA fermée")


def main() -> int:
    journal = _configurer_journal()
    try:
        donnees = _preparer_environnement()
        port = int(os.environ.get("NEXORA_DESKTOP_PORT", str(PORT_BUREAU)))
        if not (1024 <= port <= 65535):
            raise ValueError("NEXORA_DESKTOP_PORT doit être un port entre 1024 et 65535.")
        journal.info("Démarrage de NEXORA (données : %s)", donnees)
        try:
            sock = _ouvrir_socket(port)
        except OSError as erreur:
            raise RuntimeError(
                "Le port local " + str(port) + " est déjà utilisé. "
                "Une autre fenêtre NEXORA est peut-être ouverte : ferme-la puis relance. "
                "Sinon, redémarre l'ordinateur ou change NEXORA_DESKTOP_PORT."
            ) from erreur

        serveur, fil, etat = _demarrer_serveur(port, sock, journal)
        url = "http://127.0.0.1:" + str(port) + "/"
        try:
            _attendre_serveur(url + "api/config", fil, etat)
            _lancer_fenetre(url, journal)
        finally:
            _arreter_serveur(serveur, fil, journal)
            try:
                sock.close()
            except OSError:
                pass
        return 0
    except Exception as erreur:  # noqa: BLE001 - toute erreur doit être montrée à l'utilisateur
        journal.exception("NEXORA n'a pas pu démarrer")
        detail = str(erreur) or type(erreur).__name__
        detail += "\n\nJournal technique : " + str(fichier_journal())
        _montrer_erreur(detail, journal)
        return 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in {"--aide", "-h", "--help"}:
        # Utile uniquement en mode source, sans console dans le paquet final.
        try:
            print(TITRE)
            print("Lance l'application : python desktop.py")
            print("Construit les paquets : python scripts/build_desktop.py")
        except Exception:
            pass
        raise SystemExit(0)
    try:
        import multiprocessing

        multiprocessing.freeze_support()
    except Exception:
        pass
    raise SystemExit(main())
