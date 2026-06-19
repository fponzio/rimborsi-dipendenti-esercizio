from src import calculator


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
    """Richiesta con data 2026 (massimali nuovi)."""
    return richiesta(data="2026-03-10", **campi)


# ── Massimale teorico — regime 2025 (previgente) ─────────────────────────────

class TestMassimaleTeorico2025:
    def test_trasferta_italia(self):
        r = richiesta(categoria="trasferta_italia", giorni=4)
        assert calculator.massimale_teorico(r) == 185.92  # 46.48 × 4

    def test_trasferta_estero(self):
        r = richiesta(categoria="trasferta_estero", giorni=3)
        assert calculator.massimale_teorico(r) == 232.41  # 77.47 × 3

    def test_pasto(self):
        r = richiesta(categoria="pasto", giorni=5)
        assert calculator.massimale_teorico(r) == 40.0  # 8.00 × 5

    def test_chilometrico(self):
        r = richiesta(categoria="chilometrico", km=250)
        assert calculator.massimale_teorico(r) == 105.0  # 0.42 × 250

    def test_alloggio(self):
        r = richiesta(categoria="alloggio", notti=2)
        assert calculator.massimale_teorico(r) == 300.0  # 150 × 2


# ── Massimale teorico — regime 2026 ──────────────────────────────────────────

class TestMassimaleTeorico2026:
    def test_trasferta_italia(self):
        r = r2026(categoria="trasferta_italia", giorni=4)
        assert calculator.massimale_teorico(r) == 200.0  # 50.00 × 4

    def test_trasferta_estero_fino_5gg(self):
        r = r2026(categoria="trasferta_estero", giorni=5)
        assert calculator.massimale_teorico(r) == 425.0  # 5 × 85

    def test_trasferta_estero_6gg(self):
        r = r2026(categoria="trasferta_estero", giorni=6)
        # 5×85 + 1×76.50 = 425 + 76.50 = 501.50
        assert calculator.massimale_teorico(r) == 501.50

    def test_trasferta_estero_10gg(self):
        r = r2026(categoria="trasferta_estero", giorni=10)
        # 5×85 + 5×76.50 = 425 + 382.50 = 807.50
        assert calculator.massimale_teorico(r) == 807.50

    def test_trasferta_estero_12gg(self):
        r = r2026(categoria="trasferta_estero", giorni=12)
        # 5×85 + 5×76.50 + 2×68 = 425 + 382.50 + 136 = 943.50
        assert calculator.massimale_teorico(r) == 943.50

    def test_pasto(self):
        r = r2026(categoria="pasto", giorni=5)
        assert calculator.massimale_teorico(r) == 50.0  # 10.00 × 5

    def test_chilometrico(self):
        r = r2026(categoria="chilometrico", km=250)
        assert calculator.massimale_teorico(r) == 112.5  # 0.45 × 250

    def test_alloggio(self):
        r = r2026(categoria="alloggio", notti=2)
        assert calculator.massimale_teorico(r) == 340.0  # 170 × 2

    def test_lavoro_agile_pieno(self):
        r = r2026(categoria="lavoro_agile", giorni=5)
        assert calculator.massimale_teorico(r) == 17.5  # 3.50 × 5


# ── calcola() — regime 2025 ───────────────────────────────────────────────────

class TestCalcola2025:
    def test_importo_sotto_massimale_tutto_esente(self):
        r = richiesta(categoria="pasto", giorni=5, importo=35.0)
        esente, imponibile, _ = calculator.calcola(r, esente_gia_riconosciuta=0.0)
        assert esente == 35.0
        assert imponibile == 0.0

    def test_importo_sopra_massimale_eccedenza_imponibile(self):
        r = richiesta(categoria="trasferta_italia", giorni=2, importo=120.0)
        esente, imponibile, _ = calculator.calcola(r, esente_gia_riconosciuta=0.0)
        assert esente == 92.96
        assert imponibile == 27.04

    def test_plafond_incapiente_limita_la_quota_esente(self):
        r = richiesta(categoria="alloggio", notti=2, importo=300.0)
        esente, imponibile, _ = calculator.calcola(r, esente_gia_riconosciuta=1100.0)
        assert esente == 100.0
        assert imponibile == 200.0

    def test_plafond_esaurito_tutto_imponibile(self):
        r = richiesta(categoria="pasto", giorni=1, importo=8.0)
        esente, imponibile, _ = calculator.calcola(r, esente_gia_riconosciuta=1200.0)
        assert esente == 0.0
        assert imponibile == 8.0

    def test_dettaglio_del_calcolo(self):
        r = richiesta(categoria="trasferta_estero", giorni=2, importo=200.0)
        _, _, dettaglio = calculator.calcola(r, esente_gia_riconosciuta=1100.0)
        assert dettaglio == {
            "massimale_teorico": 154.94,
            "esente_teorica": 154.94,
            "capienza_plafond": 100.0,
        }


# ── calcola() — regime 2026 ───────────────────────────────────────────────────

class TestCalcola2026:
    def test_pasto_tutto_esente(self):
        r = r2026(categoria="pasto", giorni=3, importo=25.0)
        esente, imponibile, _ = calculator.calcola(r, 0.0)
        assert esente == 25.0
        assert imponibile == 0.0

    def test_plafond_2026_e_1400(self):
        r = r2026(categoria="pasto", giorni=1, importo=10.0)
        esente, imponibile, _ = calculator.calcola(r, esente_gia_riconosciuta=1400.0)
        assert esente == 0.0
        assert imponibile == 10.0

    def test_trasferta_estero_riduzione_progressiva(self):
        # 12 giorni: 5×85 + 5×76.50 + 2×68 = 943.50
        r = r2026(categoria="trasferta_estero", giorni=12, importo=1100.0)
        esente, imponibile, _ = calculator.calcola(r, 0.0)
        assert esente == 943.50
        assert imponibile == 156.50

    def test_trasferta_estero_5gg_nessuna_riduzione(self):
        r = r2026(categoria="trasferta_estero", giorni=5, importo=500.0)
        esente, imponibile, _ = calculator.calcola(r, 0.0)
        assert esente == 425.0
        assert imponibile == 75.0

    def test_lavoro_agile_limite_mensile(self):
        # 15 giorni richiesti, 0 già rimborsati → ammessi 12
        r = r2026(categoria="lavoro_agile", giorni=15, importo=52.50)
        esente, imponibile, _ = calculator.calcola(r, 0.0, agile_gia_rimborsate=0)
        assert esente == 42.0   # 3.50 × 12
        assert imponibile == 10.50

    def test_lavoro_agile_parzialmente_esaurito(self):
        # 6 richieste, 8 già rimborsate → ammesse min(6, 12-8)=4
        r = r2026(categoria="lavoro_agile", giorni=6, importo=21.0)
        esente, imponibile, _ = calculator.calcola(r, 0.0, agile_gia_rimborsate=8)
        assert esente == 14.0   # 3.50 × 4
        assert imponibile == 7.0

    def test_lavoro_agile_limite_mese_esaurito(self):
        # 12 già rimborsate → giorni_ammessi=0, tutto imponibile
        r = r2026(categoria="lavoro_agile", giorni=3, importo=10.50)
        esente, imponibile, _ = calculator.calcola(r, 0.0, agile_gia_rimborsate=12)
        assert esente == 0.0
        assert imponibile == 10.50
