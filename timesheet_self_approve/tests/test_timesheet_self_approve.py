# Copyright 2026
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from dateutil.relativedelta import MO, relativedelta

from odoo import fields
from odoo.tests import TransactionCase, new_test_user


class TestTimesheetSelfApprove(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sheet_model = cls.env["hr_timesheet.sheet"]
        cls.employee_model = cls.env["hr.employee"]
        # Employee who fills in and confirms its own sheet:
        cls.user = new_test_user(
            cls.env,
            login="self_approve_user",
            groups=(
                "base.group_user,hr.group_hr_user,"
                "hr_timesheet.group_hr_timesheet_user"
            ),
        )
        cls.employee = cls.employee_model.create(
            {"name": "Self Approve Employee", "user_id": cls.user.id}
        )
        # Plain timesheet user, neither HR officer nor HR manager:
        cls.plain_user = new_test_user(
            cls.env,
            login="self_approve_plain_user",
            groups="base.group_user,hr_timesheet.group_hr_timesheet_user",
        )
        cls.plain_employee = cls.employee_model.create(
            {"name": "Self Approve Plain Employee", "user_id": cls.plain_user.id}
        )
        cls.other_user = new_test_user(
            cls.env,
            login="self_approve_other_user",
            groups="base.group_user,hr_timesheet.group_hr_timesheet_user",
        )
        # Reviewer of somebody else's sheet:
        cls.manager_user = new_test_user(
            cls.env,
            login="self_approve_manager",
            groups=(
                "base.group_user,hr.group_hr_manager,"
                "hr_timesheet.group_hr_timesheet_approver"
            ),
        )
        cls.manager_employee = cls.employee_model.create(
            {"name": "Self Approve Manager", "user_id": cls.manager_user.id}
        )

    def _create_sheet(self, employee):
        date_start = fields.Date.today() + relativedelta(weekday=MO(-1))
        return self.sheet_model.create(
            {
                "employee_id": employee.id,
                "date_start": date_start,
                "date_end": date_start + relativedelta(days=6),
            }
        )

    def test_possible_reviewers_include_sheet_user(self):
        """The owner of the sheet is always a possible reviewer.

        ``can_review`` is a non-stored computed field which only depends on
        ``review_policy``, so its value is cached per transaction (and not per
        user): the cache has to be invalidated before checking it as another
        user.
        """
        sheet = self._create_sheet(self.plain_employee)
        self.assertEqual(sheet.state, "draft")
        self.assertEqual(sheet.review_policy, "hr")

        hr_officers = self.env.ref("hr.group_hr_user").users
        self.assertNotIn(self.plain_user, hr_officers)
        self.assertIn(self.plain_user, sheet._get_possible_reviewers())
        self.assertNotIn(self.other_user, sheet._get_possible_reviewers())

        sheet.invalidate_model(["can_review"])
        self.assertTrue(sheet.with_user(self.plain_user).can_review)
        sheet.invalidate_model(["can_review"])
        self.assertFalse(sheet.with_user(self.other_user).can_review)

    def test_confirm_own_sheet_is_auto_approved(self):
        """Confirming your own sheet approves it and sets you as reviewer."""
        sheet = self._create_sheet(self.employee)
        sheet.with_user(self.user).action_timesheet_confirm()

        self.assertEqual(sheet.state, "done")
        self.assertEqual(sheet.reviewer_id, self.employee)

    def test_confirm_other_sheet_waits_for_review(self):
        """Confirming somebody else's sheet leaves it waiting for review."""
        sheet = self._create_sheet(self.employee)
        sheet.with_user(self.manager_user).action_timesheet_confirm()

        self.assertEqual(sheet.state, "confirm")
        self.assertFalse(sheet.reviewer_id)

        sheet.with_user(self.manager_user).action_timesheet_done()

        self.assertEqual(sheet.state, "done")
        self.assertEqual(sheet.reviewer_id, self.manager_employee)
