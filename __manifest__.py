{
    "name": "Pošta Srbije Shipping",
    "version": "19.0.1.0.0",
    "summary": "Pošta Srbije (Serbian Post) shipping carrier for Odoo",
    "description": """
Pošta Srbije WSP API integration for Odoo delivery carriers.

Connects to the official Pošta Srbije WSP REST API to provide real-time
shipping rate quotations based on parcel weight. Works for any business
with a Pošta Srbije B2B account.

Features:
  * delivery.carrier provider 'posta_srbije'
  * Real-time postage quotation via transaction Id=11 (PostarinaPosiljke)
  * Configurable credentials, ExtBrend, ExtMagacin, and service type
  * Separate test / production credentials, switched via the carrier's
    existing 'prod_environment' flag

Prerequisite:
  * Products must have a non-zero 'weight' field. The WSP API cannot
    quote a zero-gram shipment, so rate_shipment returns an error
    rather than guessing a default weight.

Roadmap:
  * Phase 2: Id=73 B2B manifest creation + label download
  * Phase 3: Id=63/64 tracking sync
""",
    "category": "Inventory/Delivery",
    "author": "Adria Mart",
    "website": "https://github.com/AdriaMartHQ/delivery_posta_srbije",
    "license": "LGPL-3",
    "depends": ["delivery", "stock"],
    "data": [
        "views/res_config_settings_views.xml",
        "views/delivery_carrier_views.xml",
    ],
    "installable": True,
    "application": False,
}
