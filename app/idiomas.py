"""Routes supported by the bundled Whisper, Argos and Kokoro models."""

SOURCES = {
    "es": "Español",
    "en": "Inglés",
    "auto": "Detectar idioma",
    "fr": "Francés",
    "pt": "Portugués",
    "it": "Italiano",
    "de": "Alemán",
}


def route(code):
    src, _, target = code.partition("-")
    if src not in SOURCES or (target and target != "en" and code != "en-es"):
        raise ValueError("Combinación de idiomas no disponible.")
    return (None if src == "auto" else src), target


def targets(src):
    return {"en": "es"}.get(src, "en")


def voice_for(code, voice):
    _, target = route(code)
    if target == "en":
        return voice if voice in ("af_heart", "am_michael") else "af_heart"
    return voice if voice in ("ef_dora", "em_alex", "em_santa") else "ef_dora"
