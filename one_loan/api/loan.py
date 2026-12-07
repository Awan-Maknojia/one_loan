import frappe


# def je_submitted(doc, method=None):
#     if doc.get("custom_reference_doctype") != "Loan Application" or not doc.cheque_no:
#         return

#     loan = frappe.get_doc("Loan Application", doc.cheque_no)

#     for row in loan.payment_plan:
#         if str(row.scheduled_date) != str(doc.cheque_date):
#             continue

#         paid = (row.paid_amount or 0) + doc.total_credit
#         pending = max(row.amount - paid, 0)

#         if pending == 0:
#             status = "Paid"
#         elif pending == row.amount:
#             status = "Pending"
#         else:
#             status = "Partially Paid"

#         frappe.db.set_value("Loan Repayment Schedule", row.name, {
#             "paid_amount": paid,
#             "pending_amount": pending,
#             "status": status,
#             "reference_name": doc.name,
#         })
#         break


# def je_cancelled(doc, method=None):
#     if doc.get("custom_reference_doctype") != "Loan Application" or not doc.cheque_no:
#         return

#     loan = frappe.get_doc("Loan Application", doc.cheque_no)

#     for row in loan.payment_plan:
#         if str(row.scheduled_date) != str(doc.cheque_date):
#             continue

#         frappe.db.set_value("Loan Repayment Schedule", row.name, {
#             "status": "Pending",
#             "paid_amount": 0,
#             "pending_amount": row.amount,
#             "reference_name": None,
#         })
#         break


# def as_submitted(doc, method=None):
#     if doc.get("ref_doctype") != "Loan Application" or not doc.ref_docname:
#         return

#     loan = frappe.get_doc("Loan Application", doc.ref_docname)

#     for row in loan.payment_plan:
#         if str(row.scheduled_date) != str(doc.payroll_date):
#             continue

#         paid = (row.paid_amount or 0) + doc.amount
#         pending = max(row.amount - paid, 0)

#         if pending == 0:
#             status = "Paid"
#         elif pending == row.amount:
#             status = "Pending"
#         else:
#             status = "Partially Paid"

#         frappe.db.set_value("Loan Repayment Schedule", row.name, {
#             "paid_amount": paid,
#             "pending_amount": pending,
#             "status": status,
#             "reference_name": doc.name,
#         })
#         break


# def as_cancelled(doc, method=None):
#     if doc.get("ref_doctype") != "Loan Application" or not doc.ref_docname:
#         return

#     loan = frappe.get_doc("Loan Application", doc.ref_docname)

#     for row in loan.payment_plan:
#         if str(row.scheduled_date) != str(doc.payroll_date):
#             continue

#         frappe.db.set_value("Loan Repayment Schedule", row.name, {
#             "status": "Pending",
#             "paid_amount": 0,
#             "pending_amount": row.amount,
#             "reference_name": None,
#         })
#         break


# def as_submitted(doc, method=None):
#     if doc.get("ref_doctype") != "Loan Application" or not doc.ref_docname:
#         return

#     loan = frappe.get_doc("Loan Application", doc.ref_docname)

#     for row in loan.payment_plan:
#         if str(row.scheduled_date) != str(doc.payroll_date):
#             continue

#         paid = (row.paid_amount or 0) + doc.amount
#         pending = max(row.amount - paid, 0)

#         if pending == 0:
#             status = "Paid"
#         elif pending == row.amount:
#             status = "Pending"
#         else:
#             status = "Partially Paid"

#         frappe.db.set_value("Loan Repayment Schedule", row.name, {
#             "paid_amount": paid,
#             "pending_amount": pending,
#             "status": status,
#             "reference_name": doc.name,
#         })
#         break


# def as_cancelled(doc, method=None):
#     if doc.get("ref_doctype") != "Loan Application" or not doc.ref_docname:
#         return

#     loan = frappe.get_doc("Loan Application", doc.ref_docname)

#     for row in loan.payment_plan:
#         if str(row.scheduled_date) != str(doc.payroll_date):
#             continue

#         frappe.db.set_value("Loan Repayment Schedule", row.name, {
#             "status": "Pending",
#             "paid_amount": 0,
#             "pending_amount": row.amount,
#             "reference_name": None,
#         })
#         break


# def additional_salary_submit(doc):
#     if doc.type == "Earning":
#         component = frappe.db.get_value("Loan Application", doc.ref_docname, "reference_name")

def additional_salary_on_submit(doc, method=None):
    if doc.ref_doctype == "Loan Application" and doc.ref_docname and doc.type == "Earning":
        current = frappe.db.get_value("Loan Application", doc.ref_docname, "reference_name")
        if current and current != doc.name:
            frappe.throw(f"Loan {doc.ref_docname} is already paid out by {current}")

        frappe.db.set_value("Loan Application", doc.ref_docname, {
            "reference_doctype": "Additional Salary",
            "reference_name": doc.name,
            "status": "Disbursement",
        })

    elif doc.ref_doctype == "Loan Application" and doc.ref_docname and doc.type == "Deduction":
        loan = frappe.get_doc("Loan Application", doc.ref_docname)
        for row in loan.payment_plan:
            if str(row.scheduled_date) == str(doc.payroll_date):
                paid = (row.paid_amount or 0) + doc.amount
                pending = max(row.amount - paid, 0)

                if pending == 0:
                    status = "Paid"
                elif pending == row.amount:
                    status = "Pending"
                else:
                    status = "Partially Paid"

                frappe.db.set_value("Loan Repayment Schedule", row.name, {
                    "paid_amount": paid,
                    "pending_amount": pending,
                    "status": status,
                    "reference_name": doc.name,
                })

    else:
        pass


def additional_salary_on_cancel(doc, method=None):
    # server-side check: ignore the loan as a "linked" document
    doc.ignore_linked_doctypes = ("Loan Application",)

    if doc.ref_doctype == "Loan Application" and doc.ref_docname and doc.type == "Earning":
        if frappe.db.get_value("Loan Application", doc.ref_docname, "reference_name") == doc.name:
            frappe.db.set_value("Loan Application", doc.ref_docname, {
                "reference_doctype": None,
                "reference_name": None,
                "status": "Open",
            })

    elif doc.ref_doctype == "Loan Application" and doc.ref_docname and doc.type == "Deduction":
        loan = frappe.get_doc("Loan Application", doc.ref_docname)
        for row in loan.payment_plan:
            if str(row.scheduled_date) == str(doc.payroll_date) and row.reference_name == doc.name:
                frappe.db.set_value("Loan Repayment Schedule", row.name, {
                    "status": "Pending",
                    "paid_amount": 0,
                    "pending_amount": row.amount,
                    "reference_name": None,
                })

    else:
        pass