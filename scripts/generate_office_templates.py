"""Builds the Word and Excel invoice templates in public/templates.

Run by hand after changing a template, then commit the generated files:
    pip install python-docx XlsxWriter
    python3 scripts/generate_office_templates.py [output-folder]
"""
import sys
from pathlib import Path

import xlsxwriter
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "public" / "templates"
TEAL = "0F766E"
ITEM_ROWS = 10


def excel_invoice(filename, sheet, title, seller, details, buyer, items, notes, advance=None):
    """seller/details/buyer are (label, value) lists. State codes decide CGST+SGST or IGST."""
    wb = xlsxwriter.Workbook(OUT / filename)
    ws = wb.add_worksheet(sheet)
    base = {"font_name": "Calibri", "font_size": 10, "valign": "vcenter"}
    f = lambda **k: wb.add_format({**base, **k})
    box = {"border": 1, "border_color": "#CBD5E1"}
    head = f(bold=True, font_size=16, font_color="white", bg_color="#" + TEAL, align="center")
    section = f(bold=True, font_color="#" + TEAL, bg_color="#F1F5F9")
    label, text, wrap = f(font_color="#64748B"), f(align="left"), f(text_wrap=True, valign="top")
    th = f(bold=True, font_color="white", bg_color="#1E293B", align="center", text_wrap=True, **box)
    cell, centre = f(text_wrap=True, **box), f(align="center", **box)
    money, pct = f(num_format="#,##0.00;-#,##0.00;", **box), f(align="center", **box)
    # Codes are stored as text so that typing 07 does not become 7
    code, code_cell = f(align="left", num_format="@"), f(align="center", num_format="@", **box)
    total = f(bold=True, num_format="#,##0.00", bg_color="#F1F5F9", **box)
    grand = f(bold=True, font_size=12, num_format='"₹"#,##0.00', font_color="#" + TEAL, bg_color="#CCFBF1", **box)
    right = f(bold=True, align="right")

    for i, w in enumerate([5, 38, 10, 7, 7, 12, 13, 7, 11, 11, 11, 14]):
        ws.set_column(i, i, w)
    ws.merge_range(0, 0, 0, 11, title, head)
    ws.set_row(0, 30)

    where = {}

    def block(row, col, heading, pairs, last):
        ws.merge_range(row, col, row, last, heading, section)
        for n, (k, v) in enumerate(pairs, 1):
            if col == 0:
                ws.merge_range(row + n, 0, row + n, 1, f"{k}: {v}" if k not in CODES else k, text if k not in CODES else label)
                if k in CODES:
                    ws.write_string(row + n, 2, v, code)
                    where[k] = f"$C${row + n + 1}"
            else:
                ws.merge_range(row + n, col, row + n, col + 1, k, label)
                ws.merge_range(row + n, col + 2, row + n, last, v, code if k in CODES else text)
                if k in CODES:
                    where[k] = f"${chr(65 + col + 2)}${row + n + 1}"
        return row + len(pairs) + 1

    end = max(block(2, 0, "SELLER", seller, 5), block(2, 7, "INVOICE DETAILS", details, 11))
    end = block(end + 1, 0, "BILL TO", buyer, 11)
    supplier, pos = where["Seller state code"], where["Place of supply code"]
    seller_code = dict(seller)["Seller state code"]
    pos_code = dict(details)["Place of supply code"]
    intra = seller_code == pos_code

    hr = end + 1
    ws.set_row(hr, 30)
    for c, h in enumerate(["S.No", "Description", "HSN/SAC", "Qty", "Unit", "Rate (₹)", "Taxable (₹)", "GST %",
                           "CGST (₹)", "SGST (₹)", "IGST (₹)", "Total (₹)"]):
        ws.write(hr, c, h, th)
    sums = [0, 0, 0, 0, 0]
    first = hr + 1
    for n in range(ITEM_ROWS):
        r, x = first + n, first + n + 1
        vals = ["", "", "", "", ""]
        ws.write(r, 0, n + 1, centre)
        if n < len(items):
            d, hsn, q, u, rate, g = items[n]
            ws.write(r, 1, d, cell); ws.write_string(r, 2, hsn, code_cell); ws.write(r, 3, q, centre)
            ws.write(r, 4, u, centre); ws.write(r, 5, rate, money); ws.write(r, 7, g, pct)
            t = q * rate
            half, full = (t * g / 200, 0) if intra else (0, t * g / 100)
            vals = [t, half, half, full, t + 2 * half + full]
            sums = [a + b for a, b in zip(sums, vals)]
        else:
            for c in (1, 2, 3, 4):
                ws.write_blank(r, c, None, {1: cell, 2: code_cell}.get(c, centre))
            ws.write_blank(r, 5, None, money); ws.write_blank(r, 7, None, pct)
        blank = f'IF(D{x}*F{x}=0,"",'
        ws.write_formula(r, 6, f"={blank}ROUND(D{x}*F{x},2))", money, vals[0])
        for c in (8, 9):
            ws.write_formula(r, c, f"={blank}IF({supplier}={pos},ROUND(G{x}*H{x}/200,2),0))", money, vals[c - 7])
        ws.write_formula(r, 10, f"={blank}IF({supplier}={pos},0,ROUND(G{x}*H{x}/100,2)))", money, vals[3])
        ws.write_formula(r, 11, f"={blank}SUM(G{x},I{x}:K{x}))", money, vals[4])

    r = first + ITEM_ROWS
    a, b = first + 1, r
    ws.merge_range(r, 0, r, 5, "TOTAL", right)
    for c, i in ((6, 0), (8, 1), (9, 2), (10, 3), (11, 4)):
        L = chr(65 + c)
        ws.write_formula(r, c, f"=SUM({L}{a}:{L}{b})", total, sums[i])
    ws.write_blank(r, 7, None, total)
    tx, payable = r + 1, round(sums[4])
    lines = [("Round off", f"=ROUND(L{tx},0)-L{tx}", payable - sums[4], money),
             ("GRAND TOTAL", f"=ROUND(L{tx},0)", payable, grand)]
    if advance is not None:
        lines += [("Advance received", None, advance, money),
                  ("BALANCE DUE", f"=L{r + 3}-L{r + 4}", payable - advance, grand)]
    for n, (k, formula, v, fm) in enumerate(lines, 1):
        ws.merge_range(r + n, 8, r + n, 10, k, right)
        ws.write_formula(r + n, 11, formula, fm, v) if formula else ws.write(r + n, 11, v, fm)
    for n, line in enumerate(notes):
        ws.merge_range(r + 1 + n, 0, r + 1 + n, 6, line, text)
    end = r + 2 + max(len(lines), len(notes))
    ws.merge_range(end + 1, 8, end + 1, 11, "Authorised signatory", right)
    ws.set_landscape(); ws.set_paper(9); ws.fit_to_pages(1, 1); ws.set_margins(0.4, 0.4, 0.4, 0.4)
    ws.print_area(0, 0, end + 1, 11); ws.hide_gridlines(2)
    wb.close()


CODES = ("Seller state code", "Place of supply code")


def shade(cell, colour):
    el = OxmlElement("w:shd")
    el.set(qn("w:val"), "clear"); el.set(qn("w:color"), "auto"); el.set(qn("w:fill"), colour)
    cell._tc.get_or_add_tcPr().append(el)


def put(cell, value, size, bold=False, colour=None, right=False):
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(1)
    if right:
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run(value)
    run.font.size, run.bold = Pt(size), bold
    if colour:
        run.font.color.rgb = RGBColor.from_string(colour)


def inr(n):
    s = str(n)
    if len(s) <= 3:
        return "₹" + s
    s, tail = s[:-3], s[-3:]
    parts = []
    while s:
        parts.insert(0, s[-2:]); s = s[:-2]
    return "₹" + ",".join(parts + [tail])


def word_invoice(filename, title, subtitle, left, right_box, items, totals, footer, page, size, widths):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(page[0]), Mm(page[1])
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Mm(page[2])
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(size)
    doc.core_properties.title, doc.core_properties.author = title, "SwiftGST"

    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
    run = p.add_run(title); run.bold = True; run.font.size = Pt(size + 8); run.font.color.rgb = RGBColor.from_string(TEAL)
    doc.add_paragraph(subtitle).paragraph_format.space_after = Pt(6)

    t = doc.add_table(rows=1, cols=2); t.style = "Table Grid"
    for c, lines in zip(t.rows[0].cells, (left, right_box)):
        put(c, lines[0], size, bold=True, colour=TEAL)
        for line in lines[1:]:
            q = c.add_paragraph(line); q.paragraph_format.space_after = Pt(1)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)

    heads = ["Sr", "Item", "HSN/SAC", "Qty", "Rate", "Taxable", "GST", "Total"]
    t = doc.add_table(rows=1, cols=len(heads)); t.style = "Table Grid"; t.autofit = False
    for c, h in zip(t.rows[0].cells, heads):
        shade(c, TEAL); put(c, h, size - 1, bold=True, colour="FFFFFF")
    for n, (d, hsn, qty, rate, taxable, g) in enumerate(items, 1):
        row = [str(n), d, hsn, qty, inr(rate), inr(taxable), f"{g}%", inr(taxable + taxable * g // 100)]
        for i, (c, v) in enumerate(zip(t.add_row().cells, row)):
            put(c, v, size - 1, right=i in (4, 5, 7))
    for k, v in totals:
        cells = t.add_row().cells
        m = cells[0].merge(cells[6]); put(m, k, size, bold=True, right=True)
        put(cells[7], v, size, bold=True, right=True)
    for row in t.rows:
        for c, w in zip(row.cells, widths):
            c.width = Mm(w)
    for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(round(w * 56.7)))
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    for line in footer:
        doc.add_paragraph(line).paragraph_format.space_after = Pt(2)
    p = doc.add_paragraph("\nAuthorised signatory"); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    doc.save(OUT / filename)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    excel_invoice(
        "standard-b2b-tax-invoice-format.xlsx", "B2B Tax Invoice", "TAX INVOICE",
        [("Name", "Aarav Enterprises Pvt Ltd"), ("Address", "Fort Business Centre, Mumbai 400001"),
         ("GSTIN", "27AAPCA1234A1Z5"), ("Phone", "+91 98765 43210"), ("Seller state code", "27")],
        [("Invoice no.", "INV-2026-001"), ("Invoice date", "05-Sep-2026"), ("Place of supply", "Maharashtra"),
         ("Place of supply code", "27"), ("Reverse charge", "No")],
        [("Name", "Zenith Technologies Ltd"), ("Address", "Sector 5, Hinjawadi Phase 1, Pune 411057"),
         ("GSTIN", "27AABCZ9876K1Z1")],
        [("ERP cloud software consulting", "998314", 1, "Nos", 45000, 18),
         ("System integration and API setup", "998313", 20, "Hrs", 2500, 18)],
        ["Bank: HDFC Bank | A/c: 50200012345678 | IFSC: HDFC0000001", "UPI: aarav@okhdfcbank",
         "If the two state codes match, CGST + SGST is charged. If they differ, IGST is charged."])
    excel_invoice(
        "boutique-tailoring-bill-format.xlsx", "Boutique Bill", "BOUTIQUE & TAILORING GST INVOICE",
        [("Name", "Your Boutique Name"), ("Address", "Shop address, New Delhi 110001"),
         ("GSTIN", "Your 15-character GSTIN"), ("Phone", "+91 00000 00000"), ("Seller state code", "07")],
        [("Invoice no.", "BTQ-2026-204"), ("Invoice date", "05-Sep-2026"), ("Place of supply", "Delhi"),
         ("Place of supply code", "07"), ("Trial date", "12-Sep-2026"), ("Delivery date", "19-Sep-2026")],
        [("Name", "Customer name"), ("Phone", "+91 00000 00000")],
        [("Bridal lehenga stitching (customer's own fabric)", "998822", 1, "Nos", 24000, 5),
         ("Banarasi silk fabric", "5007", 6, "Mtrs", 1850, 5),
         ("Readymade embroidered dress (above ₹2,500 per piece)", "6204", 1, "Pcs", 7500, 18)],
        ["Readymade garments: 5% up to ₹2,500 per piece, 18% above that.",
         "Minor alterations are free within 14 days of delivery.",
         "Stitched and customised garments cannot be returned."], advance=10000)
    word_invoice(
        "freelancer-simple-bill-format.docx", "TAX INVOICE", "Sample entries. Replace them with your own details.",
        ["FREELANCER / CONSULTANT", "Aditi Rao (UI/UX Consultant)", "Malad West, Mumbai 400064",
         "GSTIN: 27AAPCA9876K1Z2", "PAN: AAPCA9876K", "aditi@example.com | +91 98200 12345"],
        ["INVOICE DETAILS", "Invoice no: INV-2026-088", "Date: 05-Sep-2026 | Due: 20-Sep-2026",
         "Bill to: Nexus Tech Solutions Pvt Ltd", "Electronic City Phase 1, Bengaluru 560100",
         "GSTIN: 29AABCN4321D1ZE", "Place of supply: 29-Karnataka (IGST)"],
        [("Full-stack web application development", "998314", "40 Hrs", 2500, 100000, 18),
         ("UI/UX mobile app design system", "998314", "1 Nos", 35000, 35000, 18)],
        [("Taxable value", inr(135000)), ("IGST 18%", inr(24300)), ("GRAND TOTAL", inr(159300))],
        ["Amount in words: Rupees One Lakh Fifty Nine Thousand Three Hundred Only",
         "Bank: HDFC Bank | A/c: 50200012345678 | IFSC: HDFC0000128 | UPI: aditirao@okhdfcbank",
         "TDS under Section 194J may apply for business clients.",
         "For foreign clients: charge 0% and add your LUT reference number (ARN) here."],
        (210, 297, 15), 10, [9, 56, 19, 17, 20, 23, 13, 23])
    word_invoice(
        "kirana-retail-cash-memo-format.docx", "KIRANA STORE BILL / CASH MEMO",
        "Sample entries. Replace them with your own details.",
        ["SHOP DETAILS", "Mahalaxmi Supermarket & Kirana Stores", "Kothrud, Pune 411038",
         "GSTIN: 27AAAGM8765C1Z1", "+91 94220 87654"],
        ["BILL DETAILS", "Bill no: KIR-2026-512", "Date: 05-Sep-2026", "Customer: Walk-in customer",
         "Place of supply: 27-Maharashtra"],
        [("Aashirvaad Atta, 10 kg pack", "1101", "2 Bags", 440, 880, 5),
         ("Sunflower Oil, 1 L", "1512", "4 Pcs", 150, 600, 5),
         ("Toor Dal, loose", "0713", "2 Kg", 160, 320, 0),
         ("Iodised Salt, 1 kg", "2501", "2 Pcs", 28, 56, 0)],
        [("Taxable value + exempt items", inr(1856)), ("CGST ₹37 + SGST ₹37", inr(74)), ("Round off", inr(0)),
         ("GRAND TOTAL", inr(1930))],
        ["Branded, pre-packed atta, rice and dal are 5%. The same items sold loose are 0%.",
         "UPI: mahalaxmikirana@oksbi"],
        (148, 210, 10), 9, [8, 36, 16, 14, 13, 15, 11, 15])


main()
