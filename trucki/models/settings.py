from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    trucki_price_by_route_only = fields.Boolean(string='Price Contracts By Route Only',
                                                config_parameter='trucki.price_by_route_only')
    trucki_require_pod_for_invoice = fields.Boolean(string='Require POD Before Invoicing',
                                                    config_parameter='trucki.require_pod_for_invoice')
    trucki_demurrage_free_hours = fields.Float(string='Demurrage Free Hours', default=4.0,
                                               config_parameter='trucki.demurrage_free_hours')
    trucki_demurrage_rate = fields.Float(string='Demurrage Rate / Hour',
                                         config_parameter='trucki.demurrage_rate_per_hour')
    trucki_default_fuel_price = fields.Float(string='Default Fuel Price / Liter',
                                             config_parameter='trucki.default_fuel_price_per_liter')
    trucki_document_expiry_alert_days = fields.Integer(string='Document Expiry Alert (days)', default=30,
                                                       config_parameter='trucki.document_expiry_alert_days')
    trucki_pm_alert_km = fields.Integer(string='Service Alert Threshold (KM)', default=500,
                                        config_parameter='trucki.pm_alert_km_threshold')
