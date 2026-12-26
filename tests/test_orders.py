import json, pathlib
import pytest
from baaki import orders as o
from baaki.digits import money, whole

ROOT = pathlib.Path(__file__).parents[1]


def test_sums_as_orders_print_them():
    assert o._sum("637+387=1024") == ("637", "387", "1024")
    assert o._sum("Rs.351 + Rs.209 = Rs. 560") == ("351", "209", "560")
    assert o._sum("रु. 2171 + रु. 1297 = रु. 3468") == ("2171", "1297", "3468")
    assert o._sum("364+223587") is None              # missing '=' is not guessed at
    assert whole("१६,६२०") == "16620" and whole("UNCLEAR") is None and str(money("19,760.50")) == "19760.50"


def test_merged_headers_and_area_columns():
    html = """<table><tr><th rowspan="2">Category of worker</th><th colspan="3">Rates of wages</th></tr>
    <tr><th>'A'</th><th>B Area</th><th>C</th></tr>
    <tr><td>Semi-Skilled/Unskilled Supervisory</td><td>579+354=933</td><td>494 + 300 = 794</td><td>410+251=661</td></tr></table>"""
    (row,) = o.data_rows(o.parse_tables(html)[0])
    assert o.category(row.label) == "semi_skilled"
    assert row.sums == {"A": ("579", "354", "933"), "B": ("494", "300", "794"), "C": ("410", "251", "661")}


def test_split_sum_columns_and_truncated_output():
    (t,) = o.parse_tables("<table><tr><td>A</td><td>637</td><td>+</td><td>387</td><td>=</td><td>1024</td></tr><tr><td>B</td><td>57")
    (row,) = o.data_rows(t)
    assert row.sums == {"#0": ("637", "387", "1024")} and o.area(row.label) == "A"


def test_labels_in_both_languages():
    assert [o.category(x) for x in ("Un-skilled", "Skilled/Clerical", "अति कुशल", "अर्ध-कुशल/अकुशल पर्यवेक्षी", "अकुशल", "कुशल/ लिपिकीय")] == \
        ["unskilled", "skilled", "highly_skilled", "semi_skilled", "unskilled", "skilled"]
    assert o.work("WATCH AND WARD (without arms)") == "watch_unarmed" and o.work("वॉच एण्ड वार्ड (हथियार के साथ)") == "watch_armed"
    assert o.work("Stone Mines, Gypsum Mines") == "mines" and o.work("“STONE MINES”") == "stone_mines"


# rows with numbers in each ruled table, counted by eye on the page
PAGES = [("central-2026-10", 1, [4, 4]), ("central-2026-10", 11, [3, 3, 3]), ("central-2026-10", 20, [4, 4]),
         ("central-2025-10", 5, [3, 3]), ("central-2026-04", 5, [4, 4])]


@pytest.mark.parametrize("order,page,want", PAGES)
def test_rows_found_on_real_pages(order, page, want):
    pdf = ROOT / f"data/orders/pdf/{order}.pdf"
    if not pdf.exists():
        pytest.skip("order PDFs not downloaded")
    tables = o.find_tables(o.deskew(o.render(str(pdf), page)))
    assert len(tables) == len(want)
    for t, n in zip(tables, want):
        assert n + 1 <= len(t.rows) <= n + 4            # data rows plus one to four header rows


def test_labels_add_up_and_splits_do_not_mix():
    rows = [json.loads(x) for f in ("central", "maharashtra") for x in open(ROOT / f"data/labels/{f}.jsonl", encoding="utf-8")]
    assert all(r["basic"] + r["allowance"] == r["total"] for r in rows)
    where = {}
    for r in rows:
        where.setdefault((r["order"], r["page"] if r["order"].startswith("maha") else 0), set()).add(r["split"])
    assert all(len(s) == 1 for s in where.values())


def test_allowance_left_out_of_a_sum_stays_unread():
    (t,) = o.parse_tables("<table><tr><td>A</td><td>637</td><td>+</td><td>= 981</td></tr></table>")
    (row,) = o.data_rows(t)
    assert row.sums == {"#0": ("637", None, "981")}
