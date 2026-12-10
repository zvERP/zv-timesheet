# Timesheet Self Approve

Allows employees to approve their own timesheet sheets.

## Usage

When the owner of a timesheet sheet confirms it (`action_timesheet_confirm`),
the sheet is approved straight away (`action_timesheet_done`) instead of waiting
for a reviewer: the sheet goes from *Waiting Review* to *Approved* and the owner
is stored as its reviewer.

Sheets confirmed by somebody else keep the standard `hr_timesheet_sheet`
workflow: they stay in *Waiting Review* until a reviewer approves them.

To make the self approval possible, the owner of the sheet is always added to
the possible reviewers of the sheet (`_get_possible_reviewers`), whatever the
review policy configured in the company.

## Odoo 18.0 notes

The `hr_timesheet_sheet` extension points used by this module
(`_get_possible_reviewers`, `action_timesheet_confirm`,
`action_timesheet_done`) have the same signatures and behaviour in 18.0 as in
16.0, so nothing had to be changed in the module itself besides the manifest
version.

As in 16.0, the user confirming the sheet needs read access to `hr.employee`
(that is, membership in the *Officer* group): approving a sheet writes its
reviewer.
