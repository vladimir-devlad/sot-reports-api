import re
import unicodedata


def remove_accents(text: str) -> str:
    """Elimina tildes y caracteres especiales"""
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def clean_razon_social(name: str) -> list[str]:
    """
    Limpia el nombre de razon social y retorna lista de palabras.
    Elimina sufijos legales: sac, sa, eirl y sus variantes con puntos.
    """
    text = name.lower()
    text = remove_accents(text)

    # Eliminar sufijos legales
    sufijos = [
        r"\bs\.a\.c\b",
        r"\bsac\b",
        r"\bs\.a\b",
        r"\bsa\b",
        r"\be\.i\.r\.l\b",
        r"\beirl\b",
    ]
    for sufijo in sufijos:
        text = re.sub(sufijo, "", text)

    # Eliminar caracteres especiales
    text = re.sub(r"[^a-z\s]", "", text)

    # Limpiar espacios extras y separar palabras
    words = [w for w in text.split() if w]

    return words


def generate_username_razon_social(name: str, existing_usernames: list[str]) -> str:
    """
    Genera username corporativo con formato claro.xxx
    Reglas:
    - 1 palabra  → primeras 6 letras
    - 2 palabras → 3 + 3
    - 3+ palabras → 3 + 3 + 3 (solo primeras 3 palabras)
    Si existe → intenta con 4ta palabra
    Si sigue existiendo → agrega sufijos a, b, c...
    """
    words = clean_razon_social(name)

    if not words:
        base = name[:6].lower()
    elif len(words) == 1:
        base = words[0][:6]
    elif len(words) == 2:
        base = words[0][:3] + words[1][:3]
    else:
        base = words[0][:3] + words[1][:3] + words[2][:3]

    username = f"claro.{base}"

    # Verificar unicidad
    if username not in existing_usernames:
        return username

    # Intentar con 4ta palabra si existe
    if len(words) >= 4:
        username = f"claro.{base}{words[3][:3]}"
        if username not in existing_usernames:
            return username

    # Agregar sufijos a, b, c...
    for suffix in "abcdefghijklmnopqrstuvwxyz":
        username = f"claro.{base}{suffix}"
        if username not in existing_usernames:
            return username

    # Fallback con timestamp
    from datetime import datetime

    timestamp = int(datetime.now().timestamp())
    return f"claro.{base}{timestamp}"


def generate_username_user(
    name: str, last_name: str, existing_usernames: list[str]
) -> str:
    """
    Genera username para users internos con formato name.last_name
    Si existe agrega numero al final: name.last_name2, name.last_name3...
    """
    name_clean = remove_accents(name.lower().strip().replace(" ", ""))
    last_name_clean = remove_accents(last_name.lower().strip().replace(" ", ""))

    username = f"{name_clean}.{last_name_clean}"

    if username not in existing_usernames:
        return username

    # Agregar numero al final
    counter = 2
    while True:
        username_numbered = f"{username}{counter}"
        if username_numbered not in existing_usernames:
            return username_numbered
        counter += 1
