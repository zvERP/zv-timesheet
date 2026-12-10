# Copyright 2026 zvERP
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestTimesheetNoNotify(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sheet_model = cls.env["hr_timesheet.sheet"]
        cls.subtype_confirmed = cls.env.ref("hr_timesheet_sheet.mt_timesheet_confirmed")
        cls.subtype_approved = cls.env.ref("hr_timesheet_sheet.mt_timesheet_approved")
        cls.user = (
            cls.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Timesheet No Notify User",
                    "login": "timesheet_no_notify_user",
                    "email": "timesheet.no.notify.user@example.com",
                    "groups_id": [
                        (6, 0, [cls.env.ref("hr_timesheet.group_hr_timesheet_user").id])
                    ],
                }
            )
        )
        cls.manager_user = (
            cls.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Timesheet No Notify Manager",
                    "login": "timesheet_no_notify_manager",
                    "email": "timesheet.no.notify.manager@example.com",
                    "groups_id": [
                        (6, 0, [cls.env.ref("hr_timesheet.group_hr_timesheet_user").id])
                    ],
                }
            )
        )
        cls.manager = cls.env["hr.employee"].create(
            {"name": "Timesheet No Notify Manager", "user_id": cls.manager_user.id}
        )
        cls.employee = cls.env["hr.employee"].create(
            {
                "name": "Timesheet No Notify Employee",
                "user_id": cls.user.id,
                "parent_id": cls.manager.id,
            }
        )
        cls.sheet = cls.sheet_model.create(
            {
                "employee_id": cls.employee.id,
                "date_start": cls.sheet_model._default_date_start(),
                "date_end": cls.sheet_model._default_date_end(),
            }
        )

    def setUp(self):
        super().setUp()
        # Tracking initial values live in a python dict attached to the cursor,
        # not in the transaction: drop whatever previous tests left pending so
        # the changes made here are really tracked.
        self.env.cr.precommit.run()

    def _flush_tracking(self):
        """Run the tracking precommit hooks so the messages are created."""
        self.env.flush_all()
        self.env.cr.precommit.run()

    def _notification_messages(self):
        """Messages posted with one of the sheet notification subtypes."""
        subtypes = self.subtype_confirmed | self.subtype_approved
        self._flush_tracking()
        return self.sheet.message_ids.filtered(lambda msg: msg.subtype_id in subtypes)

    def test_subscribers_empty(self):
        """No partner is ever proposed as a subscriber of the sheet."""
        # Reviewers and informables exist, they are just not returned by the
        # hook anymore.
        self.assertTrue(self.sheet._get_possible_reviewers())
        self.assertTrue(self.sheet._get_informables())
        subscribers = self.sheet._get_subscribers()
        self.assertEqual(subscribers._name, "res.partner")
        self.assertFalse(subscribers)

    def test_track_subtype_returns_false(self):
        """State changes never trigger a notification subtype."""
        self.assertFalse(self.sheet._track_subtype({"state": True}))
        self.sheet.write({"state": "confirm"})
        self.assertEqual(self.sheet.state, "confirm")
        self.assertFalse(self.sheet._track_subtype({"state": True}))
        self.sheet.write({"state": "done"})
        self.assertEqual(self.sheet.state, "done")
        self.assertFalse(self.sheet._track_subtype({"state": True}))

    def test_no_subscribers_on_confirm(self):
        """Confirming a sheet does not subscribe reviewers nor informables."""
        self.sheet.action_timesheet_confirm()
        self.assertEqual(self.sheet.state, "confirm")
        self.assertNotIn(self.manager_user.partner_id, self.sheet.message_partner_ids)
        self.assertFalse(self._notification_messages())

    def test_subscribe_users_is_a_noop(self):
        """The subscription hook never adds followers."""
        followers = self.sheet.message_partner_ids
        self.sheet._timesheet_subscribe_users()
        self.assertEqual(self.sheet.message_partner_ids, followers)

    def test_state_changes_are_still_logged(self):
        """The chatter keeps the history, only the notifications are gone."""
        self.sheet.action_timesheet_confirm()
        self._flush_tracking()
        state_messages = self.sheet.message_ids.filtered(
            lambda msg: any(
                tracking.field_id.name == "state" for tracking in msg.tracking_value_ids
            )
        )
        self.assertTrue(state_messages)

    def test_no_notification_on_approval(self):
        """Approving a sheet does not post the approved notification subtype."""
        self.sheet.action_timesheet_confirm()
        self.sheet.write({"state": "done"})
        self.assertEqual(self.sheet.state, "done")
        self._flush_tracking()
        self.assertFalse(
            self.sheet.message_ids.filtered(
                lambda msg: msg.subtype_id == self.subtype_approved
            )
        )
