from frappe import _

def get_data():
	return {
		"fieldname": "loan_application",
		"non_standard_fieldnames": {
			"Additional Salary":"ref_docname",
			"Journal Entry": "cheque_no",
			"Payment Entry": "reference_no"
		},
		"transactions": [
      		{"label": _("Payment Entry"), "items": ["Payment Entry"]},
			{"label": _("Payroll"), "items": ["Additional Salary"]},
			{"label": _("Accounting"), "items": ["Journal Entry"]},
		],
	}