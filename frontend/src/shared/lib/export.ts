export type Cell = string | number | null;

const download = (blob: Blob, name: string) => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};

export function toCSV(headers: string[], rows: Cell[][], filename: string, note?: string) {
  const q = (v: Cell) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const lines = [headers.map(q).join(","), ...rows.map((r) => r.map(q).join(","))];
  if (note) lines.push("", q(note));
  download(new Blob(["﻿" + lines.join("\r\n")], { type: "text/csv;charset=utf-8" }), filename);
}

export async function toXLSX(headers: string[], rows: Cell[][], filename: string, sheet = "Ma'lumot") {
  const XLSX = await import("xlsx");
  const ws = XLSX.utils.aoa_to_sheet([headers, ...rows]);
  ws["!cols"] = headers.map((h) => ({ wch: Math.max(12, h.length + 2) }));
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, sheet.slice(0, 31));
  XLSX.writeFile(wb, filename);
}

export async function toPDF(title: string, headers: string[], rows: Cell[][], filename: string, note?: string) {
  const [{ default: jsPDF }, { default: autoTable }] = await Promise.all([import("jspdf"), import("jspdf-autotable")]);
  const doc = new jsPDF({ orientation: "landscape", unit: "pt", format: "a4" });
  doc.setFontSize(16); doc.text(title, 40, 42);
  autoTable(doc, {
    head: [headers], body: rows.map((r) => r.map((c) => (c == null ? "—" : String(c)))), startY: 60,
    styles: { fontSize: 9, cellPadding: 5 }, headStyles: { fillColor: [10, 124, 110] }, alternateRowStyles: { fillColor: [244, 247, 246] },
  });
  if (note) { doc.setFontSize(8); doc.text(note, 40, doc.internal.pageSize.getHeight() - 24); }
  doc.save(filename);
}
