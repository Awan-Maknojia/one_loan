import frappe

def payment_entry_on_submit(doc, method=None):
    config = None

    for row in frappe.get_single("Loan Setting").loan_accounting_configuration:
        if row.company == doc.company:
            config = row
            break

    if not config:
        return

    # Identify loan disbursement by configured account
    if doc.paid_to != config.loan_receivable_account:
        return

    # Continue only for loan disbursement
    if not doc.reference_no:
        frappe.throw("Please enter Loan Application in Reference No")

    if not frappe.db.exists("Loan Application", doc.reference_no):
        frappe.throw(f"Loan Application {doc.reference_no} does not exist")

    loan = frappe.get_doc("Loan Application", doc.reference_no)

    if loan.employee != doc.party:
        frappe.throw("Payment Entry employee does not match Loan Application employee")

    loan.reference_doctype = "Payment Entry"
    loan.reference_name = doc.name
    loan.status = "Disbursement"
    loan.save()
    
    
def payment_entry_on_cancel(doc, method=None):
    config = None

    for row in frappe.get_single("Loan Setting").loan_accounting_configuration:
        if row.company == doc.company:
            config = row
            break

    if not config:
        return

    # Identify loan disbursement
    if doc.paid_to != config.loan_receivable_account:
        return

    if not doc.reference_no:
        return

    if not frappe.db.exists("Loan Application", doc.reference_no):
        return

    loan = frappe.get_doc("Loan Application", doc.reference_no)

    # Clear reference only if it belongs to this Payment Entry
    if (
        loan.reference_doctype == "Payment Entry"
        and loan.reference_name == doc.name
    ):
        loan.reference_doctype = ""
        loan.reference_name = ""
        loan.status = "Open"
        loan.save()
        
        
        
def additional_salary_on_submit(doc, method=None):
    payout_component = frappe.db.get_single_value("Loan Setting", "loan_disbursement_salary_component")
    repayment_component = frappe.db.get_single_value("Loan Setting", "loan_recovery_salary_component")

    if doc.ref_doctype == "Loan Application" and doc.ref_docname and doc.salary_component == payout_component:
        loan = frappe.get_doc("Loan Application", doc.ref_docname)

        if loan.reference_name:
            frappe.throw(f"Loan {loan.name} is already paid out by {loan.reference_name}")

        frappe.db.set_value("Loan Application", loan.name, {
            "reference_doctype": "Additional Salary",
            "reference_name": doc.name,
            "status": "Disbursement",
        })

    elif doc.ref_doctype == "Loan Application" and doc.ref_docname and doc.salary_component == repayment_component:
        loan = frappe.get_doc("Loan Application", doc.ref_docname)

        if loan.status != "Disbursement":
            frappe.throw(f"Loan {loan.name} has not been disbursed yet")

        found = False
        for row in loan.payment_plan:
            if str(row.scheduled_date) == str(doc.payroll_date):
                found = True

                paid = (row.paid_amount or 0) + doc.amount
                pending = max(row.amount - paid, 0)

                if pending == 0:
                    status = "Paid"
                elif pending == row.amount:
                    status = "Pending"
                else:
                    status = "Partially Paid"

                frappe.db.set_value("Loan Repayment Schedule", row.name, {
                    "paid_amount": min(paid, row.amount),
                    "pending_amount": pending,
                    "status": status,
                    "reference_doctype": "Additional Salary",
                    "reference_name": doc.name,
                })

        if not found:
            frappe.throw(f"No installment found for payroll date {doc.payroll_date}")

    else:
        pass


def additional_salary_on_cancel(doc, method=None):
    payout_component = frappe.db.get_single_value("Loan Setting", "loan_disbursement_salary_component")
    repayment_component = frappe.db.get_single_value("Loan Setting", "loan_recovery_salary_component")

    if doc.ref_doctype == "Loan Application" and doc.ref_docname and doc.salary_component == payout_component:
        loan = frappe.get_doc("Loan Application", doc.ref_docname)

        if loan.reference_name == doc.name:
            for row in loan.payment_plan:
                if (row.paid_amount or 0) > 0:
                    frappe.throw("Cancel the repayments of this loan first")

            frappe.db.set_value("Loan Application", loan.name, {
                "reference_doctype": None,
                "reference_name": None,
                "status": "Open",
            })

    elif doc.ref_doctype == "Loan Application" and doc.ref_docname and doc.salary_component == repayment_component:
        loan = frappe.get_doc("Loan Application", doc.ref_docname)

        for row in loan.payment_plan:
            if row.reference_name == doc.name:
                frappe.db.set_value("Loan Repayment Schedule", row.name, {
                    "status": "Pending",
                    "paid_amount": 0,
                    "pending_amount": row.amount,
                    "reference_name": None,
                })

    else:
        pass
    
    
    
def journal_entry_on_submit(doc, method=None):
    if doc.get("custom_reference_doctype") != "Loan Application" or not doc.cheque_no:
        return

    receivable = None
    for r in frappe.get_single("Loan Setting").loan_accounting_configuration:
        if r.company == doc.company:
            receivable = r.loan_receivable_account

    debit = 0
    credit = 0
    for acc in doc.accounts:
        if acc.account == receivable:
            debit += acc.debit_in_account_currency or 0
            credit += acc.credit_in_account_currency or 0

    loan = frappe.get_doc("Loan Application", doc.cheque_no)

    if debit > 0:
        # payable: loan given to the employee
        if loan.reference_name:
            frappe.throw(f"Loan {loan.name} is already paid out by {loan.reference_name}")

        frappe.db.set_value("Loan Application", loan.name, {
            "reference_doctype": "Journal Entry",
            "reference_name": doc.name,
            "status": "Disbursement",
        })

    elif credit > 0:
        # receivable: repayment from the employee
        if loan.status != "Disbursement":
            frappe.throw(f"Loan {loan.name} has not been disbursed yet")

        found = False
        for row in loan.payment_plan:
            if str(row.scheduled_date) == str(doc.cheque_date):
                found = True

                paid = (row.paid_amount or 0) + credit
                pending = max(row.amount - paid, 0)

                if pending == 0:
                    status = "Paid"
                elif pending == row.amount:
                    status = "Pending"
                else:
                    status = "Partially Paid"

                frappe.db.set_value("Loan Repayment Schedule", row.name, {
                    "paid_amount": min(paid, row.amount),
                    "pending_amount": pending,
                    "status": status,
                    "reference_doctype": "Journal Entry",
                    "reference_name": doc.name,
                })

        if not found:
            frappe.throw(f"No installment found for date {doc.cheque_date}")

    else:
        frappe.throw("Journal Entry does not use the Loan Receivable account")


def journal_entry_on_cancel(doc, method=None):
    if doc.get("custom_reference_doctype") != "Loan Application" or not doc.cheque_no:
        return

    loan = frappe.get_doc("Loan Application", doc.cheque_no)

    if loan.reference_name == doc.name:
        # payable: cancel the payout
        for row in loan.payment_plan:
            if (row.paid_amount or 0) > 0:
                frappe.throw("Cancel the repayments of this loan first")

        frappe.db.set_value("Loan Application", loan.name, {
            "reference_doctype": None,
            "reference_name": None,
            "status": "Open",
        })

    else:
        # receivable: reset only the row that holds this entry
        for row in loan.payment_plan:
            if row.reference_name == doc.name:
                frappe.db.set_value("Loan Repayment Schedule", row.name, {
                    "status": "Pending",
                    "paid_amount": 0,
                    "pending_amount": row.amount,
                    "reference_name": None,
                })