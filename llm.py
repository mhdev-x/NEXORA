"""Accès au modèle d'IA gratuit, avec bascule automatique.

Contrat (cahier v4.0, section 11) :

    appeler_llm(messages: list[dict], json_mode: bool = False) -> tuple[str, str]

Elle renvoie (texte_de_la_réponse, nom_du_modèle_qui_a_répondu).

Trois fournisseurs au format compatible OpenAI, essayés dans l'ordre :
  1. Groq       (GROQ_API_KEY)   — premier choix, très rapide ;
  2. Gemini     (GEMINI_API_KEY + MODELE_GEMINI) ;
  3. Ollama     (local, http://localhost:11434/v1, sans internet).

Si la variable FOURNISSEUR vaut « groq », « gemini » ou « ollama », on
n'utilise QUE ce fournisseur (comportement du kit de départ).
Sinon on essaie les autres dans l'ordre et on passe au suivant en cas de
panne, de quota ou de clé absente.

Les adresses de base sont écrites ici, pas dans le .env (section 11).
La clé reste dans le .env : aucune clé ne doit apparaître dans le code.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# On lit le .env placé à côté de ce fichier, où qu'on lance Python.
load_dotenv(Path(__file__).resolve().parent / ".env")

# Adresses imposées par le cahier (section 11)
BASE_GROQ = "https://api.groq.com/openai/v1"
BASE_GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai/"
BASE_OLLAMA = "http://localhost:11434/v1"

MODELE_GROQ_DEFAUT = "openai/gpt-oss-20b"
MODELE_OLLAMA_DEFAUT = "qwen2.5:3b"

# Rempli après chaque réponse réussie (l'interface l'affiche).
DERNIER_MODELE = ""
DERNIER_FOURNISSEUR = ""


class ErreurLLM(RuntimeError):
    """Aucun fournisseur n'a pu répondre. Le message est lisible tel quel."""


class ErreurConfiguration(ErreurLLM):
    """La configuration (.env / FOURNISSEUR) est incorrecte."""


def reinitialiser() -> None:
    """Remet à zéro l'affichage du dernier modèle (utile pour les tests)."""
    global DERNIER_MODELE, DERNIER_FOURNISSEUR
    DERNIER_MODELE = ""
    DERNIER_FOURNISSEUR = ""


# ---------------------------------------------------------------------------
# Construire la liste des fournisseurs à essayer
# ---------------------------------------------------------------------------

def _fournisseur_groq(modele_defaut: str) -> dict:
    return {
        "nom": "groq",
        "base_url": BASE_GROQ,
        "cle": os.getenv("GROQ_API_KEY", "").strip(),
        "modele": os.getenv("MODELE", "").strip() or modele_defaut,
    }


def _fournisseur_gemini(modele: str) -> dict:
    return {
        "nom": "gemini",
        "base_url": BASE_GEMINI,
        "cle": os.getenv("GEMINI_API_KEY", "").strip(),
        "modele": modele,
    }


def _fournisseur_ollama(modele: str) -> dict:
    return {
        "nom": "ollama",
        "base_url": BASE_OLLAMA,
        "cle": "ollama",  # Ollama n'utilise pas de vraie clé
        "modele": modele,
    }


def lister_fournisseurs() -> list[dict]:
    """Les fournisseurs à essayer, dans l'ordre du cahier.

    Si FOURNISSEUR est renseigné : un seul fournisseur (pas de bascule).
    Sinon : Groq (si clé), Gemini (si clé + modèle), Ollama (toujours en dernier).
    """
    force = os.getenv("FOURNISSEUR", "").strip().lower()
    modele_groq = os.getenv("MODELE", "").strip() or MODELE_GROQ_DEFAUT
    modele_gemini = os.getenv("MODELE_GEMINI", "").strip()
    modele_ollama = os.getenv("MODELE_OLLAMA", "").strip() or MODELE_OLLAMA_DEFAUT

    if force:
        if force == "groq":
            return [_fournisseur_groq(modele_groq)]
        if force == "gemini":
            # MODELE s'applique au fournisseur forcé (section 11) ;
            # sinon on prend MODELE_GEMINI.
            return [_fournisseur_gemini(os.getenv("MODELE", "").strip() or modele_gemini)]
        if force == "ollama":
            return [_fournisseur_ollama(os.getenv("MODELE", "").strip() or modele_ollama)]
        raise ErreurConfiguration(
            "FOURNISSEUR doit valoir « groq », « gemini » ou « ollama » "
            f"(reçu : {force!r}). Corrige le .env."
        )

    liste = []
    if os.getenv("GROQ_API_KEY", "").strip():
        liste.append(_fournisseur_groq(modele_groq))
    if os.getenv("GEMINI_API_KEY", "").strip() and modele_gemini:
        liste.append(_fournisseur_gemini(modele_gemini))
    liste.append(_fournisseur_ollama(modele_ollama))
    return liste


# ---------------------------------------------------------------------------
# L'appel à un fournisseur (fonction isolée pour pouvoir la tester)
# ---------------------------------------------------------------------------

def _appeler_un_fournisseur(fournisseur: dict, messages: list[dict],
                             json_mode: bool) -> str:
    """Appelle UN fournisseur et rend le texte. Lève une exception si échec."""
    from openai import OpenAI

    client = OpenAI(
        base_url=fournisseur["base_url"],
        api_key=fournisseur["cle"],
        timeout=90,
    )
    parametres = {
        "model": fournisseur["modele"],
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 8000,
    }
    if json_mode:
        parametres["response_format"] = {"type": "json_object"}

    try:
        reponse = client.chat.completions.create(**parametres)
    except Exception as erreur:
        # Quelques petits modèles (souvent Ollama) refusent response_format.
        # Dans ce cas seulement, on retente le même fournisseur sans ce champ.
        message_erreur = str(erreur).lower()
        if json_mode and ("response_format" in message_erreur
                          or "json_object" in message_erreur
                          or "json mode" in message_erreur
                          or "validate json" in message_erreur
                          or "failed_generation" in message_erreur):
            # Le fournisseur a refusé le JSON structuré (souvent une sortie
            # tronquée ou invalide). On retente SANS response_format : le prompt
            # demande déjà de répondre uniquement par un objet JSON.
            parametres.pop("response_format", None)
            reponse = client.chat.completions.create(**parametres)
        else:
            raise

    if not reponse.choices:
        raise RuntimeError("Réponse vide du fournisseur.")
    texte = (reponse.choices[0].message.content or "").strip()
    if not texte:
        raise RuntimeError("Texte de réponse vide.")
    return texte


# ---------------------------------------------------------------------------
# Le point d'entrée du contrat
# ---------------------------------------------------------------------------

def appeler_llm(messages: list[dict], json_mode: bool = False) -> tuple[str, str]:
    """Appelle le modèle avec bascule automatique.

    Rend (texte, nom_du_modele). Lève ErreurLLM si tous les fournisseurs
    possibles ont échoué ; le message dit précisément ce qui s'est passé.
    """
    global DERNIER_MODELE, DERNIER_FOURNISSEUR

    fournisseurs = lister_fournisseurs()  # peut lever ErreurConfiguration
    erreurs = []

    for fournisseur in fournisseurs:
        nom = fournisseur["nom"]
        if not fournisseur["cle"]:
            variable = "GROQ_API_KEY" if nom == "groq" else "GEMINI_API_KEY"
            erreurs.append(f"{nom} : {variable} est vide")
            continue
        if not fournisseur["modele"]:
            erreurs.append(f"{nom} : modèle non défini (MODELE_GEMINI ?)")
            continue
        try:
            texte = _appeler_un_fournisseur(fournisseur, messages, json_mode)
            DERNIER_MODELE = fournisseur["modele"]
            DERNIER_FOURNISSEUR = nom
            return texte, fournisseur["modele"]
        except Exception as erreur:  # panne, quota, clé invalide, réponse vide...
            erreurs.append(f"{nom} ({fournisseur['modele']}) : "
                           f"{type(erreur).__name__} — {str(erreur)[:240]}")
            continue

    if not erreurs:
        erreurs.append("aucun fournisseur configuré")

    raise ErreurLLM(
        "Le modèle d'IA n'a pas pu répondre. Détail des essais :\n- "
        + "\n- ".join(erreurs)
        + "\n\nVérifie la clé dans .env et la connexion. "
          "En dernier recours, démarre Ollama (ollama serve) et mets "
          "FOURNISSEUR=ollama dans .env."
    )


def modele_qui_repond() -> str:
    """Texte à afficher à l'écran : « modele (fournisseur) », ou une chaîne vide."""
    if not DERNIER_MODELE:
        return ""
    return f"{DERNIER_MODELE} ({DERNIER_FOURNISSEUR})"
