#!/usr/bin/env python3
"""Construit NEXORA pour macOS et Windows avec PyInstaller.

À lancer depuis la racine du projet :
    python scripts/build_desktop.py

Sur macOS, le script produit aussi un fichier .dmg installable. Sur Windows, il
produit un dossier portable, un .zip et, si Inno Setup est installé, un
installateur NEXORA-Setup.exe.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def executer(commande: list[str], **options) -> None:
    print(">", " ".join(str(x) for x in commande), flush=True)
    subprocess.run(commande, check=True, cwd=ROOT, **options)


def empreinte(fichier: Path) -> str:
    digest = hashlib.sha256()
    with fichier.open("rb") as flux:
        for morceau in iter(lambda: flux.read(1024 * 1024), b""):
            digest.update(morceau)
    return digest.hexdigest()


def ecrire_empreintes(nom: str, fichiers: list[Path]) -> None:
    lignes = [
        empreinte(fichier) + "  " + fichier.name
        for fichier in fichiers
        if fichier.is_file()
    ]
    (DIST / nom).write_text("\n".join(lignes) + "\n", encoding="utf-8")


def construire_pyinstaller() -> None:
    try:
        import PyInstaller  # noqa: F401
        import webview  # noqa: F401
    except ImportError as erreur:
        raise SystemExit(
            "Dépendances de construction manquantes. Lance : "
            "python -m pip install -r requirements-desktop.txt\n" + str(erreur)
        )
    executer([
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", str(ROOT / "NEXORA.spec"),
    ])


def cible_macos() -> str:
    cible = os.environ.get("NEXORA_TARGET_ARCH", "").strip()
    if cible:
        if cible not in {"arm64", "x86_64", "universal2"}:
            raise SystemExit("NEXORA_TARGET_ARCH doit valoir arm64, x86_64 ou universal2.")
        return cible
    return platform.machine()


def libelle_macos(cible: str) -> str:
    return {"arm64": "arm64", "x86_64": "x64", "universal2": "universal"}.get(cible, cible)


def verifier_app_universelle(application: Path) -> None:
    executable = application / "Contents" / "MacOS" / "NEXORA"
    resultat = subprocess.check_output(["lipo", "-archs", str(executable)], text=True)
    architectures = set(resultat.split())
    if not {"x86_64", "arm64"}.issubset(architectures):
        raise SystemExit(
            "L'application n'est pas universelle : " + ", ".join(sorted(architectures))
        )


def paquet_macos() -> None:
    application = DIST / "NEXORA.app"
    if not application.is_dir():
        raise SystemExit("NEXORA.app est introuvable après la construction.")

    cible = cible_macos()
    if cible == "universal2":
        verifier_app_universelle(application)
    architecture = libelle_macos(cible)
    suffixe = "macOS-" + architecture
    archive = DIST / ("NEXORA-" + suffixe + ".zip")
    if archive.exists():
        archive.unlink()
    executer([
        "ditto", "-c", "-k", "--sequesterRsrc", "--keepParent",
        str(application), str(archive),
    ])

    dmg = DIST / ("NEXORA-" + suffixe + ".dmg")
    if dmg.exists():
        dmg.unlink()
    with tempfile.TemporaryDirectory(prefix="nexora-dmg-") as dossier:
        preparation = Path(dossier) / "NEXORA"
        preparation.mkdir()
        executer(["ditto", str(application), str(preparation / application.name)])
        os.symlink("/Applications", preparation / "Applications")
        executer([
            "hdiutil", "create",
            "-volname", "NEXORA",
            "-srcfolder", str(preparation),
            "-ov", "-format", "UDZO",
            str(dmg),
        ])

    ecrire_empreintes("SHA256SUMS-" + suffixe + ".txt", [dmg, archive])
    print("Application macOS :", application)
    print("Architecture :", cible)
    print("Image disque :", dmg)


def trouver_iscc() -> str | None:
    candidats = [
        os.environ.get("ISCC", ""),
        shutil.which("iscc") or "",
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
    ]
    for candidat in candidats:
        if candidat and Path(candidat).is_file():
            return candidat
    return None


def paquet_windows() -> None:
    dossier = DIST / "NEXORA"
    executable = dossier / "NEXORA.exe"
    if not executable.is_file():
        raise SystemExit("NEXORA.exe est introuvable après la construction.")

    archive = DIST / "NEXORA-Windows.zip"
    if archive.exists():
        archive.unlink()
    shutil.make_archive(str(DIST / "NEXORA-Windows"), "zip", root_dir=DIST, base_dir="NEXORA")

    fichiers = [archive]
    iscc = trouver_iscc()
    if iscc:
        executer([iscc, str(ROOT / "packaging" / "windows" / "NEXORA.iss")])
        installateur = DIST / "NEXORA-Setup.exe"
        if installateur.is_file():
            fichiers.append(installateur)
    else:
        print("Inno Setup introuvable : le .zip portable est prêt, sans installateur .exe.")
    ecrire_empreintes("SHA256SUMS-Windows.txt", fichiers)
    print("Application Windows :", dossier)


def main() -> int:
    if sys.platform not in {"darwin", "win32"}:
        raise SystemExit("Construis l'application sur macOS ou sur Windows (pas de compilation croisée).")
    DIST.mkdir(exist_ok=True)
    construire_pyinstaller()
    if sys.platform == "darwin":
        paquet_macos()
    else:
        paquet_windows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
