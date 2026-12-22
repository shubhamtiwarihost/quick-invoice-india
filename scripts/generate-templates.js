import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";
import { jsPDF } from "jspdf";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, "..");
const templatesDir = path.join(rootDir, "public", "templates");

if (!fs.existsSync(templatesDir)) {
  fs.mkdirSync(templatesDir, { recursive: true });
}

// 1. Generate Printable Blank GST Bill Template PDF
function generateBlankPdf() {
  const doc = new jsPDF({
    orientation: "portrait",
    unit: "mm",
    format: "a4",
  });

  const pageWidth = 210;
  const pageHeight = 297;
  const margin = 12;
  const contentWidth = pageWidth - margin * 2;

  // Outer Border
  doc.setDrawColor(15, 118, 110); // Teal 700
  doc.setLineWidth(0.8);
  doc.rect(margin, margin, contentWidth, pageHeight - margin * 2);

  // Header Banner
  doc.setFillColor(15, 118, 110);
  doc.rect(margin, margin, contentWidth, 16, "F");

  doc.setFont("helvetica", "bold");
  doc.setTextColor(255, 255, 255);
  doc.setFontSize(16);
  doc.text("TAX INVOICE", pageWidth / 2, margin + 9, { align: "center" });

  doc.setFont("helvetica", "normal");
  doc.setFontSize(8);
  doc.text(
    "[Issued under Section 31 of Central Goods and Services Tax Act, 2017 & Rule 46]",
    pageWidth / 2,
    margin + 13.5,
    { align: "center" }
  );

  // Seller Details Box (Left) & Invoice Meta Box (Right)
  const metaTop = margin + 16;
  doc.setDrawColor(203, 213, 225); // Slate 300
  doc.setLineWidth(0.3);
  doc.line(margin, metaTop + 36, margin + contentWidth, metaTop + 36);
  doc.line(margin + 110, metaTop, margin + 110, metaTop + 36);

  // Seller Info (Left)
  doc.setTextColor(15, 23, 42); // Slate 900
  doc.setFont("helvetica", "bold");
  doc.setFontSize(11);
  doc.text("SUPPLIER / SELLER DETAILS", margin + 4, metaTop + 6);

  doc.setFont("helvetica", "normal");
  doc.setFontSize(8.5);
  doc.text("Business Name: __________________________________________", margin + 4, metaTop + 12);
  doc.text("Address: ________________________________________________", margin + 4, metaTop + 17);
  doc.text("City, State, Pincode: _________________  State Code: _______", margin + 4, metaTop + 22);
  doc.text("GSTIN: _______________________  PAN: ____________________", margin + 4, metaTop + 27);
  doc.text("Phone / Email: __________________________________________", margin + 4, metaTop + 32);

  // Invoice Details (Right)
  doc.setFont("helvetica", "bold");
  doc.setFontSize(10);
  doc.text("INVOICE PARTICULARS", margin + 114, metaTop + 6);

  doc.setFont("helvetica", "normal");
  doc.setFontSize(8.5);
  doc.text("Invoice No: ______________________", margin + 114, metaTop + 12);
  doc.text("Invoice Date: ____________________", margin + 114, metaTop + 17);
  doc.text("Due Date: _______________________", margin + 114, metaTop + 22);
  doc.text("Place of Supply: _________________", margin + 114, metaTop + 27);
  doc.text("Reverse Charge: [  ] Yes   [  ] No", margin + 114, metaTop + 32);

  // Buyer Details Box
  const buyerTop = metaTop + 36;
  doc.line(margin, buyerTop + 26, margin + contentWidth, buyerTop + 26);

  doc.setFont("helvetica", "bold");
  doc.setFontSize(10);
  doc.text("BILL TO (RECIPIENT / BUYER)", margin + 4, buyerTop + 6);

  doc.setFont("helvetica", "normal");
  doc.setFontSize(8.5);
  doc.text("Client / Business Name: __________________________________", margin + 4, buyerTop + 12);
  doc.text("Billing Address: __________________________________________", margin + 4, buyerTop + 17);
  doc.text("Buyer GSTIN: _______________________  State Code: _______", margin + 4, buyerTop + 22);

  // Table Headers
  const tableTop = buyerTop + 26;
  const tableHeaderHeight = 9;
  doc.setFillColor(241, 245, 249); // Slate 100
  doc.rect(margin, tableTop, contentWidth, tableHeaderHeight, "F");
  doc.line(margin, tableTop + tableHeaderHeight, margin + contentWidth, tableTop + tableHeaderHeight);

  // Column definitions: x offsets and widths
  const cols = [
    { label: "Sr", w: 10, align: "center" },
    { label: "Item Description & Goods / Services", w: 68, align: "left" },
    { label: "HSN/SAC", w: 18, align: "center" },
    { label: "Qty", w: 14, align: "center" },
    { label: "Unit", w: 12, align: "center" },
    { label: "Rate (₹)", w: 18, align: "right" },
    { label: "GST %", w: 14, align: "center" },
    { label: "Tax (₹)", w: 15, align: "right" },
    { label: "Amount (₹)", w: 17, align: "right" },
  ];

  let currentX = margin;
  doc.setFont("helvetica", "bold");
  doc.setFontSize(7.5);
  doc.setTextColor(30, 41, 59);

  for (let i = 0; i < cols.length; i++) {
    const col = cols[i];
    const textX =
      col.align === "center"
        ? currentX + col.w / 2
        : col.align === "right"
        ? currentX + col.w - 2
        : currentX + 2;

    doc.text(col.label, textX, tableTop + 5.5, { align: col.align });
    if (i > 0) {
      doc.line(currentX, tableTop, currentX, tableTop + 110);
    }
    currentX += col.w;
  }

  // 10 Blank Rows
  const rowHeight = 10;
  for (let r = 1; r <= 10; r++) {
    const y = tableTop + tableHeaderHeight + r * rowHeight;
    doc.line(margin, y, margin + contentWidth, y);
    doc.setFont("helvetica", "normal");
    doc.setFontSize(7.5);
    doc.setTextColor(148, 163, 184); // Slate 400
    doc.text(String(r), margin + 5, y - 3.5, { align: "center" });
  }

  // Bottom Summary Section
  const summaryTop = tableTop + tableHeaderHeight + 10 * rowHeight;
  doc.setLineWidth(0.4);
  doc.line(margin, summaryTop, margin + contentWidth, summaryTop);

  // Bank Details (Left Bottom)
  doc.setFont("helvetica", "bold");
  doc.setFontSize(8.5);
  doc.setTextColor(15, 23, 42);
  doc.text("BANK & PAYMENT SETTLEMENT DETAILS", margin + 4, summaryTop + 6);

  doc.setFont("helvetica", "normal");
  doc.setFontSize(8);
  doc.text("Bank Name: _____________________________________", margin + 4, summaryTop + 12);
  doc.text("Account Number: _________________________________", margin + 4, summaryTop + 17);
  doc.text("IFSC Code: ________________  Account Type: Current", margin + 4, summaryTop + 22);
  doc.text("UPI VPA ID: ____________________________________", margin + 4, summaryTop + 27);
  doc.text("Amount in Words: ________________________________", margin + 4, summaryTop + 33);
  doc.text("_______________________________________________", margin + 4, summaryTop + 38);

  // Totals Breakdown (Right Bottom)
  doc.line(margin + 120, summaryTop, margin + 120, summaryTop + 42);
  const totalLabels = [
    { label: "Taxable Amount:", val: "₹ ________________" },
    { label: "Add CGST:", val: "₹ ________________" },
    { label: "Add SGST:", val: "₹ ________________" },
    { label: "Add IGST (Inter-State):", val: "₹ ________________" },
    { label: "Round Off (+/-):", val: "₹ ________________" },
    { label: "GRAND TOTAL:", val: "₹ ________________", bold: true },
  ];

  let ty = summaryTop + 6;
  totalLabels.forEach((t) => {
    doc.setFont("helvetica", t.bold ? "bold" : "normal");
    doc.setFontSize(8);
    doc.text(t.label, margin + 123, ty);
    doc.text(t.val, margin + contentWidth - 3, ty, { align: "right" });
    ty += 6;
  });

  // Footer: Terms & Signature
  const footerTop = summaryTop + 44;
  doc.setLineWidth(0.3);
  doc.line(margin, footerTop, margin + contentWidth, footerTop);

  doc.setFont("helvetica", "bold");
  doc.setFontSize(8);
  doc.text("TERMS & CONDITIONS", margin + 4, footerTop + 5);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(7.5);
  doc.text("1. Goods/services once supplied cannot be refunded.", margin + 4, footerTop + 9);
  doc.text("2. Interest @ 18% per annum will be charged on overdue bills.", margin + 4, footerTop + 13);
  doc.text("3. Subject to jurisdiction of local courts.", margin + 4, footerTop + 17);

  // Signature box
  doc.line(margin + 120, footerTop, margin + 120, pageHeight - margin);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(8);
  doc.text("For ___________________________________", margin + 124, footerTop + 7);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(7.5);
  doc.text("(Authorized Signatory & Official Stamp)", margin + 124, footerTop + 20);

  fs.writeFileSync(
    path.join(templatesDir, "printable-blank-gst-bill-template.pdf"),
    Buffer.from(doc.output("arraybuffer"))
  );
  console.log("✓ Created printable-blank-gst-bill-template.pdf");
}

// The Word and Excel templates are built by scripts/generate_office_templates.py
// in the repository root, because they must be real .docx/.xlsx files.

generateBlankPdf();
