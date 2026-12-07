const PATH = "one_loan.loan_application.doctype.loan_application.loan_application.";
frappe.ui.form.on("Loan Application", {
	setup(frm) {
		frm.make_methods = {
			"Additional Salary": () => additional_salary_receivable(frm),
			"Journal Entry": () => journal_entry_receivable(frm),
		};
	},
	refresh(frm) {
		if (frm.doc.docstatus !== 1) return;

		show_loan_overview(frm);

		if (frm.doc.payment_plan.length) {
			frm.add_custom_button(__("Fund Disbursement"), () => show_entry_dialog(frm));
		} else if (frm.doc.repayment_period) {
			frm.add_custom_button(__("Payment Schedule"), () => show_dialog(frm));
		}
	},
	payment_plan_add(frm) {
		show_loan_overview(frm);
	},
});

function show_dialog(frm) {
	let is_monthly = frm.doc.repayment_type == "Monthly Installment";
	let reference_doctype = is_monthly && !frm.doc.is_cash ? "Additional Salary" : "Journal Entry";

	let fields = [
		{ fieldname: "repayment_type", fieldtype: "Data", label: "Repayment Type", read_only: 1, default: frm.doc.repayment_type },
		{ fieldname: "repayment_period", fieldtype: "Int", label: "Repayment Period", read_only: 1, default: frm.doc.repayment_period },
		{ fieldname: "reference_doctype", fieldtype: "Data", label: "Reference DocType", read_only: 1, default: reference_doctype },
	];

	if (is_monthly) {
		fields.push(
			{ fieldname: "start_date", fieldtype: "Date", label: "Start Date", read_only: 1, default: frm.doc.start_date },
			{ fieldname: "end_date", fieldtype: "Date", label: "End Date", read_only: 1, default: frm.doc.end_date }
		);
	}

	let dialog = new frappe.ui.Dialog({
		title: "Repayment Schedule",
		fields: fields,
		primary_action_label: "Submit",
		primary_action() {
			frappe.call({
				method: PATH + "generate_schedule",
				args: { name: frm.doc.name, reference_doctype: reference_doctype },
				callback() {
					dialog.hide();
					frm.reload_doc();
				},
			});
		},
	});

	dialog.show();
}

function additional_salary_receivable(frm) {
	let d = frm.doc;
	let row = d.payment_plan.find(r => r.status === "Pending");
	if (!row) {
		frappe.msgprint(__("No pending installment found"));
		return;
	}
	if (row.reference_doctype !== "Additional Salary") {
		frappe.msgprint(__("Next installment is for {0}", [row.reference_doctype]));
		return;
	}

	frappe.call({
		method: PATH + "get_additional_salary_data",
		args: { name: d.name, scheduled_date: row.scheduled_date },
		freeze: true,
		callback(r) {
			if (!r.message) return;
			let a = r.message;
			frappe.model.with_doctype("Additional Salary", () => {
				let as = frappe.model.get_new_doc("Additional Salary");

				as.employee = d.employee;
				as.payroll_date = row.scheduled_date;
				as.overwrite_salary_structure_amount = 0;
				as.salary_component = a.salary_component;
				as.amount = row.amount;
				as.ref_doctype = "Loan Application";
				as.ref_docname = d.name;
				frappe.set_route("Form", "Additional Salary", as.name);

			});

		},
	});
}

function journal_entry_receivable(frm) {
	let d = frm.doc;
	let row = d.payment_plan.find(r => r.status === "Pending");
	if (!row) {
		frappe.msgprint(__("No pending installment found"));
		return;
	}
	if (row.reference_doctype !== "Journal Entry") {
		frappe.msgprint(__("Next installment is for {0}", [row.reference_doctype]));
		return;
	}

	frappe.call({
		method: PATH + "get_journal_entry_data",
		args: { name: d.name },
		freeze: true,
		callback(r) {
			if (!r.message) return;
			let a = r.message;

			frappe.model.with_doctype("Journal Entry", () => {
				let je = frappe.model.get_new_doc("Journal Entry");

				je.voucher_type = "Journal Entry";
				je.company = d.company;
				je.cheque_no = d.name;
				je.cheque_date = row.scheduled_date;
				je.user_remark = d.description;
				je.custom_reference_doctype = "Loan Application"

				let debit = frappe.model.add_child(je, "accounts");
				debit.account = a.debit_account;
				debit.debit_in_account_currency = row.amount;
				if (a.debit_needs_party) {
					debit.party_type = "Employee";
					debit.party = d.employee;
				}
				debit.user_remark = `Loan repayment for ${d.employee_name} against ${d.description}. Installment No. ${row.idx}, scheduled for ${row.scheduled_date}, amount AED ${row.amount}. Reference: ${d.name}.`;

				let credit = frappe.model.add_child(je, "accounts");
				credit.account = a.credit_account;
				credit.credit_in_account_currency = row.amount;
				credit.user_remark = `Loan repayment received from ${d.employee_name} for installment ${row.idx}. Amount AED ${row.amount}. Ref: ${d.name}.`;

				frappe.set_route("Form", "Journal Entry", je.name);
			});
		},
	});
}


function show_loan_overview(frm) {

	console.log("Is New:", frm.is_new());
	console.log("Docstatus:", frm.doc.docstatus);

	frm.layout.wrapper.find(".loan-overview-section").remove();

	if (frm.is_new() || frm.doc.docstatus !== 1) {
		return;
	}

	let rows = frm.doc.payment_plan || [];

	let total_paid = 0;
	let total_pending = 0;
	let paid_count = 0;
	let pending_count = 0;

	rows.forEach(row => {
		let amount = flt(row.amount);
		let paid = flt(row.paid_amount);
		let pending = Math.max(amount - paid, 0);

		total_paid += paid;
		total_pending += pending;

		if (pending <= 0 && amount > 0) {
			paid_count++;
		} else {
			pending_count++;
		}
	});

	let next_installment = rows.find(row =>
		flt(row.amount) > flt(row.paid_amount)
	);

	let currency = frappe.defaults.get_default("currency");

	let card = (label, value, color) => `
		<div style="
			background: var(--card-bg);
			border: 1px solid var(--border-color);
			border-radius: 10px;
			padding: 16px;
			min-width: 0;
		">
			<div style="
				font-size: 12px;
				color: var(--text-muted);
				margin-bottom: 10px;
			">
				${label}
			</div>

			<div style="
				font-size: 18px;
				font-weight: 600;
				color: ${color || "var(--heading-color)"};
				overflow-wrap: anywhere;
			">
				${value}
			</div>
		</div>
	`;

	let html = `
		<div class="loan-overview-section" style="
			margin: 8px 20px 24px;
		">

			<div style="
				font-size: 15px;
				font-weight: 600;
				margin-bottom: 14px;
				color: var(--heading-color);
			">
				Loan Overview
			</div>

			<div style="
				display: grid;
				grid-template-columns: repeat(4, minmax(0, 1fr));
				gap: 14px;
			">

				${card(
		"Total Loan Amount",
		format_currency(frm.doc.requested_loan_amount, currency)
	)}

				${card(
		"Total Amount Paid",
		format_currency(total_paid, currency),
		"var(--green-600)"
	)}

				${card(
		"Outstanding Amount",
		format_currency(total_pending, currency),
		"var(--red-600)"
	)}

				${card(
		"Monthly Installment",
		format_currency(frm.doc.monthly_installment_amount, currency)
	)}

				${card("Total Installments", rows.length)}

				${card(
		"Installments Paid",
		paid_count,
		"var(--green-600)"
	)}

				${card(
		"Installments Pending",
		pending_count,
		"var(--orange-600)"
	)}

				${card(
		"Next Installment Date",
		next_installment
			? frappe.datetime.str_to_user(next_installment.scheduled_date)
			: "Completed"
	)}

			</div>
		</div>
	`;

	let overview = $(html);

	let tabs = frm.layout.page.find(".form-tabs-list").first();

	if (tabs.length) {
		tabs.before(overview);
	} else {
		frm.layout.page.prepend(overview);
	}
}


function show_entry_dialog(frm) {
	let dialog = new frappe.ui.Dialog({
		title: __("Disbursement"),
		fields: [
			{
				fieldtype: "Select",
				fieldname: "payment_type",
				label: __("Payment Type"),
				options: ["", "Payment Entry", "Payroll", "Journal Entry"],
				reqd: 1,
			},
		],
		primary_action_label: __("Disbursement"),
		primary_action(values) {
			dialog.hide();
			if (values.payment_type === "Payment Entry") payment_entry_payable(frm);
			if (values.payment_type === "Payroll") additional_salary_payable(frm);
			if (values.payment_type === "Journal Entry") journal_entry_payable(frm);
		},
	});
	dialog.show();
}
function additional_salary_payable(frm) {
	let d = frm.doc;

	frappe.call({
		method: PATH + "get_additional_salary_payable_data",
		args: { name: d.name },
		freeze: true,
		callback(r) {
			if (!r.message) return;
			let a = r.message;

			frappe.model.with_doctype("Additional Salary", () => {
				let salary = frappe.model.get_new_doc("Additional Salary");

				salary.employee = d.employee;
				salary.company = d.company;
				salary.payroll_date = frappe.datetime.get_today();
				salary.overwrite_salary_structure_amount = 0;
				salary.salary_component = a.salary_component;
				salary.amount = d.requested_loan_amount;
				salary.ref_doctype = "Loan Application";
				salary.ref_docname = d.name;

				frappe.set_route("Form", "Additional Salary", salary.name);
			});
		},
	});
}

function journal_entry_payable(frm) {
	let d = frm.doc;

	frappe.call({
		method: PATH + "get_journal_entry_data",
		args: { name: d.name },
		freeze: true,
		callback(r) {
			if (!r.message) return;
			let a = r.message;

			frappe.db.get_value("Company", d.company, "default_bank_account").then(res => {
				let bank_account = res.message.default_bank_account;
				if (!bank_account) {
					frappe.msgprint(__("Set Default Bank Account for company {0}", [d.company]));
					return;
				}

				frappe.model.with_doctype("Journal Entry", () => {
					let je = frappe.model.get_new_doc("Journal Entry");

					je.voucher_type = "Journal Entry";
					je.company = d.company;
					je.custom_reference_doctype = "Loan Application";
					je.cheque_date = frappe.datetime.get_today();
					je.cheque_no = d.name;
					je.user_remark = d.description;

					let debit = frappe.model.add_child(je, "accounts");
					debit.account = a.debit_account;
					debit.debit_in_account_currency = d.requested_loan_amount;
					if (a.debit_needs_party) {
						debit.party_type = "Employee";
						debit.party = d.employee;
					}
					debit.user_remark = `Loan given to ${d.employee_name} for ${d.description}. Amount AED ${d.requested_loan_amount}. Ref: ${d.name}.`;

					let credit = frappe.model.add_child(je, "accounts");
					credit.account = bank_account;
					credit.credit_in_account_currency = d.requested_loan_amount;
					credit.user_remark = `Loan paid to ${d.employee_name}. Amount AED ${d.requested_loan_amount}. Ref: ${d.name}.`;

					frappe.set_route("Form", "Journal Entry", je.name);
				});
			});
		},
	});
}

function payment_entry_payable(frm) {
	let d = frm.doc;

	frappe.call({
		method: PATH + "get_journal_entry_data",
		args: { name: d.name },
		freeze: true,
		callback(r) {
			if (!r.message) return;
			let a = r.message;

			frappe.db.get_value("Company", d.company, "default_bank_account").then(res => {
				let bank_account = res.message.default_bank_account;
				if (!bank_account) {
					frappe.msgprint(__("Set Default Bank Account for company {0}", [d.company]));
					return;
				}

				frappe.new_doc("Payment Entry", {
					payment_type: "Pay",
					company: d.company,
					posting_date: frappe.datetime.get_today(),
					party_type: "Employee",
					party: d.employee,
					paid_from: bank_account,
					paid_to: a.debit_account,
					paid_amount: d.requested_loan_amount,
					received_amount: d.requested_loan_amount,
					reference_no: d.name,
					reference_date: frappe.datetime.get_today(),
					remarks: `Loan given to ${d.employee_name} for ${d.description}. Amount AED ${d.requested_loan_amount}. Ref: ${d.name}.`,
				});

				// re-apply the fields that Payment Entry clears or overwrites
				setTimeout(() => {
					cur_frm.set_value("party_type", "Employee");
					cur_frm.set_value("party", d.employee);
					setTimeout(() => cur_frm.set_value("paid_to", a.debit_account), 1500);
				}, 1000);
			});
		},
	});
}