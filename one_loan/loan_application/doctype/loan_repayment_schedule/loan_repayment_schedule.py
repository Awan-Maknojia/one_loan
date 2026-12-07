# Copyright (c) 2026, Awan Maknojia and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document


class LoanRepaymentSchedule(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		amount: DF.Currency
		paid_amount: DF.Currency
		parent: DF.Data
		parentfield: DF.Data
		parenttype: DF.Data
		pending_amount: DF.Currency
		reference_doctype: DF.Literal["", "Additional Salary", "Journal Entry"]
		reference_name: DF.DynamicLink | None
		scheduled_date: DF.Date | None
		status: DF.Literal["Pending", "Partially Paid", "Paid"]
	# end: auto-generated types

	pass
