"""Pure-Python client for the Pošta Srbije WSP REST API.

No Odoo dependencies — this module is importable from tests and scripts
outside of Odoo.

Key API quirks:
  * auth goes in the body via StrKlijent, not via HTTP headers
  * StrKlijent and StrIn are stringified JSON nested inside the outer JSON
  * the top-level field is misspelled 'IdVrstaTranskacije' — do not "fix"
  * money is in para (RSD * 100), mass in grams
  * Rezultat == 0 means success; anything else is an error
"""

import json
import logging
import urllib.error
import urllib.request
import uuid

_logger = logging.getLogger(__name__)

ENDPOINTS = {
    "test": "http://212.62.32.201/WspWebApi/transakcija",
    "prod": "https://api.posta.rs/transakcija",
}

# Transaction ids we speak — kept as module constants so callers never
# pass raw integers and mistype them.
ID_PROVERA_DOSTUPNOSTI = 9
ID_POSTARINA_POSILJKE = 11
ID_B2B_MANIFEST = 73
ID_POJEDINACNO_PRACENJE = 63
ID_GRUPNO_PRACENJE = 64

DEFAULT_TIMEOUT = 30


class PostaClientError(Exception):
    """Raised when the WSP API returns a non-zero Rezultat or the HTTP call fails."""

    def __init__(self, message, rezultat=None, raw=None):
        super().__init__(message)
        self.rezultat = rezultat
        self.raw = raw


class PostaClient:
    """Minimal REST client for the WSP /transakcija endpoint.

    Usage:
        client = PostaClient(
            username="b2b@example.rs",
            password="...",
            environment="test",
        )
        out = client.postarina_posiljke(masa_g=1000, id_rukovanje=58)
        price_rsd = out["Iznos"] / 100
    """

    def __init__(
        self,
        username,
        password,
        environment="test",
        ext_brend=None,
        ext_magacin=None,
        timeout=DEFAULT_TIMEOUT,
    ):
        if environment not in ENDPOINTS:
            raise ValueError(f"environment must be one of {list(ENDPOINTS)}")
        if not username or not password:
            raise ValueError("username and password are required")
        self.username = username
        self.password = password
        self.environment = environment
        self.endpoint = ENDPOINTS[environment]
        self.ext_brend = ext_brend
        self.ext_magacin = ext_magacin
        self.timeout = timeout

    # ---- envelope -------------------------------------------------------

    def _build_str_klijent(self):
        payload = {
            "Username": self.username,
            "Password": self.password,
            "Jezik": "LAT",
            "IdTipUredjaja": 1,
            "NazivUredjaja": "odoo-posta-srbije",
            "ModelUredjaja": "python",
            "VerzijaOS": "linux",
            "VerzijaAplikacije": "1.0.0",
            "IPAdresa": "0.0.0.0",
            "Geolokacija": None,
            "Referenca": "1",
        }
        if self.ext_brend:
            payload["ExtBrend"] = self.ext_brend
        if self.ext_magacin:
            payload["ExtMagacin"] = self.ext_magacin
        return json.dumps(payload, ensure_ascii=False)

    def _call(self, id_vrsta, str_in_obj):
        body = {
            "StrKlijent": self._build_str_klijent(),
            "Servis": 101,
            "IdVrstaTranskacije": id_vrsta,  # sic — docs typo, server-enforced
            "TipSerijalizacije": 2,
            "IdTransakcija": str(uuid.uuid4()),
            "StrIn": json.dumps(str_in_obj, ensure_ascii=False),
        }
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            self.endpoint,
            data=payload,
            method="POST",
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "Accept": "application/json",
                "User-Agent": "odoo-posta-srbije/1.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", errors="replace")
            raise PostaClientError(
                f"HTTP {e.code} from WSP: {raw[:400]}", raw=raw
            ) from e
        except urllib.error.URLError as e:
            raise PostaClientError(f"network error: {e.reason}") from e

        try:
            envelope = json.loads(raw)
        except ValueError as e:
            raise PostaClientError(
                f"non-JSON response from WSP: {raw[:400]}", raw=raw
            ) from e

        rezultat = envelope.get("Rezultat")
        if rezultat != 0:
            msg = self._extract_error(envelope)
            raise PostaClientError(
                f"WSP Rezultat={rezultat}: {msg}",
                rezultat=rezultat,
                raw=envelope,
            )

        str_out = envelope.get("StrOut") or "{}"
        try:
            return json.loads(str_out)
        except ValueError as e:
            raise PostaClientError(
                f"StrOut is not JSON: {str_out[:400]}", raw=envelope
            ) from e

    @staticmethod
    def _extract_error(envelope):
        str_rezultat = envelope.get("StrRezultat") or "{}"
        try:
            info = json.loads(str_rezultat)
        except ValueError:
            return str_rezultat
        return (
            info.get("PorukaKorisnik")
            or info.get("Poruka")
            or info.get("Info")
            or "unknown WSP error"
        )

    # ---- transaction methods -------------------------------------------

    def postarina_posiljke(
        self,
        masa_g,
        id_rukovanje,
        id_zemlja="0",
        vrednost_para=0,
        otkupnina_para=0,
        vrsta_otkupnog_dokumenta="",
        posebne_usluge="",
        id_pebox_tip="0",
    ):
        """Id=11  Poštarina pošiljke  — returns the parsed StrOut dict.

        All numeric inputs are converted to the strings the API expects.
        `Iznos` in the result is in para (divide by 100 for RSD).
        """
        if masa_g <= 0:
            raise ValueError("masa_g must be > 0 grams")
        str_in = {
            "IdRukovanje": str(int(id_rukovanje)),
            "IdZemlja": str(id_zemlja),
            "Masa": str(int(masa_g)),
            "Vrednost": str(int(vrednost_para)),
            "Otkupnina": str(int(otkupnina_para)),
            "VrstaOtkupnogDokumenta": vrsta_otkupnog_dokumenta or "",
            "PosebneUsluge": posebne_usluge or "",
            "IdPeBoxTip": str(id_pebox_tip),
        }
        _logger.debug("WSP Id=11 request: %s", str_in)
        out = self._call(ID_POSTARINA_POSILJKE, str_in)
        _logger.debug("WSP Id=11 response: %s", out)
        return out

    def provera_dostupnosti_usluge(self, id_rukovanje, adresa, tip_adrese="2", datum=""):
        """Id=9  Provera dostupnosti usluge — service availability / address check.

        `adresa` is a dict with at least Naselje, Ulica, Broj, Posta.
        """
        str_in = {
            "TipAdrese": str(tip_adrese),
            "IdRukovanje": str(int(id_rukovanje)),
            "Adresa": adresa,
            "Datum": datum or "",
        }
        return self._call(ID_PROVERA_DOSTUPNOSTI, str_in)
