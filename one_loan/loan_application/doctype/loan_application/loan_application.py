# Copyright (c) 2026, Awan Maknojia and contributors
# For license information, please see license.txt

import frappe
import math
from frappe.model.document import Document
from frappe.utils import add_months, date_diff, getdate, today , flt

class LoanApplication(Document):
	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF
		from one_loan.loan_application.doctype.loan_repayment_schedule.loan_repayment_schedule import LoanRepaymentSchedule

		amended_from: DF.Link | None
		company: DF.Link
		department: DF.Link | None
		description: DF.SmallText
		employee: DF.Link
		employee_name: DF.Data | None
		end_date: DF.Date | None
		is_cash: DF.Check
		letter_head: DF.Link | None
		loan_approver: DF.Link | None
		loan_approver_name: DF.Data | None
		monthly_installment_amount: DF.Currency
		naming_series: DF.Literal["HR-LN-.YYYY.-"]
		one_time_recovery_date: DF.Date | None
		payment_plan: DF.Table[LoanRepaymentSchedule]
		posting_date: DF.Date
		reference_doctype: DF.Literal["", "Payment Entry", "Additional Salary", "Journal Entry"]
		reference_name: DF.DynamicLink | None
		repayment_period: DF.Int
		repayment_type: DF.Literal["", "Monthly Installment", "One Time Recovery"]
		requested_loan_amount: DF.Currency
		start_date: DF.Date | None
		status: DF.Literal["Open", "Disbursement", "Approved", "Rejected", "Cancelled"]


	def validate(self):
		employee = frappe.get_doc("Employee", self.employee)
		setting = frappe.get_single("Loan Setting")
		self.check_eligibility(employee,setting)
		self.check_loan_amount(employee,setting)
		self.check_backdated(setting)

	def before_save(self):
		if self.repayment_type == "Monthly Installment":
			self.calculate_monthly_installment()
		elif self.repayment_type == "One Time Recovery":
			self.calculate_one_time_recovery()

	def before_submit(self):
		employee = frappe.get_doc("Employee", self.employee)
		setting = frappe.get_single("Loan Setting")
		self.check_loan_amount(employee,setting)

	def check_eligibility(self, employee, setting):
		days = date_diff(self.posting_date, employee.date_of_joining)
		if days < setting.employee_loan_eligibility_criteria:
			frappe.throw("You are <b> not eligible</b> to apply for a loan.")

	def check_loan_amount(self, employee,setting):
		max_amount = employee.ctc / 12 * setting.maximum_employee_loan_amount
		if self.requested_loan_amount > max_amount:
			frappe.throw(f"Loan amount cannot be more than {max_amount}")

	def check_backdated(self, setting):
		if not setting.allow_backdated_loan_application and getdate(self.posting_date) < getdate(today()):
			frappe.throw("Backdated loan application is not allowed")

	def calculate_monthly_installment(self):
		if self.monthly_installment_amount > self.requested_loan_amount:
			frappe.throw("Monthly Installment cannot be more than the Loan Amount")
		self.repayment_period = math.ceil(self.requested_loan_amount / self.monthly_installment_amount)
		self.end_date = add_months(self.start_date, self.repayment_period - 1)

	def calculate_one_time_recovery(self):
		if self.repayment_type == "One Time Recovery":
			self.repayment_period = 1
			self.end_date = self.one_time_recovery_date
	
@frappe.whitelist()
def generate_schedule(name, reference_doctype):
    doc = frappe.get_doc("Loan Application", name)
    doc.set("payment_plan", [])

    if doc.repayment_type == "Monthly Installment":
        balance = doc.requested_loan_amount

        for i in range(doc.repayment_period):
            amount = min(doc.monthly_installment_amount, balance)
            balance = balance - amount

            doc.append("payment_plan", {
                "scheduled_date": add_months(doc.start_date, i),
                "reference_doctype": reference_doctype,
                "amount": amount,
                "pending_amount": amount,
                "paid_amount": 0,
                "status": "Pending",
            })

    elif doc.repayment_type == "One Time Recovery":
        doc.append("payment_plan", {
            "scheduled_date": doc.one_time_recovery_date,
            "reference_doctype": reference_doctype,
            "amount": doc.requested_loan_amount,
            "pending_amount": doc.requested_loan_amount,
            "paid_amount": 0,
            "status": "Pending",
        })

    doc.save()


@frappe.whitelist()
def payment_entry_payable_for_loan(source_name, target_doc=None, args=None):
    loan = frappe.get_doc("Loan Application", source_name)

    if loan.reference_name:
        frappe.throw(f"Loan {source_name} is already paid out by {loan.reference_name}")

    bank_account = frappe.db.get_value("Company", loan.company, "default_bank_account")
    if not bank_account:
        frappe.throw(f"Set Default Bank Account for company {loan.company}")

    receivable = None
    for row in frappe.get_single("Loan Setting").loan_accounting_configuration:
        if row.company == loan.company:
            receivable = row.loan_receivable_account
    if not receivable:
        frappe.throw(f"No Loan Accounting Configuration found for company {loan.company} in Loan Setting")

    existing = frappe.db.exists("Payment Entry", {
        "reference_no": source_name,
        "payment_type": "Pay",
        "docstatus": ["!=", 2],
    })
    if existing:
        frappe.throw(f"Payment Entry {existing} already exists for this loan")

    currency = frappe.db.get_value("Company", loan.company, "default_currency")
    today = frappe.utils.today()

    pe = frappe.new_doc("Payment Entry")
    pe.payment_type = "Pay"
    pe.company = loan.company
    pe.posting_date = today
    pe.party_type = "Employee"
    pe.party = loan.employee
    pe.party_name = loan.employee_name
    pe.paid_from = bank_account
    pe.paid_to = receivable
    pe.paid_from_account_currency = currency
    pe.paid_to_account_currency = currency
    pe.source_exchange_rate = 1
    pe.target_exchange_rate = 1
    pe.paid_amount = loan.requested_loan_amount
    pe.received_amount = loan.requested_loan_amount
    pe.reference_no = source_name
    pe.reference_date = today
    pe.remarks = f"Loan given to {loan.employee_name} for {loan.description}. Amount AED {loan.requested_loan_amount}. Ref: {source_name}."

    return pe  # not inserted

@frappe.whitelist()
def get_account_journal_entry(name):
    doc = frappe.get_doc("Loan Application", name)

    for row in frappe.get_single("Loan Setting").loan_accounting_configuration:
        if row.company == doc.company:
            return {
                "debit_account": row.loan_receivable_account,
                "credit_account": row.loan_payable_account,
                "bank_account": frappe.get_cached_value(
                    "Company", doc.company, "default_bank_account"
                ),
                "debit_needs_party": needs_party(row.loan_receivable_account),
                "credit_needs_party": needs_party(row.loan_payable_account),
            }

    frappe.throw(f"No Loan Accounting Configuration found for company {doc.company}")


def needs_party(account):
    account_type = frappe.get_cached_value("Account", account, "account_type")
    return 1 if account_type in ("Receivable", "Payable") else 0

@frappe.whitelist()
def get_salary_component(account_type):
    component =  frappe.db.get_value("Loan Setting")
    if account_type == "Receivable":
        component = frappe.db.get_single_value(
            "Loan Setting", "loan_recovery_salary_component"
        )
    elif account_type == "Payable":
        component = frappe.db.get_single_value(
            "Loan Setting", "loan_disbursement_salary_component"
        )
    if not component:
        frappe.throw("Set Salary Component in Loan Setting")
    return component