import frappe


def execute():
    if not frappe.db.exists("DocType", "Salary Component"):
        return

    create_salary_component("Loan Disbursement", "LD", "Earning")
    create_salary_component("Loan Recovery", "LR", "Deduction")

    loan_setting = frappe.get_doc("Loan Setting")
    loan_setting.loan_disbursement_salary_component = "Loan Disbursement"
    loan_setting.loan_recovery_salary_component = "Loan Recovery"
    loan_setting.save(ignore_permissions=True)


def create_salary_component(name, abbr, component_type):
    if frappe.db.exists("Salary Component", name):
        return

    frappe.get_doc(
        {
            "doctype": "Salary Component",
            "salary_component": name,
            "salary_component_abbr": abbr,
            "type": component_type,
            "depends_on_payment_days" : 0,
            "is_tax_applicable" : 0
        }
    ).insert(ignore_permissions=True)