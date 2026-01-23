from odoo import models


class HrTimesheetSheet(models.Model):
    _inherit = "hr_timesheet.sheet"

    def _track_subtype(self, init_values):
        return False

    def _get_subscribers(self):
        return self.env["res.partner"]

    def _timesheet_subscribe_users(self):
        return
