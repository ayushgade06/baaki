"""Every prompt sent to Patram. The version is part of the cache key; bump it on any change."""
VERSION = "v1"

SLIP_FIELDS = ("wage_period", "designation", "paid_days", "overtime_hours", "basic", "da", "retaining_allowance",
               "overtime_pay", "other_earnings", "gross", "deductions", "total_deductions", "net")

PROMPTS = {
    "ORDER_META": "From this page return JSON with order_number, order_date, effective_from, effective_to, work_covered. "
                  "Copy values exactly as printed. Use null for anything not printed.",
    "ORDER_CAPTIONS": "For each table on this page, from top to bottom, copy the sentence printed just above it that says which "
                      "employment it is for. Return only a JSON list of strings, one per table. Do not copy the tables.",
    "ORDER_TABLE": "Parse only the tables on this page to HTML. Keep every row and column. Copy every number, + and = exactly "
                   "as printed. Do not calculate or correct. Write UNCLEAR where a value cannot be read.",
    "ORDER_ROW": "Copy the text of this table row exactly as printed, cell by cell, separated by |. Do not calculate. "
                 "Write UNCLEAR for an unreadable cell.",
    "SLIP_JSON": "Read this wage slip. Return only this JSON: "
                 '{"is_wage_slip": true or false, "wage_period": "", "designation": "", "paid_days": "", "overtime_hours": "", '
                 '"basic": "", "da": "", "retaining_allowance": "", "overtime_pay": "", '
                 '"other_earnings": [{"name": "", "amount": ""}], "gross": "", '
                 '"deductions": [{"name": "", "amount": ""}], "total_deductions": "", "net": ""}. '
                 "Leave out the name, bank account, UAN, PF, ESI and employee numbers. Copy amounts exactly as printed. "
                 "Use null if a value is not printed or cannot be read.",
    "SLIP_MD": "Parse only the earnings, deductions and attendance sections to Markdown. Leave out all personal identifiers. "
               "Copy numbers exactly as printed.",
    # Public benchmark (CORD-v2 receipts)
    "CORD_JSON": 'Read this receipt. Return only this JSON: {"items": [{"name": "", "price": ""}], "subtotal": "", "total": ""}. '
                 "price is the line total. Copy amounts exactly as printed. Use null if a value is not printed or cannot be read.",
    # Baseline: one plain prompt, no element parsing, no abstention, no redundancy.
    "PLAIN": "Extract all the text and tables from this document.",
}
MAX_TOKENS = {"ORDER_META": 400, "ORDER_CAPTIONS": 500, "ORDER_TABLE": 6000, "ORDER_ROW": 400,
              "SLIP_JSON": 1000, "SLIP_MD": 1200, "PLAIN": 6000, "CORD_JSON": 1500}
