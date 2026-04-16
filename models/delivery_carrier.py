import logging

from odoo import _, fields, models

from .posta_client import PostaClient, PostaClientError

_logger = logging.getLogger(__name__)

# IdRukovanje = 58 matches the PostarinaPosiljke sample in the official docs.
# Used as a safe default for new carrier records; real value should be set
# per business agreement with Pošta Srbije.
DEFAULT_ID_RUKOVANJE = 58


class DeliveryCarrier(models.Model):
    _inherit = "delivery.carrier"

    delivery_type = fields.Selection(
        selection_add=[("posta_srbije", "Pošta Srbije")],
        ondelete={"posta_srbije": "set default"},
    )

    posta_srbije_id_rukovanje = fields.Integer(
        string="Pošta Srbije Service Code (IdRukovanje)",
        default=DEFAULT_ID_RUKOVANJE,
        help="Numeric service type code used in WSP transactions Id=9 and "
             "Id=11 (field IdRukovanje). Value depends on the business "
             "agreement with Pošta Srbije. 58 is a safe default matching "
             "the official documentation samples.",
    )

    # -------------------------------------------------------------------
    # Credential resolution — credentials live in ir.config_parameter
    # and are selected by the carrier's prod_environment flag.
    # -------------------------------------------------------------------

    def _posta_srbije_get_client(self):
        """Instantiate a PostaClient for this carrier record.

        Reads credentials from ir.config_parameter. Raises UserError-style
        failure via PostaClientError if credentials are missing, so the
        caller (rate_shipment) can surface it as a user-facing error.
        """
        self.ensure_one()
        icp = self.env["ir.config_parameter"].sudo()
        env_suffix = "prod" if self.prod_environment else "test"
        username = icp.get_param(f"delivery_posta_srbije.username_{env_suffix}")
        password = icp.get_param(f"delivery_posta_srbije.password_{env_suffix}")
        if not username or not password:
            raise PostaClientError(
                _("Pošta Srbije %s credentials are not configured. "
                  "Set them under Settings → Inventory → Shipping → Pošta Srbije.",
                  env_suffix.upper())
            )
        ext_brend = icp.get_param("delivery_posta_srbije.ext_brend") or None
        ext_magacin = icp.get_param("delivery_posta_srbije.ext_magacin") or None
        return PostaClient(
            username=username,
            password=password,
            environment=env_suffix,
            ext_brend=ext_brend,
            ext_magacin=ext_magacin,
        )

    # -------------------------------------------------------------------
    # Rate shipment (Id=11)
    # -------------------------------------------------------------------

    def posta_srbije_rate_shipment(self, order):
        """Return a rate-shipment dict for the given sale.order.

        Always returns the docs-standard dict even on failure — the base
        class's rate_shipment() dispatcher does not handle exceptions.
        """
        self.ensure_one()

        # For phase 1 we only quote domestic (Serbia) orders. International
        # shipments need country-code mapping we haven't collected yet.
        ship_partner = order.partner_shipping_id
        country_code = (ship_partner.country_id.code or "").upper()
        if country_code and country_code != "RS":
            return {
                "success": False,
                "price": 0.0,
                "error_message": _(
                    "Pošta Srbije international shipping is not yet supported "
                    "(destination country: %s). Phase 1 of the integration "
                    "only handles domestic Serbia.",
                    country_code,
                ),
                "warning_message": False,
            }

        # Weight: Odoo stores shipping_weight in the company's weight uom
        # (typically kg). The WSP API expects grams.
        weight_kg = order.shipping_weight or order._get_estimated_weight() or 0.0
        masa_g = int(round(weight_kg * 1000))
        if masa_g <= 0:
            return {
                "success": False,
                "price": 0.0,
                "error_message": _(
                    "Cannot quote Pošta Srbije shipping: order weight is zero. "
                    "Set product weights or use the 'Total Order Weight' "
                    "override on the shipping wizard."
                ),
                "warning_message": False,
            }

        try:
            client = self._posta_srbije_get_client()
            out = client.postarina_posiljke(
                masa_g=masa_g,
                id_rukovanje=self.posta_srbije_id_rukovanje or DEFAULT_ID_RUKOVANJE,
                id_zemlja="0",  # domestic
            )
        except PostaClientError as e:
            _logger.warning("Pošta Srbije rate quote failed: %s", e)
            if self.debug_logging:
                self.log_xml(str(e), "posta_srbije_rate_shipment")
            return {
                "success": False,
                "price": 0.0,
                "error_message": _("Pošta Srbije quote failed: %s", e),
                "warning_message": False,
            }

        if self.debug_logging:
            self.log_xml(str(out), "posta_srbije_rate_shipment")

        # Iznos is in para (RSD × 100).
        iznos_para = out.get("Iznos") or 0
        price_rsd = float(iznos_para) / 100.0

        # "Napomene" may carry volume-discount tips and other notes — we
        # show them as a non-blocking warning so the business is aware.
        napomene = out.get("Napomene") or []
        warning = "\n".join(n for n in napomene if n) or False

        return {
            "success": True,
            "price": price_rsd,
            "error_message": False,
            "warning_message": warning,
        }
