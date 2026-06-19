import pytest

from src import storage
from src.app import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "PERCORSO_DATI", tmp_path / "richieste.json")
    app.config["TESTING"] = True
    return app.test_client()


def nuova_richiesta_pasto(client, **campi):
    dati = {
        "dipendente": "Maria Rossi",
        "data": "2025-10-06",
        "categoria": "pasto",
        "importo": "24.00",
        "giorni": "3",
    }
    dati.update(campi)
    return client.post("/nuova", data=dati)


def test_home_reindirizza_a_elenco(client):
    risposta = client.get("/")
    assert risposta.status_code == 302
    assert "/richieste" in risposta.headers["Location"]


def test_pagine_principali_raggiungibili(client):
    for percorso in ("/richieste", "/nuova", "/riepilogo", "/normativa"):
        assert client.get(percorso).status_code == 200


def test_registrazione_richiesta_valida(client):
    risposta = nuova_richiesta_pasto(client)
    assert risposta.status_code == 200
    assert "registrata" in risposta.get_data(as_text=True)

    richieste = storage.carica()
    assert len(richieste) == 1
    assert richieste[0]["stato"] == "valida"
    assert richieste[0]["quota_esente"] == 24.0
    assert richieste[0]["quota_imponibile"] == 0.0


def test_registrazione_richiesta_respinta(client):
    risposta = nuova_richiesta_pasto(client, importo="-10")
    assert "respinta" in risposta.get_data(as_text=True)
    assert "importo non positivo" in risposta.get_data(as_text=True)

    richieste = storage.carica()
    assert richieste[0]["stato"] == "respinta"
    assert richieste[0]["quota_esente"] == 0.0


def test_eccedenza_oltre_massimale_diventa_imponibile(client):
    nuova_richiesta_pasto(client, importo="30.00", giorni="3")
    richieste = storage.carica()
    assert richieste[0]["quota_esente"] == 24.0
    assert richieste[0]["quota_imponibile"] == 6.0


def test_plafond_mensile_condiviso_tra_richieste(client):
    nuova_richiesta_pasto(
        client, categoria="alloggio", notti="8", importo="1150.00", giorni=""
    )
    nuova_richiesta_pasto(client, importo="80.00", giorni="10")
    richieste = storage.carica()
    assert richieste[0]["quota_esente"] == 1150.0
    # Capienza residua 2025: 1200 - 1150 = 50
    assert richieste[1]["quota_esente"] == 50.0
    assert richieste[1]["quota_imponibile"] == 30.0


def test_elenco_filtra_per_dipendente(client):
    nuova_richiesta_pasto(client, dipendente="Maria Rossi")
    nuova_richiesta_pasto(client, dipendente="Luca Bianchi")
    testo = client.get("/richieste?dipendente=Luca+Bianchi").get_data(as_text=True)
    assert "Luca Bianchi" in testo
    assert "Maria Rossi" not in testo.split("</thead>")[1].split("Clicca")[0]


def test_riepilogo_mostra_totali(client):
    nuova_richiesta_pasto(client)
    nuova_richiesta_pasto(client, importo="16.00", giorni="2")
    testo = client.get("/riepilogo").get_data(as_text=True)
    assert "Maria Rossi" in testo
    assert "40.00" in testo


def test_normativa_mostra_massimali_2026(client):
    testo = client.get("/normativa").get_data(as_text=True)
    assert "50.00" in testo   # trasferta italia
    assert "85.00" in testo   # trasferta estero
    assert "1400.00" in testo  # plafond


def test_normativa_mostra_massimali_previgenti_2025(client):
    testo = client.get("/normativa").get_data(as_text=True)
    assert "46.48" in testo   # trasferta italia 2025
    assert "77.47" in testo   # trasferta estero 2025
    assert "1200.00" in testo  # plafond 2025


# ── Nuovi test 2026 ───────────────────────────────────────────────────────────

def test_lavoro_agile_2026_registrato_correttamente(client):
    dati = {
        "dipendente": "Marco Neri",
        "data": "2026-04-01",
        "categoria": "lavoro_agile",
        "importo": "17.50",
        "giorni": "5",
    }
    risposta = client.post("/nuova", data=dati)
    assert "registrata" in risposta.get_data(as_text=True)
    richieste = storage.carica()
    assert richieste[0]["stato"] == "valida"
    assert richieste[0]["quota_esente"] == 17.50  # 3.50 × 5


def test_lavoro_agile_respinto_nel_2025(client):
    dati = {
        "dipendente": "Marco Neri",
        "data": "2025-11-01",
        "categoria": "lavoro_agile",
        "importo": "10.50",
        "giorni": "3",
    }
    risposta = client.post("/nuova", data=dati)
    assert "respinta" in risposta.get_data(as_text=True)
    richieste = storage.carica()
    assert richieste[0]["stato"] == "respinta"
    assert richieste[0]["motivazione"] == "categoria non riconosciuta"


def test_incompatibilita_agile_trasferta_via_app(client):
    # Prima registra una trasferta nel 2026
    client.post("/nuova", data={
        "dipendente": "Anna Verdi",
        "data": "2026-05-05",
        "categoria": "trasferta_italia",
        "importo": "150.00",
        "giorni": "3",
    })
    # Poi tenta di registrare agile su una giornata sovrapposta
    risposta = client.post("/nuova", data={
        "dipendente": "Anna Verdi",
        "data": "2026-05-07",
        "categoria": "lavoro_agile",
        "importo": "3.50",
        "giorni": "1",
    })
    richieste = storage.carica()
    assert richieste[1]["stato"] == "respinta"
    assert richieste[1]["motivazione"] == "incompatibilità lavoro agile / trasferta"


def test_trasferta_estero_2026_riduzione_progressiva(client):
    dati = {
        "dipendente": "Sara Blu",
        "data": "2026-06-01",
        "categoria": "trasferta_estero",
        "importo": "1100.00",
        "giorni": "12",
    }
    client.post("/nuova", data=dati)
    richieste = storage.carica()
    # 5×85 + 5×76.50 + 2×68 = 943.50
    assert richieste[0]["quota_esente"] == 943.50
    assert richieste[0]["quota_imponibile"] == 156.50


def test_plafond_2026_e_1400(client):
    # alloggio 8 notti: massimale 8×170=1360 → esente=1360, capienza residua=40
    client.post("/nuova", data={
        "dipendente": "Leo Gialli",
        "data": "2026-07-01",
        "categoria": "alloggio",
        "importo": "1360.00",
        "notti": "8",
    })
    # pasto 4 gg: massimale 4×10=40, importo=60 → esente limitato a capienza=40
    client.post("/nuova", data={
        "dipendente": "Leo Gialli",
        "data": "2026-07-10",
        "categoria": "pasto",
        "importo": "60.00",
        "giorni": "4",
    })
    richieste = storage.carica()
    assert richieste[0]["quota_esente"] == 1360.0
    assert richieste[1]["quota_esente"] == 40.0
    assert richieste[1]["quota_imponibile"] == 20.0
