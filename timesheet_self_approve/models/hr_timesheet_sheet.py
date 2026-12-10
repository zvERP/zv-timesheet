from odoo import models


class HrTimesheetSheet(models.Model):
    _inherit = "hr_timesheet.sheet"

    def _get_possible_reviewers(self):
        self.ensure_one()
        reviewers = super()._get_possible_reviewers()
        if self.user_id:
            reviewers |= self.user_id
        return reviewers

    def action_timesheet_confirm(self):
        res = super().action_timesheet_confirm()
        self._auto_approve_self_sheets()
        return res

    def _auto_approve_self_sheets(self):
        own_sheets = self.filtered(
            lambda sheet: sheet.user_id == self.env.user and sheet.state == "confirm"
        )
        if own_sheets:
            own_sheets.action_timesheet_done()
