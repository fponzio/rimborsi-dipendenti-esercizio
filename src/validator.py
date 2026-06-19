"""Regole di validazione delle richieste di rimborso."""

from datetime import date, timedelta

from src import rules

MAX_GIORNI_RICHIESTA = 366


def _date_coperte(richiesta):
    """Insieme delle date coperte dalla richiesta (per categorie a giornate)."""
    inizio = date.fromisoformat(richiesta["data"])
    giorni = min(richiesta.get("giorni") or 1, MAX_GIORNI_RICHIESTA)
    return {inizio + timedelta(days=i) for i in range(giorni)}


def _conflitto_agile_trasferta(richiesta, richieste_esistenti):
    """True se la richiesta viola la regola di incompatibilità agile/trasferta (Sez. 5)."""
    if not richieste_esistenti:
        return False
    if richiesta.get("data", "") < rules.DATA_DECORRENZA_2026:
        return False

    categoria = richiesta["categoria"]
    is_agile = categoria == "lavoro_agile"
    is_trasferta = categoria in ("trasferta_italia", "trasferta_estero")
    if not (is_agile or is_trasferta):
        return False

    dipendente = richiesta["dipendente"]
    date_nuova = _date_coperte(richiesta)

    for r in richieste_esistenti:
        if r["stato"] != "valida":
            continue
        if r["dipendente"] != dipendente:
            continue
        if r.get("data", "") < rules.DATA_DECORRENZA_2026:
            continue
        cat_r = r.get("categoria", "")
        if is_agile and cat_r not in ("trasferta_italia", "trasferta_estero"):
            continue
        if is_trasferta and cat_r != "lavoro_agile":
            continue
        if date_nuova & _date_coperte(r):
            return True

    return False


def valida(richiesta, richieste_esistenti=None):
    """Restituisce (True, "") se la richiesta è valida, altrimenti (False, motivazione)."""
    if not richiesta.get("dipendente"):
        return False, "dipendente mancante"

    categoria = richiesta.get("categoria")
    data_str = richiesta.get("data", "")

    # lavoro_agile non ammessa per date anteriori al 01/01/2026 (Sez. 7)
    if categoria == "lavoro_agile" and data_str < rules.DATA_DECORRENZA_2026:
        return False, "categoria non riconosciuta"

    if categoria not in rules.CATEGORIE:
        return False, "categoria non riconosciuta"

    importo = richiesta.get("importo")
    if importo is None or importo <= 0:
        return False, "importo non positivo"

    try:
        date.fromisoformat(data_str or "")
    except ValueError:
        return False, "data mancante o non valida"

    if categoria in rules.CATEGORIE_A_GIORNATE:
        giorni = richiesta.get("giorni")
        if not giorni or giorni <= 0:
            return False, "numero di giornate non valido"
        if giorni > MAX_GIORNI_RICHIESTA:
            return False, "numero di giornate non valido"

    if categoria == "chilometrico":
        km = richiesta.get("km")
        if not km or km <= 0:
            return False, "numero di chilometri non valido"

    if categoria == "alloggio":
        notti = richiesta.get("notti")
        if not notti or notti <= 0:
            return False, "numero di notti non valido"

    if _conflitto_agile_trasferta(richiesta, richieste_esistenti):
        return False, "incompatibilità lavoro agile / trasferta"

    return True, ""
