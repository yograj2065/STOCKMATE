import React, { useEffect, useState } from "react";
import { Icon } from "./icons";
import { downloadFile, getToken } from "./api";

export const fmt = (n) =>
  Number(n || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const qty = (n) => Number(n || 0).toLocaleString("en-IN", { maximumFractionDigits: 3 });
export const day = (v) =>
  v
    ? new Date(v).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })
    : "—";
export const localDate = (offset = 0) => {
  const d = new Date();
  d.setDate(d.getDate() + offset);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
export function Button({ children, icon, variant = "primary", ...props }) {
  return (
    <button className={`btn ${variant}`} {...props}>
      {icon && <Icon name={icon} size={17} />} {children}
    </button>
  );
}
export function Modal({ title, children, onClose, wide = false }) {
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div
      className="modal-backdrop"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <section
        className={`modal ${wide ? "wide" : ""}`}
        role="dialog"
        aria-modal="true"
        aria-label={title}
      >
        <div className="modal-head">
          <h2>{title}</h2>
          <button className="icon-btn" onClick={onClose} aria-label="Close">
            <Icon name="close" />
          </button>
        </div>
        {children}
      </section>
    </div>
  );
}
export function ErrorBox({ error }) {
  return error ? (
    <div className="error-box" role="alert">
      <Icon name="alert" size={18} />
      {error}
    </div>
  ) : null;
}
export function Empty({ children = "No records yet." }) {
  return (
    <div className="empty">
      <Icon name="box" size={28} />
      <span>{children}</span>
    </div>
  );
}
export function Badge({ children, tone = "green" }) {
  return (
    <span className={`badge ${tone}`}>
      <i />
      {children}
    </span>
  );
}
export function Field({ label, children, hint }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
      {hint && <small>{hint}</small>}
    </label>
  );
}
export function PageTitle({ eyebrow, title, subtitle, children }) {
  return (
    <div className="page-title">
      <div>
        {eyebrow && <div className="eyebrow">{eyebrow}</div>}
        <h1>{title}</h1>
        {subtitle && <p>{subtitle}</p>}
      </div>
      <div className="title-actions">{children}</div>
    </div>
  );
}
export function DataTable({ columns, rows, empty }) {
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c.key}>{c.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={row.id ?? i}>
              {columns.map((c) => (
                <td key={c.key}>{c.render ? c.render(row) : row[c.key]}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <Empty>{empty || "No records found."}</Empty>}
    </div>
  );
}
export function Invoice({ sale, business, onClose }) {
  const [error, setError] = useState("");
  const details = sale.invoice_details || {};
  async function download() {
    try {
      await downloadFile(`sales/${sale.id}/invoice-pdf/`, sale.invoice_number + ".pdf");
    } catch (e) {
      setError(e.message);
    }
  }
  async function printInvoice() {
    const popup = window.open("", "_blank");
    if (!popup) {
      setError("Allow pop-ups to print the invoice.");
      return;
    }
    try {
      const response = await fetch(`/api/sales/${sale.id}/invoice-print/`, {
        headers: { Authorization: `Token ${getToken()}` },
      });
      if (!response.ok) throw new Error("Unable to prepare the invoice for printing.");
      const url = URL.createObjectURL(new Blob([await response.text()], { type: "text/html" }));
      popup.onload = () => {
        popup.focus();
        popup.print();
        setTimeout(() => URL.revokeObjectURL(url), 60000);
      };
      popup.location.href = url;
    } catch (e) {
      popup.close();
      setError(e.message);
    }
  }
  return (
    <Modal title="Invoice" onClose={onClose}>
      <div className="invoice print-area">
        <div className="invoice-brand">
          {details.logo_data ? (
            <img
              src={details.logo_data}
              alt="Business logo"
              style={{ width: 38, height: 38, objectFit: "contain" }}
            />
          ) : (
            <Icon name="store" size={26} />
          )}
          <div>
            <strong>{details.business_name || business.name}</strong>
            <small>{details.address ?? business.address}</small>
          </div>
        </div>
        <div className="invoice-meta">
          <span>{sale.invoice_number}</span>
          <span>{day(sale.created_at)}</span>
        </div>
        <p>Customer: {sale.customer_name || "Walk-in"}</p>
        <DataTable
          columns={[
            { key: "product_name", label: "Item" },
            { key: "quantity", label: "Qty", render: (r) => qty(r.quantity) },
            { key: "subtotal", label: "Amount", render: (r) => fmt(r.subtotal) },
          ]}
          rows={sale.items}
        />
        <div className="totals">
          <div>
            <span>Subtotal</span>
            <b>{fmt(sale.subtotal)}</b>
          </div>
          <div>
            <span>Discount</span>
            <b>− {fmt(sale.discount)}</b>
          </div>
          <div>
            <span>Tax</span>
            <b>{fmt(sale.tax)}</b>
          </div>
          <div className="grand">
            <span>Total</span>
            <b>
              {details.currency || business.currency} {fmt(sale.total)}
            </b>
          </div>
        </div>
        <p>
          Payment: {sale.payment_method} · {sale.payment_status}
        </p>
        {details.footer && <p>{details.footer}</p>}
      </div>
      <ErrorBox error={error} />
      <div className="modal-actions no-print">
        <Button variant="secondary" onClick={onClose}>
          Close
        </Button>
        <Button variant="secondary" onClick={download}>
          Download PDF
        </Button>
        <Button icon="bill" onClick={printInvoice}>
          Print invoice
        </Button>
      </div>
    </Modal>
  );
}
