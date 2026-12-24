"""Tests de la bascule automatique entre fournisseurs (llm.py).

    python -m pytest tests_llm.py -q

Aucun réseau : `_appeler_un_fournisseur` est remplacé par une fonction de test.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import llm


@pytest.fixture(autouse=True)
def environnement_propre(monkeypatch):
    for nom in ("FOURNISSEUR", "GROQ_API_KEY", "GEMINI_API_KEY", "MODELE",
                "MODELE_GEMINI", "MODELE_OLLAMA", "OPENROUTER_API_KEY",
                "MODELE_OPENROUTER", "MISTRAL_API_KEY", "MODELE_MISTRAL",
                "DEEPSEEK_API_KEY", "MODELE_DEEPSEEK", "OPENAI_API_KEY",
                "MODELE_OPENAI"):
        monkeypatch.delenv(nom, raising=False)
    llm.reinitialiser()
    yield
    llm.reinitialiser()


def test_sans_cle_il_ne_restera_qu_ollama():
    noms = [f["nom"] for f in llm.lister_fournisseurs()]
    assert noms == ["ollama"]


def test_ordre_groq_gemini_ollama_avec_les_cles(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    noms = [f["nom"] for f in llm.lister_fournisseurs()]
    assert noms == ["groq", "gemini", "ollama"]


def test_gemini_sans_modele_n_est_pas_essaye(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    noms = [f["nom"] for f in llm.lister_fournisseurs()]
    assert "gemini" not in noms


def test_fournisseur_force_utilise_un_seul_fournisseur(monkeypatch):
    monkeypatch.setenv("FOURNISSEUR", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    noms = [f["nom"] for f in llm.lister_fournisseurs()]
    assert noms == ["groq"]


def test_fournisseur_inconnu_leve_une_erreur_de_configuration(monkeypatch):
    monkeypatch.setenv("FOURNISSEUR", "sql")
    with pytest.raises(llm.ErreurConfiguration):
        llm.lister_fournisseurs()


def test_le_modele_du_fournisseur_force_est_lu_dans_modele(monkeypatch):
    monkeypatch.setenv("FOURNISSEUR", "ollama")
    monkeypatch.setenv("MODELE", "mon-modele")
    fournisseurs = llm.lister_fournisseurs()
    assert fournisseurs[0]["modele"] == "mon-modele"


def test_bascule_au_fournisseur_suivant(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    appels = []

    def faux(fournisseur, messages, json_mode):
        appels.append(fournisseur["nom"])
        if fournisseur["nom"] == "groq":
            raise RuntimeError("quota dépassé")
        return "bonjour depuis " + fournisseur["nom"]

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux)
    texte, modele = llm.appeler_llm([{"role": "user", "content": "salut"}])
    assert texte == "bonjour depuis gemini"
    assert modele == "gemini-test"
    assert appels == ["groq", "gemini"]
    assert llm.DERNIER_FOURNISSEUR == "gemini"
    assert "gemini-test" in llm.modele_qui_repond()


def test_fournisseur_force_ne_bascule_pas(monkeypatch):
    monkeypatch.setenv("FOURNISSEUR", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    appels = []

    def faux(fournisseur, messages, json_mode):
        appels.append(fournisseur["nom"])
        raise RuntimeError("panne")

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux)
    with pytest.raises(llm.ErreurLLM):
        llm.appeler_llm([{"role": "user", "content": "salut"}])
    assert appels == ["groq"]


def test_si_tout_echoue_le_message_est_clair(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")

    def faux(fournisseur, messages, json_mode):
        raise RuntimeError("panne réseau")

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux)
    with pytest.raises(llm.ErreurLLM) as erreur:
        llm.appeler_llm([{"role": "user", "content": "salut"}])
    texte = str(erreur.value)
    assert "groq" in texte.lower()
    assert "FOURNISSEUR" in texte or "Ollama" in texte


def test_json_mode_est_transmis(monkeypatch):
    vus = {}

    class Reponse:
        choices = [type("C", (), {"message": type("M", (), {"content": "{}"})()})()]

    class Completions:
        def create(self, **kwargs):
            vus.update(kwargs)
            return Reponse()

    class Client:
        chat = type("Chat", (), {"completions": Completions()})()

    monkeypatch.setattr(llm, "_appeler_un_fournisseur",
                        lambda f, m, j: (vus.update(json_mode=j) or "{}"))
    texte, _modele = llm.appeler_llm([{"role": "user", "content": "x"}], json_mode=True)
    assert vus["json_mode"] is True
    assert texte == "{}"


def test_json_mode_retente_sans_response_format_apres_validation_json(monkeypatch):
    """Le 400 « Failed to validate JSON » de Groq : second essai sans JSON mode."""
    import types
    import openai

    appels = []

    class CompletionsFactices:
        def create(self, **parametres):
            appels.append(parametres)
            if len(appels) == 1:
                raise RuntimeError("Error code: 400 - Failed to validate JSON.")
            return types.SimpleNamespace(choices=[types.SimpleNamespace(
                message=types.SimpleNamespace(content='{"methode": "uml"}'))])

    class ClientFactice:
        def __init__(self, **kwargs):
            self.chat = types.SimpleNamespace(completions=CompletionsFactices())

    monkeypatch.setattr(openai, "OpenAI", ClientFactice)
    fournisseur = {"nom": "groq", "base_url": "https://exemple.invalid/v1",
                   "cle": "test", "modele": "modele-test"}
    texte = llm._appeler_un_fournisseur(
        fournisseur, [{"role": "user", "content": "Réponds en JSON"}], True
    )
    assert texte == '{"methode": "uml"}'
    assert len(appels) == 2
    assert "response_format" in appels[0]
    assert "response_format" not in appels[1]


def test_les_nouveaux_fournisseurs_sont_optionnels(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "or")
    monkeypatch.setenv("MISTRAL_API_KEY", "mi")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "ds")
    monkeypatch.setenv("OPENAI_API_KEY", "oa")
    # Les clés seules ne suffisent pas : il faut aussi un modèle.
    assert [f["nom"] for f in llm.lister_fournisseurs()] == ["ollama"]

    for suffixe, modele in (("OPENROUTER", "openrouter/auto"),
                            ("MISTRAL", "mistral-small-latest"),
                            ("DEEPSEEK", "deepseek-chat"),
                            ("OPENAI", "gpt-4o-mini")):
        monkeypatch.setenv("MODELE_" + suffixe, modele)
    noms = [f["nom"] for f in llm.lister_fournisseurs()]
    assert noms == ["openrouter", "mistral", "deepseek", "openai", "ollama"]
    modeles = {f["nom"]: f["modele"] for f in llm.lister_fournisseurs()}
    assert modeles["deepseek"] == "deepseek-chat"


def test_ordre_complet_des_fournisseurs(monkeypatch):
    for variable in ("GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY",
                     "MISTRAL_API_KEY", "DEEPSEEK_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.setenv(variable, "cle-test")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    monkeypatch.setenv("MODELE_OPENROUTER", "openrouter/auto")
    monkeypatch.setenv("MODELE_MISTRAL", "mistral-small-latest")
    monkeypatch.setenv("MODELE_DEEPSEEK", "deepseek-chat")
    monkeypatch.setenv("MODELE_OPENAI", "gpt-4o-mini")
    noms = [f["nom"] for f in llm.lister_fournisseurs()]
    assert noms == ["groq", "gemini", "openrouter", "mistral", "deepseek",
                    "openai", "ollama"]


@pytest.mark.parametrize("nom,variable_modele", [
    ("openrouter", "MODELE_OPENROUTER"),
    ("mistral", "MODELE_MISTRAL"),
    ("deepseek", "MODELE_DEEPSEEK"),
    ("openai", "MODELE_OPENAI"),
])
def test_fournisseur_force_parmi_les_nouveaux(monkeypatch, nom, variable_modele):
    monkeypatch.setenv("FOURNISSEUR", nom)
    monkeypatch.setenv(nom.upper() + "_API_KEY", "cle-test")
    monkeypatch.setenv(variable_modele, "modele-test")
    fournisseurs = llm.lister_fournisseurs()
    assert [f["nom"] for f in fournisseurs] == [nom]
    assert fournisseurs[0]["modele"] == "modele-test"
    assert fournisseurs[0]["base_url"].startswith("https://")

def test_reponse_vide_bascule_au_fournisseur_suivant(monkeypatch):
    monkeypatch.delenv("FOURNISSEUR", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test")
    monkeypatch.setenv("GEMINI_API_KEY", "gem_test")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-2.0-flash")

    def faux_appel(fournisseur, messages, json_mode):
        if fournisseur["nom"] == "groq":
            raise RuntimeError("Réponse vide du fournisseur.")
        return "ok depuis gemini"

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux_appel)
    texte, modele = llm.appeler_llm([{"role": "user", "content": "test"}])
    assert texte == "ok depuis gemini"
    assert modele == "gemini-2.0-flash"


def test_timeout_ou_429_bascule_au_fournisseur_suivant(monkeypatch):
    monkeypatch.delenv("FOURNISSEUR", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test")
    monkeypatch.setenv("GEMINI_API_KEY", "gem_test")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-2.0-flash")

    def faux_appel(fournisseur, messages, json_mode):
        if fournisseur["nom"] == "groq":
            raise TimeoutError("429 / délai dépassé")
        return "ok apres timeout"

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux_appel)
    texte, _ = llm.appeler_llm([{"role": "user", "content": "test"}])
    assert texte == "ok apres timeout"


# ---------------------------------------------------------------------------
# Classification uniforme, cooldown en mémoire, erreurs de configuration
# ---------------------------------------------------------------------------

class _ErreurAvecStatut(RuntimeError):
    def __init__(self, message, status_code):
        super().__init__(message)
        self.status_code = status_code


def test_classer_erreur_categories_uniformes():
    assert llm._classer_erreur(llm.ErreurConfiguration("config")) == "configuration"
    assert llm._classer_erreur(_ErreurAvecStatut("rate", 429)) == "quota_429"
    assert llm._classer_erreur(RuntimeError("Quota exceeded")) == "quota_429"
    assert llm._classer_erreur(TimeoutError("délai dépassé")) == "timeout"
    assert llm._classer_erreur(RuntimeError("Request timed out")) == "timeout"
    assert llm._classer_erreur(RuntimeError("Réponse vide du fournisseur.")) == "reponse_vide"
    assert llm._classer_erreur(RuntimeError("Texte de réponse vide.")) == "reponse_vide"
    assert llm._classer_erreur(_ErreurAvecStatut("denied", 401)) == "authentification"
    assert llm._classer_erreur(_ErreurAvecStatut("forbidden", 403)) == "authentification"
    assert llm._classer_erreur(RuntimeError("panne inconnue")) == "erreur"


def test_classer_erreur_inspecte_la_cause():
    erreur_emballe = RuntimeError("enveloppe")
    erreur_emballe.__cause__ = _ErreurAvecStatut("trop de requêtes", 429)
    assert llm._classer_erreur(erreur_emballe) == "quota_429"


@pytest.mark.parametrize("choices", [
    [],
    [type("C", (), {"message": None})()],
    [type("C", (), {"message": type("M", (), {"content": "   "})()})()],
])
def test_appeler_un_fournisseur_rejette_reponses_vides(monkeypatch, choices):
    import types
    import openai

    class CompletionsFactices:
        def create(self, **parametres):
            return types.SimpleNamespace(choices=choices)

    class ClientFactice:
        def __init__(self, **kwargs):
            self.chat = types.SimpleNamespace(completions=CompletionsFactices())

    monkeypatch.setattr(openai, "OpenAI", ClientFactice)
    fournisseur = {"nom": "groq", "base_url": "https://exemple.invalid/v1",
                   "cle": "test", "modele": "modele-test"}
    with pytest.raises(RuntimeError) as exc:
        llm._appeler_un_fournisseur(fournisseur, [{"role": "user", "content": "hi"}], False)
    assert llm._classer_erreur(exc.value) == "reponse_vide"


def test_appeler_un_fournisseur_outils_rejette_reponse_vide(monkeypatch):
    import types
    import openai

    class CompletionsFactices:
        def create(self, **parametres):
            return types.SimpleNamespace(choices=[types.SimpleNamespace(
                message=types.SimpleNamespace(content="  ", tool_calls=[]))])

    class ClientFactice:
        def __init__(self, **kwargs):
            self.chat = types.SimpleNamespace(completions=CompletionsFactices())

    monkeypatch.setattr(openai, "OpenAI", ClientFactice)
    fournisseur = {"nom": "groq", "base_url": "https://exemple.invalid/v1",
                   "cle": "test", "modele": "modele-test"}
    with pytest.raises(RuntimeError) as exc:
        llm._appeler_un_fournisseur_outils(fournisseur, [{"role": "user", "content": "hi"}], [])
    assert llm._classer_erreur(exc.value) == "reponse_vide"


def test_appeler_un_fournisseur_outils_preserve_429_et_timeout(monkeypatch):
    import types
    import openai

    for erreur_simulee, categorie_attendue in (
        (_ErreurAvecStatut("rate limit", 429), "quota_429"),
        (TimeoutError("timed out"), "timeout"),
    ):
        class CompletionsFactices:
            def create(self, **parametres):
                raise erreur_simulee

        class ClientFactice:
            def __init__(self, **kwargs):
                self.chat = types.SimpleNamespace(completions=CompletionsFactices())

        monkeypatch.setattr(openai, "OpenAI", ClientFactice)
        fournisseur = {"nom": "groq", "base_url": "https://exemple.invalid/v1",
                       "cle": "test", "modele": "modele-test"}
        with pytest.raises(type(erreur_simulee)) as exc:
            llm._appeler_un_fournisseur_outils(fournisseur, [], [])
        assert llm._classer_erreur(exc.value) == categorie_attendue


def test_cooldown_apres_429_puis_reinitialiser(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    appels = []

    def faux(fournisseur, messages, json_mode):
        appels.append(fournisseur["nom"])
        if fournisseur["nom"] == "groq":
            raise _ErreurAvecStatut("rate limit", 429)
        return "ok gemini"

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux)
    assert llm.appeler_llm([{"role": "user", "content": "1"}]) == ("ok gemini", "gemini-test")
    assert appels == ["groq", "gemini"]

    # Pendant le cooldown, groq est sauté directement.
    appels.clear()
    assert llm.appeler_llm([{"role": "user", "content": "2"}]) == ("ok gemini", "gemini-test")
    assert appels == ["gemini"]

    # reinitialiser() purge le cooldown : groq est retenté.
    llm.reinitialiser()
    appels.clear()
    assert llm.appeler_llm([{"role": "user", "content": "3"}]) == ("ok gemini", "gemini-test")
    assert appels == ["groq", "gemini"]


def test_cooldown_expire_naturellement(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    horloge = {"t": 100.0}
    monkeypatch.setattr(llm.time, "monotonic", lambda: horloge["t"])
    appels = []
    groq_en_panne = {"oui": True}

    def faux(fournisseur, messages, json_mode):
        appels.append(fournisseur["nom"])
        if fournisseur["nom"] == "groq" and groq_en_panne["oui"]:
            raise TimeoutError("délai dépassé")
        return "ok " + fournisseur["nom"]

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux)
    llm.appeler_llm([{"role": "user", "content": "1"}])
    assert appels == ["groq", "gemini"]

    # Avant expiration du timeout (30s) : groq sauté.
    appels.clear()
    horloge["t"] += 10.0
    llm.appeler_llm([{"role": "user", "content": "2"}])
    assert appels == ["gemini"]

    # Après expiration : groq est retenté et répond.
    groq_en_panne["oui"] = False
    appels.clear()
    horloge["t"] += 25.0
    texte, _ = llm.appeler_llm([{"role": "user", "content": "3"}])
    assert texte == "ok groq"
    assert appels == ["groq"]


def test_reponse_vide_ne_declenche_pas_de_cooldown(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    appels = []

    def faux(fournisseur, messages, json_mode):
        appels.append(fournisseur["nom"])
        if fournisseur["nom"] == "groq":
            raise RuntimeError("Réponse vide du fournisseur.")
        return "ok gemini"

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux)
    llm.appeler_llm([{"role": "user", "content": "1"}])
    llm.appeler_llm([{"role": "user", "content": "2"}])
    assert appels == ["groq", "gemini", "groq", "gemini"]


def test_fournisseur_force_en_cooldown_ne_retente_pas(monkeypatch):
    monkeypatch.setenv("FOURNISSEUR", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "g")
    appels = []

    def faux(fournisseur, messages, json_mode):
        appels.append(fournisseur["nom"])
        raise _ErreurAvecStatut("rate limit", 429)

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux)
    with pytest.raises(llm.ErreurLLM) as premier:
        llm.appeler_llm([{"role": "user", "content": "1"}])
    assert "[quota / 429]" in str(premier.value)

    with pytest.raises(llm.ErreurLLM) as second:
        llm.appeler_llm([{"role": "user", "content": "2"}])
    assert "[cooldown]" in str(second.value)
    assert appels == ["groq"]


def test_fournisseur_force_sans_cle_ou_modele_leve_erreur_configuration(monkeypatch):
    monkeypatch.setenv("FOURNISSEUR", "groq")
    with pytest.raises(llm.ErreurConfiguration) as exc_cle:
        llm.appeler_llm([{"role": "user", "content": "x"}])
    assert "GROQ_API_KEY" in str(exc_cle.value)

    monkeypatch.setenv("FOURNISSEUR", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "gem-test")
    with pytest.raises(llm.ErreurConfiguration) as exc_modele:
        llm.appeler_llm_outils([{"role": "user", "content": "x"}], [])
    assert "MODELE_GEMINI" in str(exc_modele.value)


def test_bascule_auto_signale_configuration_incomplete(monkeypatch):
    monkeypatch.setattr(llm, "lister_fournisseurs", lambda: [
        {"nom": "groq", "base_url": llm.BASE_GROQ, "cle": "", "modele": "m",
         "variable_cle": "GROQ_API_KEY", "variable_modele": "MODELE"},
        {"nom": "gemini", "base_url": llm.BASE_GEMINI, "cle": "gem", "modele": "",
         "variable_cle": "GEMINI_API_KEY", "variable_modele": "MODELE_GEMINI"},
    ])
    with pytest.raises(llm.ErreurLLM) as exc:
        llm.appeler_llm([{"role": "user", "content": "x"}])
    message = str(exc.value)
    assert "groq [configuration]" in message
    assert "gemini [configuration]" in message


def test_appeler_llm_outils_partage_bascule_et_cooldown(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    appels = []

    def faux(fournisseur, messages, schemas):
        appels.append(fournisseur["nom"])
        if fournisseur["nom"] == "groq":
            raise _ErreurAvecStatut("rate limit", 429)
        return {"role": "assistant", "content": "ok", "tool_calls": []}

    monkeypatch.setattr(llm, "_appeler_un_fournisseur_outils", faux)
    msg, modele = llm.appeler_llm_outils([{"role": "user", "content": "1"}], [])
    assert msg["content"] == "ok"
    assert modele == "gemini-test"
    assert appels == ["groq", "gemini"]

    appels.clear()
    llm.appeler_llm_outils([{"role": "user", "content": "2"}], [])
    assert appels == ["gemini"]

