from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    posta_srbije_username_test = fields.Char(
        string="Pošta Srbije TEST Username",
        config_parameter="delivery_posta_srbije.username_test",
    )
    posta_srbije_password_test = fields.Char(
        string="Pošta Srbije TEST Password",
        config_parameter="delivery_posta_srbije.password_test",
    )
    posta_srbije_username_prod = fields.Char(
        string="Pošta Srbije PROD Username",
        config_parameter="delivery_posta_srbije.username_prod",
    )
    posta_srbije_password_prod = fields.Char(
        string="Pošta Srbije PROD Password",
        config_parameter="delivery_posta_srbije.password_prod",
    )
    posta_srbije_ext_brend = fields.Char(
        string="Pošta Srbije ExtBrend",
        config_parameter="delivery_posta_srbije.ext_brend",
        help="Brand identifier assigned by Pošta Srbije during onboarding.",
    )
    posta_srbije_ext_magacin = fields.Char(
        string="Pošta Srbije ExtMagacin",
        config_parameter="delivery_posta_srbije.ext_magacin",
        help="Warehouse identifier assigned by Pošta Srbije during onboarding.",
    )
