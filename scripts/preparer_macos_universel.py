#!/usr/bin/env python3
"""Prépare les dépendances natives pour une application macOS universelle.

Certains paquets natifs, dont pydantic-core, jiter et lxml, ne sont pas
toujours installés avec les deux architectures. Ce script installe la roue
universelle lorsqu'elle existe, sinon télécharge les roues Intel et ARM,
fusionne les extensions avec delocate, puis les réinstalle.

À lancer avec le Python universel, après installation des dépendances :
    python -m pip install delocate
    python scripts/preparer_macos_universel.py
"""

from __future__ import annotations

from importlib import metadata
import platform
from pathlib import Path
import subprocess
import sys
import sysconfig
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PAQUETS_NATIFS = ("pydantic-core", "jiter", "lxml")
PLATEFORMES = ("macosx_11_0_x86_64", "macosx_11_0_arm64")


def executer(commande: list[str], *, verifier: bool = True, capturer: bool = False):
    print(">", " ".join(str(x) for x in commande), flush=True)
    return subprocess.run(
        commande,
        cwd=ROOT,
        check=verifier,
        text=True,
        capture_output=capturer,
    )


def architectures(fichier: Path) -> set[str]:
    resultat = subprocess.run(
        ["lipo", "-archs", str(fichier)],
        check=True,
        text=True,
        capture_output=True,
    )
    return set(resultat.stdout.split())


def est_universel(fichier: Path) -> bool:
    return {"x86_64", "arm64"}.issubset(architectures(fichier))


def fichiers_natifs(paquet: str) -> list[Path]:
    distribution = metadata.distribution(paquet)
    fichiers = []
    for entree in distribution.files or []:
        if str(entree).endswith((".so", ".dylib")):
            chemin = Path(distribution.locate_file(entree))
            if chemin.is_file():
                fichiers.append(chemin)
    return fichiers


def verifier_python() -> None:
    if sys.platform != "darwin":
        raise SystemExit("Cette préparation ne fonctionne que sur macOS.")
    plateforme = sysconfig.get_platform()
    if "universal2" not in plateforme:
        raise SystemExit(
            "Le Python courant n'est pas universel (" + plateforme + "). "
            "Installe le Python officiel universal2 de python.org."
        )
    if not est_universel(Path(sys.executable)):
        raise SystemExit("L'exécutable Python courant ne contient pas les deux architectures.")
    print("Python universel :", sys.executable)
    print("Architecture de la machine :", platform.machine())


def telecharger_roue(
    paquet: str,
    version: str,
    plateforme: str,
    dossier: Path,
    *,
    obligatoire: bool = True,
) -> Path | None:
    commande = [
        sys.executable, "-m", "pip", "download", "-q",
        "--no-deps", "--only-binary=:all:",
        "--platform", plateforme,
        "--python-version", f"{sys.version_info.major}.{sys.version_info.minor}",
        "--implementation", "cp",
        "--abi", f"cp{sys.version_info.major}{sys.version_info.minor}",
        paquet + "==" + version,
        "-d", str(dossier),
    ]
    resultat = executer(commande, verifier=False, capturer=True)
    roues = sorted(dossier.glob("*.whl"))
    if resultat.returncode != 0 or not roues:
        if obligatoire:
            detail = (resultat.stderr or resultat.stdout or "").strip()[-1000:]
            raise SystemExit(
                "Impossible de télécharger " + paquet + " pour " + plateforme + ".\n" + detail
            )
        return None
    return roues[0]


def installer_roue(roue: Path) -> None:
    executer([
        sys.executable, "-m", "pip", "install", "-q",
        "--force-reinstall", "--no-deps", str(roue),
    ])


def fusionner_paquet(paquet: str, dossier_temporaire: Path) -> None:
    version = metadata.version(paquet)
    fichiers = fichiers_natifs(paquet)
    if fichiers and all(est_universel(f) for f in fichiers):
        print(paquet, version, "est déjà universel.")
        return
    print("\nFusion de", paquet, version)

    dossier_paquet = dossier_temporaire / paquet.replace("-", "_")
    dossier_universel = dossier_paquet / "universel"
    dossier_universel.mkdir(parents=True, exist_ok=True)
    roue_universelle = telecharger_roue(
        paquet, version, "macosx_11_0_universal2", dossier_universel, obligatoire=False
    )
    if roue_universelle is not None:
        installer_roue(roue_universelle)
    else:
        roues = []
        for indice, plateforme in enumerate(PLATEFORMES):
            dossier = dossier_paquet / ("arch" + str(indice))
            dossier.mkdir(parents=True, exist_ok=True)
            roue = telecharger_roue(paquet, version, plateforme, dossier)
            roues.append(roue)
        dossier_fusion = dossier_paquet / "fusion"
        dossier_fusion.mkdir(parents=True, exist_ok=True)
        executer([
            sys.executable, "-m", "delocate.cmd.delocate_merge",
            "-w", str(dossier_fusion), str(roues[0]), str(roues[1]),
        ])
        fusionnees = sorted(dossier_fusion.glob("*.whl"))
        if len(fusionnees) != 1:
            raise SystemExit("delocate n'a pas produit une seule roue universelle pour " + paquet + ".")
        installer_roue(fusionnees[0])

    apres = fichiers_natifs(paquet)
    if not apres or not all(est_universel(f) for f in apres):
        raise SystemExit(paquet + " n'est toujours pas universel après la fusion.")
    print(paquet, "est maintenant universel.")


def main() -> int:
    verifier_python()
    try:
        import delocate  # noqa: F401
    except ImportError:
        raise SystemExit(
            "delocate est absent. Lance d'abord : python -m pip install delocate"
        )
    with tempfile.TemporaryDirectory(prefix="nexora-universel-") as dossier:
        temporaire = Path(dossier)
        for paquet in PAQUETS_NATIFS:
            fusionner_paquet(paquet, temporaire)
    print("\nDépendances natives universelles prêtes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
