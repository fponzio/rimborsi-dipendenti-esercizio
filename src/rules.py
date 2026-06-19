"""Parametri normativi per il calcolo dei rimborsi spese.

Fonte 2026: Circolare MEF n. 18/2026 (decorrenza 01/01/2026).
Fonte 2025: Circolare MEF n. 41/2024 (massimali previgenti, usati per
            richieste con data di sostenimento fino al 31/12/2025).
"""

DATA_DECORRENZA_2026 = "2026-01-01"

# ── Massimali 2026 ────────────────────────────────────────────────────────────

MASSIMALI_GIORNALIERI = {
    "trasferta_italia": 50.00,
    "trasferta_estero": 85.00,
    "pasto": 10.00,
    "lavoro_agile": 3.50,
}

MASSIMALE_KM = 0.45
MASSIMALE_NOTTE = 170.00
PLAFOND_MENSILE = 1400.00
MAX_GIORNI_AGILE_MENSILI = 12

# ── Massimali 2025 previgenti (Circ. MEF 41/2024) ────────────────────────────

MASSIMALI_GIORNALIERI_2025 = {
    "trasferta_italia": 46.48,
    "trasferta_estero": 77.47,
    "pasto": 8.00,
}

MASSIMALE_KM_2025 = 0.42
MASSIMALE_NOTTE_2025 = 150.00
PLAFOND_MENSILE_2025 = 1200.00

# ── Categorie ─────────────────────────────────────────────────────────────────

CATEGORIE = {
    "trasferta_italia": "Trasferta in Italia",
    "trasferta_estero": "Trasferta all'estero",
    "pasto": "Rimborso pasto",
    "chilometrico": "Rimborso chilometrico",
    "alloggio": "Rimborso alloggio",
    "lavoro_agile": "Indennità lavoro agile (home office)",
}

CATEGORIE_A_GIORNATE = ("trasferta_italia", "trasferta_estero", "pasto", "lavoro_agile")

RIFERIMENTO_NORMATIVO = "Circolare MEF n. 18/2026"
