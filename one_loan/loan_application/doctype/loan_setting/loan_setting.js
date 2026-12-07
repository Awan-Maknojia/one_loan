// Copyright (c) 2026, Awan Maknojia and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Loan Setting", {
// 	refresh(frm) {

// 	},
// });

function validate_duplicate_company(frm) {
    let companies = [];

    (frm.doc.loan_accounting_configuration || []).forEach(row => {
        if (!row.company) return;

        if (companies.includes(row.company)) {
            frappe.throw(
                __("Company {0} is already added in another row.", [row.company])
            );
        }

        companies.push(row.company);
    });
}

frappe.ui.form.on("Loan Setting", {
    validate(frm) {
        validate_duplicate_company(frm);
    }
});
