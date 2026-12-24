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
import threading
import time
from pathlib import Path

from dotenv import load_dotenv

# On lit le .env placé à côté de ce fichier, où qu'on lance Python.
load_dotenv(Path(__file__).resolve().parent / ".env")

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
TIMEOUT_SECONDES = 20

# Cooldown court en mémoire par fournisseur (secondes) selon la catégorie d'erreur.
COOLDOWN_PAR_CATEGORIE = {
    "quota_429": 60.0,
    "timeout": 30.0,
    "authentification": 60.0,
}

_LIBELLES_CATEGORIES = {
    "configuration": "configuration",
    "quota_429": "quota / 429",
    "timeout": "timeout",
    "reponse_vide": "réponse vide",
    "authentification": "authentification (401/403)",
    "erreur": "erreur",
}

_VERROU_ETAT = threading.Lock()
_COOLDOWNS: dict[str, float] = {}

# Rempli après chaque réponse réussie (l'interface l'affiche).
DERNIER_MODELE = ""
DERNIER_FOURNISSEUR = ""


class ErreurLLM(RuntimeError):
    """Aucun fournisseur n'a pu répondre. Le message est lisible tel quel."""


class ErreurConfiguration(ErreurLLM):
    """La configuration (.env / FOURNISSEUR) est incorrecte."""


def reinitialiser() -> None:
    """Remet à zéro l'affichage du dernier modèle et les cooldowns en mémoire."""
    global DERNIER_MODELE, DERNIER_FOURNISSEUR
    with _VERROU_ETAT:
        DERNIER_MODELE = ""
        DERNIER_FOURNISSEUR = ""
        _COOLDOWNS.clear()


# ---------------------------------------------------------------------------
# Classification des erreurs et cooldown court en mémoire
# ---------------------------------------------------------------------------

def _classer_erreur(erreur: BaseException) -> str:
    """Classe une erreur LLM dans une catégorie uniforme et lisible."""
    if isinstance(erreur, ErreurConfiguration):
        return "configuration"

    statut = getattr(erreur, "status_code", None)
    nom_type = type(erreur).__name__.lower()
    message = str(erreur).lower()

    if (statut == 429
            or "ratelimit" in nom_type
            or "429" in message
            or "rate limit" in message
            or "rate_limit" in message
            or "too many requests" in message
            or "quota" in message
            or "resource_exhausted" in message
            or "resource exhausted" in message):
        return "quota_429"

    if (isinstance(erreur, TimeoutError)
            or "timeout" in nom_type
            or "timed out" in message
            or "timeout" in message
            or "délai dépassé" in message
            or "delai depasse" in message
            or "deadline exceeded" in message):
        return "timeout"

    if ("réponse vide" in message
            or "reponse vide" in message
            or "empty response" in message):
        return "reponse_vide"

    if (statut in (401, 403)
            or "authentication" in nom_type
            or "permissiondenied" in nom_type
            or "invalid api key" in message
            or "invalid_api_key" in message
            or "incorrect api key" in message
            or "unauthorized" in message
            or "forbidden" in message):
        return "authentification"

    cause = getattr(erreur, "__cause__", None)
    if cause is not None and cause is not erreur:
        return _classer_erreur(cause)

    return "erreur"


def _formater_erreur_fournisseur(fournisseur: dict, categorie: str,
                               erreur: BaseException) -> str:
    libelle = _LIBELLES_CATEGORIES.get(categorie, "erreur")
    detail = str(erreur).replace("\n", " ").strip()[:240]
    return (f"{fournisseur['nom']} ({fournisseur['modele']}) [{libelle}] : "
            f"{type(erreur).__name__} - {detail}")


def _secondes_cooldown_restantes(nom: str) -> float:
    maintenant = time.monotonic()
    with _VERROU_ETAT:
        fin = _COOLDOWNS.get(nom)
        if fin is None:
            return 0.0
        restant = fin - maintenant
        if restant <= 0:
            _COOLDOWNS.pop(nom, None)
            return 0.0
        return restant


def _activer_cooldown(nom: str, categorie: str) -> None:
    duree = COOLDOWN_PAR_CATEGORIE.get(categorie, 0.0)
    if duree <= 0:
        return
    with _VERROU_ETAT:
        _COOLDOWNS[nom] = time.monotonic() + duree


def _enregistrer_succes(fournisseur: dict) -> None:
    global DERNIER_MODELE, DERNIER_FOURNISSEUR
    with _VERROU_ETAT:
        DERNIER_MODELE = fournisseur["modele"]
        DERNIER_FOURNISSEUR = fournisseur["nom"]
        _COOLDOWNS.pop(fournisseur["nom"], None)


def _lire_reponse_texte(reponse) -> str:
    """Extrait le texte d'une réponse Chat Completions ou lève une erreur claire."""
    choices = getattr(reponse, "choices", None)
    if not choices:
        raise RuntimeError("Réponse vide du fournisseur.")
    message = getattr(choices[0], "message", None)
    if message is None:
        raise RuntimeError("Réponse vide du fournisseur.")
    texte = (getattr(message, "content", None) or "").strip()
    if not texte:
        raise RuntimeError("Texte de réponse vide.")
    return texte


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
        timeout=TIMEOUT_SECONDES,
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

    return _lire_reponse_texte(reponse)


# ---------------------------------------------------------------------------
# Bascule commune (texte et outils)
# ---------------------------------------------------------------------------

def _executer_avec_bascule(appel, entete_erreur: str,
                           inclure_aide_ollama: bool = True) -> tuple[object, str]:
    """Essaie les fournisseurs dans l'ordre avec gestion uniforme des erreurs.

    - Respecte un cooldown court en mémoire après quota/429, timeout ou 401/403.
    - Si FOURNISSEUR est forcé et que sa clé ou son modèle manque, lève
      immédiatement ErreurConfiguration.
    - Lève ErreurLLM avec un détail homogène si aucun fournisseur n'a répondu.
    """
    fournisseurs = lister_fournisseurs()  # peut lever ErreurConfiguration
    force = bool(os.getenv("FOURNISSEUR", "").strip())
    erreurs = []

    for fournisseur in fournisseurs:
        nom = fournisseur["nom"]
        if not fournisseur["cle"]:
            variable = fournisseur.get("variable_cle", "la clé")
            if force:
                raise ErreurConfiguration(
                    f"Configuration invalide pour {nom} : {variable} est vide. "
                    "Corrige le fichier .env."
                )
            erreurs.append(f"{nom} [configuration] : {variable} est vide")
            continue
        if not fournisseur["modele"]:
            variable = fournisseur.get("variable_modele", "le modèle")
            if force:
                raise ErreurConfiguration(
                    f"Configuration invalide pour {nom} : modèle non défini "
                    f"({variable} ou MODELE). Corrige le fichier .env."
                )
            erreurs.append(f"{nom} [configuration] : modèle non défini ({variable} ?)")
            continue

        restant = _secondes_cooldown_restantes(nom)
        if restant > 0:
            erreurs.append(
                f"{nom} ({fournisseur['modele']}) [cooldown] : "
                f"en pause temporaire ({int(round(restant))}s restantes)"
            )
            continue

        try:
            resultat = appel(fournisseur)
            _enregistrer_succes(fournisseur)
            return resultat, fournisseur["modele"]
        except ErreurConfiguration:
            raise
        except Exception as erreur:
            categorie = _classer_erreur(erreur)
            _activer_cooldown(nom, categorie)
            erreurs.append(_formater_erreur_fournisseur(fournisseur, categorie, erreur))
            continue

    if not erreurs:
        erreurs.append("aucun fournisseur configuré")

    message = entete_erreur + " Détail des essais :\n- " + "\n- ".join(erreurs)
    if inclure_aide_ollama:
        message += (
            "\n\nVérifie la clé dans .env et la connexion. "
            "En dernier recours, démarre Ollama (ollama serve) et mets "
            "FOURNISSEUR=ollama dans .env."
        )
    raise ErreurLLM(message)


# ---------------------------------------------------------------------------
# Les points d'entrée du contrat
# ---------------------------------------------------------------------------

def appeler_llm(messages: list[dict], json_mode: bool = False) -> tuple[str, str]:
    """Appelle le modèle avec bascule automatique.

    Rend (texte, nom_du_modele). Lève ErreurLLM si tous les fournisseurs
    possibles ont échoué ; le message dit précisément ce qui s'est passé.
    """
    texte, modele = _executer_avec_bascule(
        lambda fournisseur: _appeler_un_fournisseur(fournisseur, messages, json_mode),
        entete_erreur="Le modèle d'IA n'a pas pu répondre.",
        inclure_aide_ollama=True,
    )
    return texte, modele


def _appeler_un_fournisseur_outils(fournisseur: dict, messages: list[dict],
                                   schemas: list[dict]) -> dict:
    """Appelle un fournisseur avec des outils et rend un message assistant."""
    from openai import OpenAI

    client = OpenAI(base_url=fournisseur["base_url"], api_key=fournisseur["cle"],
                    timeout=TIMEOUT_SECONDES)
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
        if _classer_erreur(erreur) in {"quota_429", "timeout", "authentification"}:
            raise
        raise RuntimeError(f"outils refusés par {fournisseur['nom']} : {erreur}") from erreur
    choices = getattr(reponse, "choices", None)
    if not choices:
        raise RuntimeError("Réponse vide du fournisseur.")
    message = getattr(choices[0], "message", None)
    if message is None:
        raise RuntimeError("Réponse vide du fournisseur.")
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
    message, modele = _executer_avec_bascule(
        lambda fournisseur: _appeler_un_fournisseur_outils(fournisseur, messages, schemas),
        entete_erreur="La boucle d'agent n'a pas pu joindre de modèle compatible avec les outils.",
        inclure_aide_ollama=False,
    )
    return message, modele


def modele_qui_repond() -> str:
    """Texte à afficher à l'écran : « modele (fournisseur) », ou une chaîne vide."""
    with _VERROU_ETAT:
        modele = DERNIER_MODELE
        fournisseur = DERNIER_FOURNISSEUR
    if not modele:
        return ""
    return f"{modele} ({fournisseur})"
