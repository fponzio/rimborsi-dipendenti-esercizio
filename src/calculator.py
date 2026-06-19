"""Calcolo della quota esente e della quota imponibile di una richiesta."""

from src import rules


def _post_2026(richiesta):
    return richiesta.get("data", "") >= rules.DATA_DECORRENZA_2026


def massimale_teorico(richiesta):
    """Massimale di esenzione applicabile alla richiesta, in base alla categoria."""
    categoria = richiesta["categoria"]
    post = _post_2026(richiesta)

    if categoria == "trasferta_estero":
        giorni = richiesta["giorni"]
        if post and giorni > 5:
            # Riduzione progressiva (Sez. 4): −10% dalla 6ª, −20% dall'11ª giornata
            g1 = min(giorni, 5)
            g2 = min(max(giorni - 5, 0), 5)
            g3 = max(giorni - 10, 0)
            return round(g1 * 85.00 + g2 * 76.50 + g3 * 68.00, 2)
        massimale = rules.MASSIMALI_GIORNALIERI["trasferta_estero"] if post else rules.MASSIMALI_GIORNALIERI_2025["trasferta_estero"]
        return round(massimale * giorni, 2)

    if categoria in ("trasferta_italia", "pasto"):
        massimale = rules.MASSIMALI_GIORNALIERI[categoria] if post else rules.MASSIMALI_GIORNALIERI_2025[categoria]
        return round(massimale * richiesta["giorni"], 2)

    if categoria == "lavoro_agile":
        giorni_ammessi = richiesta.get("_giorni_ammessi", richiesta["giorni"])
        return round(rules.MASSIMALI_GIORNALIERI["lavoro_agile"] * giorni_ammessi, 2)

    if categoria == "chilometrico":
        massimale_km = rules.MASSIMALE_KM if post else rules.MASSIMALE_KM_2025
        return round(massimale_km * richiesta["km"], 2)

    if categoria == "alloggio":
        massimale_notte = rules.MASSIMALE_NOTTE if post else rules.MASSIMALE_NOTTE_2025
        return round(massimale_notte * richiesta["notti"], 2)

    raise ValueError(f"categoria non gestita: {categoria}")


def calcola(richiesta, esente_gia_riconosciuta, agile_gia_rimborsate=0):
    """Restituisce (quota_esente, quota_imponibile, dettaglio).

    `esente_gia_riconosciuta`: quota esente già riconosciuta al dipendente nel mese.
    `agile_gia_rimborsate`: giornate lavoro_agile già rimborsate nel mese (per il
                            computo del limite di 12 gg/mese, Sez. 3).
    """
    importo = richiesta["importo"]
    plafond = rules.PLAFOND_MENSILE if _post_2026(richiesta) else rules.PLAFOND_MENSILE_2025

    r_calc = richiesta
    if richiesta["categoria"] == "lavoro_agile":
        giorni_richiesti = richiesta["giorni"]
        giorni_ammessi = min(giorni_richiesti, max(rules.MAX_GIORNI_AGILE_MENSILI - agile_gia_rimborsate, 0))
        r_calc = dict(richiesta, _giorni_ammessi=giorni_ammessi)

    teorico = massimale_teorico(r_calc)
    esente_teorica = min(importo, teorico)
    capienza = max(plafond - esente_gia_riconosciuta, 0.0)
    esente = round(min(esente_teorica, capienza), 2)
    imponibile = round(importo - esente, 2)
    dettaglio = {
        "massimale_teorico": teorico,
        "esente_teorica": round(esente_teorica, 2),
        "capienza_plafond": round(capienza, 2),
    }
    return esente, imponibile, dettaglio
