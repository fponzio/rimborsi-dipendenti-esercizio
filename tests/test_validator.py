from src import validator


def richiesta(**campi):
    base = {
        "dipendente": "Maria Rossi",
        "data": "2025-10-06",
        "categoria": "pasto",
        "importo": 10.0,
        "giorni": 1,
        "km": None,
        "notti": None,
    }
    base.update(campi)
    return base


def r2026(**campi):
    base = {"data": "2026-03-10"}
    base.update(campi)
    return richiesta(**base)


# ── Validazioni base (invariate) ──────────────────────────────────────────────

def test_richiesta_valida():
    assert validator.valida(richiesta()) == (True, "")


def test_dipendente_mancante():
    ok, motivazione = validator.valida(richiesta(dipendente=""))
    assert not ok
    assert motivazione == "dipendente mancante"


def test_categoria_non_riconosciuta():
    ok, motivazione = validator.valida(richiesta(categoria="parcheggio"))
    assert not ok
    assert motivazione == "categoria non riconosciuta"


def test_importo_zero():
    ok, motivazione = validator.valida(richiesta(importo=0))
    assert not ok
    assert motivazione == "importo non positivo"


def test_importo_negativo():
    ok, motivazione = validator.valida(richiesta(importo=-5.0))
    assert not ok
    assert motivazione == "importo non positivo"


def test_importo_mancante():
    ok, motivazione = validator.valida(richiesta(importo=None))
    assert not ok
    assert motivazione == "importo non positivo"


def test_data_mancante():
    ok, motivazione = validator.valida(richiesta(data=""))
    assert not ok
    assert motivazione == "data mancante o non valida"


def test_data_non_valida():
    ok, motivazione = validator.valida(richiesta(data="06/10/2025"))
    assert not ok
    assert motivazione == "data mancante o non valida"


def test_giornate_mancanti_per_trasferta():
    ok, motivazione = validator.valida(
        richiesta(categoria="trasferta_italia", giorni=None)
    )
    assert not ok
    assert motivazione == "numero di giornate non valido"


def test_giornate_zero_per_pasto():
    ok, motivazione = validator.valida(richiesta(categoria="pasto", giorni=0))
    assert not ok
    assert motivazione == "numero di giornate non valido"


def test_chilometri_non_validi():
    ok, motivazione = validator.valida(
        richiesta(categoria="chilometrico", km=0)
    )
    assert not ok
    assert motivazione == "numero di chilometri non valido"


def test_notti_non_valide():
    ok, motivazione = validator.valida(
        richiesta(categoria="alloggio", notti=None)
    )
    assert not ok
    assert motivazione == "numero di notti non valido"


def test_chilometrico_valido():
    assert validator.valida(
        richiesta(categoria="chilometrico", km=120, giorni=None)
    ) == (True, "")


def test_alloggio_valido():
    assert validator.valida(
        richiesta(categoria="alloggio", notti=3, giorni=None)
    ) == (True, "")


# ── lavoro_agile ──────────────────────────────────────────────────────────────

def test_lavoro_agile_valido_nel_2026():
    assert validator.valida(r2026(categoria="lavoro_agile", giorni=5)) == (True, "")


def test_lavoro_agile_rifiutato_nel_2025():
    ok, motivazione = validator.valida(richiesta(categoria="lavoro_agile", giorni=3))
    assert not ok
    assert motivazione == "categoria non riconosciuta"


def test_lavoro_agile_rifiutato_in_data_limite_2025():
    ok, motivazione = validator.valida(
        richiesta(data="2025-12-31", categoria="lavoro_agile", giorni=1)
    )
    assert not ok
    assert motivazione == "categoria non riconosciuta"


# ── Sicurezza: DoS via giorni eccessivi ───────────────────────────────────────

def test_giorni_eccessivi_respinti():
    ok, motivazione = validator.valida(r2026(categoria="trasferta_italia", giorni=400))
    assert not ok
    assert motivazione == "numero di giornate non valido"


def test_giorni_al_limite_accettati():
    assert validator.valida(r2026(categoria="trasferta_italia", giorni=366)) == (True, "")


# ── Incompatibilità lavoro agile / trasferta (Sez. 5) ────────────────────────

def _trasferta_valida(dipendente="Mario Bianchi", data="2026-03-02", giorni=5):
    return {
        "id": 1,
        "dipendente": dipendente,
        "data": data,
        "categoria": "trasferta_italia",
        "importo": 200.0,
        "giorni": giorni,
        "km": None,
        "notti": None,
        "stato": "valida",
        "quota_esente": 200.0,
        "quota_imponibile": 0.0,
    }


def _agile_valida(dipendente="Mario Bianchi", data="2026-03-10", giorni=3):
    return {
        "id": 2,
        "dipendente": dipendente,
        "data": data,
        "categoria": "lavoro_agile",
        "importo": 10.50,
        "giorni": giorni,
        "km": None,
        "notti": None,
        "stato": "valida",
        "quota_esente": 10.50,
        "quota_imponibile": 0.0,
    }


def test_agile_respinta_se_trasferta_stessa_giornata():
    # Trasferta 02/03→06/03 (5gg), richiesta agile dal 06/03 (1 giorno: overlap su 06/03)
    esistenti = [_trasferta_valida(data="2026-03-02", giorni=5)]
    nuova = r2026(
        dipendente="Mario Bianchi",
        data="2026-03-06",
        categoria="lavoro_agile",
        giorni=1,
    )
    ok, motivazione = validator.valida(nuova, richieste_esistenti=esistenti)
    assert not ok
    assert motivazione == "incompatibilità lavoro agile / trasferta"


def test_trasferta_respinta_se_agile_stessa_giornata():
    # Agile 10/03 (3gg: 10,11,12), trasferta dal 12/03 (overlap su 12/03)
    esistenti = [_agile_valida(data="2026-03-10", giorni=3)]
    nuova = r2026(
        dipendente="Mario Bianchi",
        data="2026-03-12",
        categoria="trasferta_italia",
        giorni=2,
    )
    ok, motivazione = validator.valida(nuova, richieste_esistenti=esistenti)
    assert not ok
    assert motivazione == "incompatibilità lavoro agile / trasferta"


def test_agile_accettata_senza_overlap():
    # Trasferta 02/03→06/03, agile dal 07/03: nessun overlap
    esistenti = [_trasferta_valida(data="2026-03-02", giorni=5)]
    nuova = r2026(
        dipendente="Mario Bianchi",
        data="2026-03-07",
        categoria="lavoro_agile",
        giorni=3,
    )
    ok, _ = validator.valida(nuova, richieste_esistenti=esistenti)
    assert ok


def test_incompatibilita_non_si_applica_a_diverso_dipendente():
    # Trasferta di Mario non blocca la richiesta agile di Maria
    esistenti = [_trasferta_valida(dipendente="Mario Bianchi", data="2026-03-02", giorni=5)]
    nuova = r2026(
        dipendente="Maria Rossi",
        data="2026-03-04",
        categoria="lavoro_agile",
        giorni=1,
    )
    ok, _ = validator.valida(nuova, richieste_esistenti=esistenti)
    assert ok


def test_richiesta_respinta_non_causa_incompatibilita():
    # Una trasferta respinta non blocca la richiesta agile
    trasferta_respinta = _trasferta_valida(data="2026-03-02", giorni=5)
    trasferta_respinta["stato"] = "respinta"
    nuova = r2026(
        dipendente="Mario Bianchi",
        data="2026-03-04",
        categoria="lavoro_agile",
        giorni=1,
    )
    ok, _ = validator.valida(nuova, richieste_esistenti=[trasferta_respinta])
    assert ok


def test_incompatibilita_non_si_applica_al_2025():
    # Trasferta con data 2025: l'incompatibilità non è attiva
    trasferta_2025 = _trasferta_valida(data="2025-03-02", giorni=5)
    nuova = richiesta(
        dipendente="Mario Bianchi",
        data="2025-03-04",
        categoria="pasto",  # non agile (non ammessa nel 2025)
        giorni=1,
    )
    ok, _ = validator.valida(nuova, richieste_esistenti=[trasferta_2025])
    assert ok


def test_valida_senza_richieste_esistenti():
    # Chiamata senza richieste_esistenti: nessun errore
    assert validator.valida(r2026(categoria="lavoro_agile", giorni=3)) == (True, "")
