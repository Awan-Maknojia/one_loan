# Copyright (c) 2026, Awan Maknojia and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document


class LoanSetting(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF
		from one_loan.loan_application.doctype.loan_accounting_configuration.loan_accounting_configuration import LoanAccountingConfiguration

		allow_backdated_loan_application: DF.Check
		auto_create_additional_salary: DF.Check
		employee_loan_eligibility_criteria: DF.Int
		loan_accounting_configuration: DF.Table[LoanAccountingConfiguration]
		loan_disbursement_salary_component: DF.Link | None
		loan_recovery_salary_component: DF.Link | None
		maximum_employee_loan_amount: DF.Int
	# end: auto-generated types

	pass
