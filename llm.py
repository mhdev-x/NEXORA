"""Accès au modèle d'IA gratuit, avec bascule automatique.

Contrat (cahier v4.0, section 11) :

    appeler_llm(messages: list[dict], json_mode: bool = False) -> tuple[str, str]

Elle renvoie (texte_de_la_réponse, nom_du_modèle_qui_a_répondu).

Fournisseurs au format compatible OpenAI, essayés dans l'ordre :
  1. Groq       (GROQ_API_KEY) ;
  2. Gemini     (GEMINI_API_KEY + MODELE_GEMINI) ;
  3. OpenRouter (OPENROUTER_API_KEY + MODELE_OPENROUTER) ;
  4. Mistral    (MISTRAL_API_KEY + MODELE_MISTRAL) ;
  5. DeepSeek   (DEEPSEEK_API_KEY + MODELE_DEEPSEEK) ;
  6. OpenAI     (OPENAI_API_KEY + MODELE_OPENAI) ;
  7. Ollama     (local, http://localhost:11434/v1, sans internet).

Un fournisseur sans clé (ou sans modèle pour Gemini/OpenRouter/Mistral/
DeepSeek/OpenAI) est simplement ignoré. FOURNISSEUR peut forcer un seul
fournisseur : groq, gemini, openrouter, mistral, deepseek, openai ou ollama.

Les adresses de base sont écrites ici, pas dans le .env (section 11).
La clé reste dans le .env : aucune clé ne doit apparaître dans le code.
"""

from __future__ import annotations

import os
import sys

from dotenv import load_dotenv

from nexora_chemins import dossier_application, fichier_configuration

# En mode source, on lit le .env placé à côté de ce fichier, où qu'on lance
# Python. L'application de bureau fournit son propre .env dans le dossier de
# données de l'utilisateur : il a priorité sur une éventuelle configuration du
# paquet, qui ne contient jamais de clé.
_ENV_SOURCE = dossier_application() / ".env"
load_dotenv(_ENV_SOURCE)
if os.environ.get("NEXORA_DATA_DIR", "").strip() or getattr(sys, "frozen", False):
    load_dotenv(fichier_configuration(), override=True)

# Adresses imposées par le cahier (section 11)
BASE_GROQ = "https://api.groq.com/openai/v1"
BASE_GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai/"
BASE_OPENROUTER = "https://openrouter.ai/api/v1"
BASE_MISTRAL = "https://api.mistral.ai/v1"
BASE_DEEPSEEK = "https://api.deepseek.com/v1"
BASE_OPENAI = "https://api.openai.com/v1"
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

def _fournisseur_env(nom: str, base_url: str, variable_cle: str,
                     variable_modele: str, modele_defaut: str = "",
                     modele: str | None = None) -> dict:
    """Un fournisseur compatible OpenAI décrit par ses variables d'environnement."""
    if modele is None:
        modele = os.getenv(variable_modele, "").strip() or modele_defaut
    return {
        "nom": nom,
        "base_url": base_url,
        "cle": os.getenv(variable_cle, "").strip(),
        "modele": modele,
        "variable_cle": variable_cle,
        "variable_modele": variable_modele,
    }


def _fournisseur_groq(modele_defaut: str) -> dict:
    return _fournisseur_env("groq", BASE_GROQ, "GROQ_API_KEY", "MODELE",
                            modele_defaut)


def _fournisseur_gemini(modele: str = "") -> dict:
    return _fournisseur_env("gemini", BASE_GEMINI, "GEMINI_API_KEY",
                            "MODELE_GEMINI", modele=modele)


def _fournisseur_openrouter(modele: str = "") -> dict:
    return _fournisseur_env("openrouter", BASE_OPENROUTER, "OPENROUTER_API_KEY",
                            "MODELE_OPENROUTER", modele=modele)


def _fournisseur_mistral(modele: str = "") -> dict:
    return _fournisseur_env("mistral", BASE_MISTRAL, "MISTRAL_API_KEY",
                            "MODELE_MISTRAL", modele=modele)


def _fournisseur_deepseek(modele: str = "") -> dict:
    return _fournisseur_env("deepseek", BASE_DEEPSEEK, "DEEPSEEK_API_KEY",
                            "MODELE_DEEPSEEK", modele=modele)


def _fournisseur_openai(modele: str = "") -> dict:
    return _fournisseur_env("openai", BASE_OPENAI, "OPENAI_API_KEY",
                            "MODELE_OPENAI", modele=modele)


def _fournisseur_ollama(modele: str) -> dict:
    return _fournisseur_env("ollama", BASE_OLLAMA, "OLLAMA_SANS_CLE",
                            "MODELE_OLLAMA", modele=modele) | {"cle": "ollama"}


def lister_fournisseurs() -> list[dict]:
    """Les fournisseurs à essayer, dans l'ordre du cahier.

    Si FOURNISSEUR est renseigné : un seul fournisseur (pas de bascule).
    Sinon : Groq (si clé), Gemini (si clé + modèle), Ollama (toujours en dernier).
    """
    force = os.getenv("FOURNISSEUR", "").strip().lower()
    modele_groq = os.getenv("MODELE", "").strip() or MODELE_GROQ_DEFAUT
    modele_gemini = os.getenv("MODELE_GEMINI", "").strip()
    modele_ollama = os.getenv("MODELE_OLLAMA", "").strip() or MODELE_OLLAMA_DEFAUT

    modele_openrouter = os.getenv("MODELE_OPENROUTER", "").strip()
    modele_mistral = os.getenv("MODELE_MISTRAL", "").strip()
    modele_deepseek = os.getenv("MODELE_DEEPSEEK", "").strip()
    modele_openai = os.getenv("MODELE_OPENAI", "").strip()
    modele_force = os.getenv("MODELE", "").strip()

    if force:
        if force == "groq":
            return [_fournisseur_groq(modele_groq)]
        if force == "gemini":
            return [_fournisseur_gemini(modele_force or modele_gemini)]
        if force == "openrouter":
            return [_fournisseur_openrouter(modele_force or modele_openrouter)]
        if force == "mistral":
            return [_fournisseur_mistral(modele_force or modele_mistral)]
        if force == "deepseek":
            return [_fournisseur_deepseek(modele_force or modele_deepseek)]
        if force == "openai":
            return [_fournisseur_openai(modele_force or modele_openai)]
        if force == "ollama":
            return [_fournisseur_ollama(modele_force or modele_ollama)]
        raise ErreurConfiguration(
            "FOURNISSEUR doit valoir « groq », « gemini », « openrouter », "
            "« mistral », « deepseek », « openai » ou « ollama » "
            f"(reçu : {force!r}). Corrige le .env."
        )

    liste = []
    if os.getenv("GROQ_API_KEY", "").strip():
        liste.append(_fournisseur_groq(modele_groq))
    if os.getenv("GEMINI_API_KEY", "").strip() and modele_gemini:
        liste.append(_fournisseur_gemini(modele_gemini))
    if os.getenv("OPENROUTER_API_KEY", "").strip() and modele_openrouter:
        liste.append(_fournisseur_openrouter(modele_openrouter))
    if os.getenv("MISTRAL_API_KEY", "").strip() and modele_mistral:
        liste.append(_fournisseur_mistral(modele_mistral))
    if os.getenv("DEEPSEEK_API_KEY", "").strip() and modele_deepseek:
        liste.append(_fournisseur_deepseek(modele_deepseek))
    if os.getenv("OPENAI_API_KEY", "").strip() and modele_openai:
        liste.append(_fournisseur_openai(modele_openai))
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
        timeout=20,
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
            variable = fournisseur.get("variable_cle", "la clé")
            erreurs.append(f"{nom} : {variable} est vide")
            continue
        if not fournisseur["modele"]:
            variable = fournisseur.get("variable_modele", "le modèle")
            erreurs.append(f"{nom} : modèle non défini ({variable} ?)")
            continue
        try:
            texte = _appeler_un_fournisseur(fournisseur, messages, json_mode)
            DERNIER_MODELE = fournisseur["modele"]
            DERNIER_FOURNISSEUR = nom
            return texte, fournisseur["modele"]
        except Exception as erreur:  # panne, quota, clé invalide, réponse vide...
            erreurs.append(f"{nom} ({fournisseur['modele']}) : "
                           f"{type(erreur).__name__} - {str(erreur)[:240]}")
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


def _appeler_un_fournisseur_outils(fournisseur: dict, messages: list[dict],
                                   schemas: list[dict]) -> dict:
    """Appelle un fournisseur avec des outils et rend un message assistant."""
    from openai import OpenAI

    client = OpenAI(base_url=fournisseur["base_url"], api_key=fournisseur["cle"],
                    timeout=20)
    try:
        reponse = client.chat.completions.create(
            model=fournisseur["modele"],
            messages=messages,
            temperature=0.2,
            max_tokens=8000,
            tools=schemas,
            tool_choice="auto",
        )
    except Exception as erreur:
        raise RuntimeError(f"outils refusés par {fournisseur['nom']} : {erreur}") from erreur
    if not reponse.choices:
        raise RuntimeError("Réponse vide du fournisseur.")
    message = reponse.choices[0].message
    contenu = (getattr(message, "content", None) or "").strip()
    appels = []
    for appel in getattr(message, "tool_calls", None) or []:
        fonction = getattr(appel, "function", None)
        if fonction is None and isinstance(appel, dict):
            fonction = appel.get("function", {})
        nom = getattr(fonction, "name", None) if not isinstance(fonction, dict) else fonction.get("name")
        arguments = (getattr(fonction, "arguments", None) if not isinstance(fonction, dict)
                     else fonction.get("arguments"))
        appel_id = getattr(appel, "id", None) if not isinstance(appel, dict) else appel.get("id")
        if nom:
            appels.append({"id": appel_id or f"appel-{len(appels) + 1}",
                           "type": "function",
                           "function": {"name": nom,
                                        "arguments": arguments or "{}"}})
    if not contenu and not appels:
        raise RuntimeError("Réponse vide du fournisseur.")
    return {"role": "assistant", "content": contenu, "tool_calls": appels}


def appeler_llm_outils(messages: list[dict], schemas: list[dict]) -> tuple[dict, str]:
    """Appelle le modèle avec des outils et renvoie (message assistant, modèle).

    Le message contient role, content et tool_calls. Les fournisseurs sont
    essayés dans le même ordre que appeler_llm, avec la même bascule.
    """
    global DERNIER_MODELE, DERNIER_FOURNISSEUR
    fournisseurs = lister_fournisseurs()
    erreurs = []
    for fournisseur in fournisseurs:
        nom = fournisseur["nom"]
        if not fournisseur["cle"]:
            erreurs.append(f"{nom} : clé vide")
            continue
        if not fournisseur["modele"]:
            erreurs.append(f"{nom} : modèle non défini")
            continue
        try:
            message = _appeler_un_fournisseur_outils(fournisseur, messages, schemas)
            DERNIER_MODELE = fournisseur["modele"]
            DERNIER_FOURNISSEUR = nom
            return message, fournisseur["modele"]
        except Exception as erreur:
            erreurs.append(f"{nom} ({fournisseur['modele']}) : {type(erreur).__name__} - "
                           f"{str(erreur)[:240]}")
    raise ErreurLLM(
        "La boucle d'agent n'a pas pu joindre de modèle compatible avec les outils. "
        "Détail des essais :\n- " + "\n- ".join(erreurs or ["aucun fournisseur configuré"])
    )


def modele_qui_repond() -> str:
    """Texte à afficher à l'écran : « modele (fournisseur) », ou une chaîne vide."""
    if not DERNIER_MODELE:
        return ""
    return f"{DERNIER_MODELE} ({DERNIER_FOURNISSEUR})"
