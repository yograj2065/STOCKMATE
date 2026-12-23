import React, { useState } from "react";
import { api, downloadFile } from "./api";
import {
  Badge,
  Button,
  DataTable,
  ErrorBox,
  Field,
  Modal,
  PageTitle,
  day,
  fmt,
  localDate,
  qty,
} from "./ui";
import { DateRange } from "./dashboard";
import { useResource } from "./records";

export function ReportsPage({ business, openInvoice }) {
  const [range, setRange] = useState({ start: localDate(-6), end: localDate() }),
    [tab, setTab] = useState("Sales");
  const [exportError, setExportError] = useState("");
  const query = `?start=${range.start}&end=${range.end}`;
  const summary = useResource("dashboard/" + query),
    sales = useResource("sales/" + query),
    purchases = useResource("purchases/" + query);
  const inventory = useResource("reports/inventory/" + query),
    products = useResource("reports/products/" + query);
  const rows =
    { Sales: sales, Purchases: purchases, Inventory: inventory, "Product sales": products }[tab]
      .data || [];
  async function exportRows() {
    const kind = {
      Sales: "sales",
      Purchases: "purchases",
      Inventory: "inventory",
      "Product sales": "products",
    }[tab];
    setExportError("");
    try {
      await downloadFile(`reports/export/${kind}/${query}`, `stockmate-${kind}.csv`);
    } catch (e) {
      setExportError(e.message);
    }
  }
  return (
    <>
      <PageTitle
        eyebrow="BUSINESS INSIGHTS"
        title="Reports"
        subtitle="Review confirmed transactions for a selected period."
      >
        <DateRange range={range} setRange={setRange} />
      </PageTitle>
      <ErrorBox
        error={
          exportError ||
          summary.error ||
          sales.error ||
          purchases.error ||
          inventory.error ||
          products.error
        }
      />
      <div className="metric-grid three">
        {[
          ["Sales revenue", business.currency + " " + fmt(summary.data?.revenue)],
          ["Transactions", qty(summary.data?.sale_count)],
          ["Purchase value", business.currency + " " + fmt(summary.data?.purchase_total)],
        ].map(([k, v]) => (
          <div className="metric-card" key={k}>
            <span className="muted">{k}</span>
            <strong>{v}</strong>
          </div>
        ))}
      </div>
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Report records</h2>
            <p>Sales and purchases show the latest 500. CSV exports include the full period.</p>
          </div>
          <Button variant="secondary" onClick={exportRows} disabled={!rows.length}>
            Export CSV
          </Button>
        </div>
        <div className="tabs">
          {["Sales", "Purchases", "Inventory", "Product sales"].map((t) => (
            <button key={t} className={tab === t ? "selected" : ""} onClick={() => setTab(t)}>
              {t}
            </button>
          ))}
        </div>
        {tab === "Inventory" && (
          <p className="muted">Current balances and movements during the selected period.</p>
        )}
        {tab === "Product sales" && (
          <p className="muted">Gross line value before bill-level discounts and tax.</p>
        )}
        <DataTable
          rows={rows}
          columns={
            tab === "Sales"
              ? [
                  {
                    key: "invoice_number",
                    label: "Invoice",
                    render: (r) => (
                      <button className="link-btn" onClick={() => openInvoice(r)}>
                        {r.invoice_number}
                      </button>
                    ),
                  },
                  {
                    key: "customer_name",
                    label: "Customer",
                    render: (r) => r.customer_name || "Walk-in",
                  },
                  { key: "created_at", label: "Date", render: (r) => day(r.created_at) },
                  {
                    key: "total",
                    label: "Total",
                    render: (r) => business.currency + " " + fmt(r.total),
                  },
                  {
                    key: "payment_status",
                    label: "Status",
                    render: (r) => (
                      <Badge tone={r.payment_status === "paid" ? "green" : "amber"}>
                        {r.payment_status}
                      </Badge>
                    ),
                  },
                ]
              : tab === "Purchases"
                ? [
                    { key: "id", label: "Receipt" },
                    { key: "supplier_name", label: "Supplier" },
                    { key: "created_at", label: "Date", render: (r) => day(r.created_at) },
                    {
                      key: "total",
                      label: "Total",
                      render: (r) => business.currency + " " + fmt(r.total),
                    },
                  ]
                : tab === "Inventory"
                  ? [
                      { key: "name", label: "Product" },
                      {
                        key: "current_stock",
                        label: "Current",
                        render: (r) => qty(r.current_stock) + " " + r.unit,
                      },
                      { key: "minimum_stock", label: "Minimum" },
                      { key: "purchased", label: "Received" },
                      { key: "sold", label: "Sold" },
                      { key: "adjusted", label: "Adjusted" },
                      {
                        key: "low_stock",
                        label: "Status",
                        render: (r) => (
                          <Badge tone={r.low_stock ? "amber" : "green"}>
                            {r.low_stock ? "Low stock" : "OK"}
                          </Badge>
                        ),
                      },
                    ]
                  : [
                      { key: "name", label: "Product" },
                      { key: "quantity", label: "Quantity", render: (r) => qty(r.quantity) },
                      {
                        key: "gross",
                        label: "Gross value",
                        render: (r) => business.currency + " " + fmt(r.gross),
                      },
                    ]
          }
        />
      </section>
    </>
  );
}
export function MovementsPage() {
  const [range, setRange] = useState({ start: localDate(-6), end: localDate() });
  const { data, error, loading } = useResource(`movements/?start=${range.start}&end=${range.end}`);
  return (
    <>
      <PageTitle
        eyebrow="INVENTORY AUDIT"
        title="Stock history"
        subtitle="Trace purchases, sales and manual adjustments."
      >
        <DateRange range={range} setRange={setRange} />
      </PageTitle>
      <section className="panel">
        <ErrorBox error={error} />
        {loading ? (
          <div className="loading">Loading movements…</div>
        ) : (
          <DataTable
            rows={data || []}
            columns={[
              { key: "product_name", label: "Product", render: (r) => <b>{r.product_name}</b> },
              {
                key: "kind",
                label: "Type",
                render: (r) => <Badge tone={r.kind === "sale" ? "blue" : "green"}>{r.kind}</Badge>,
              },
              {
                key: "quantity_change",
                label: "Change",
                render: (r) => (Number(r.quantity_change) > 0 ? "+" : "") + qty(r.quantity_change),
              },
              { key: "reference", label: "Reference" },
              { key: "username", label: "User" },
              { key: "created_at", label: "Date", render: (r) => day(r.created_at) },
            ]}
          />
        )}
      </section>
    </>
  );
}
export function SettingsPage({ business, onBusiness, notify }) {
  const [form, setForm] = useState(business),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    try {
      const b = await api("business/", { method: "PATCH", body: form });
      setForm(b);
      onBusiness(b);
      notify("Business settings saved.");
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  function logo(file) {
    setError("");
    if (!file) return;
    if (!["image/png", "image/jpeg"].includes(file.type) || file.size > 200000) {
      setError("Choose a PNG or JPEG smaller than 200 KB.");
      return;
    }
    const reader = new FileReader();
    reader.onload = () => setForm((f) => ({ ...f, logo_data: reader.result }));
    reader.onerror = () => setError("Unable to read the logo.");
    reader.readAsDataURL(file);
  }
  return (
    <>
      <PageTitle
        eyebrow="WORKSPACE SETTINGS"
        title="Business settings"
        subtitle="Configure your business profile and invoice defaults."
      />
      <section className="panel settings-panel">
        <div className="panel-heading">
          <div>
            <h2>Business profile</h2>
            <p>These details appear on new invoices.</p>
          </div>
        </div>
        <form onSubmit={submit}>
          <ErrorBox error={error} />
          <div className="form-grid">
            {[
              ["name", "Business name"],
              ["business_type", "Business type"],
              ["address", "Address"],
              ["phone", "Phone"],
              ["email", "Email"],
              ["currency", "Currency code"],
              ["tax_rate", "Tax rate (%)"],
              ["invoice_prefix", "Invoice prefix"],
              ["invoice_footer", "Invoice footer"],
            ].map(([k, l]) => (
              <Field key={k} label={l}>
                <input
                  required={["name", "currency", "tax_rate", "invoice_prefix"].includes(k)}
                  type={k === "tax_rate" ? "number" : k === "email" ? "email" : "text"}
                  min={k === "tax_rate" ? "0" : undefined}
                  max={k === "tax_rate" ? "100" : undefined}
                  step={k === "tax_rate" ? ".01" : undefined}
                  value={form[k] ?? ""}
                  onChange={(e) => setForm({ ...form, [k]: e.target.value })}
                />
              </Field>
            ))}
          </div>
          <Field label="Invoice logo" hint="PNG or JPEG, up to 200 KB">
            <input
              type="file"
              accept="image/png,image/jpeg"
              onChange={(e) => logo(e.target.files[0])}
            />
          </Field>
          {form.logo_data && (
            <div className="flex flex-wrap items-center gap-3">
              <img
                src={form.logo_data}
                alt="Business logo preview"
                style={{ width: 48, height: 48, objectFit: "contain" }}
              />
              <Button
                type="button"
                variant="secondary"
                onClick={() => setForm((f) => ({ ...f, logo_data: "" }))}
              >
                Remove logo
              </Button>
            </div>
          )}
          <div className="modal-actions">
            <Button disabled={busy}>Save settings</Button>
          </div>
        </form>
      </section>
    </>
  );
}
export function TeamPage({ notify, business }) {
  const [revision, setRevision] = useState(0),
    [open, setOpen] = useState(false),
    [form, setForm] = useState({ username: "", name: "", email: "", password: "", role: "staff" }),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState(null);
  const resource = useResource("staff/", revision);
  const activity = useResource("activity/", revision);
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    try {
      await api("staff/", { method: "POST", body: form });
      setOpen(false);
      setRevision((r) => r + 1);
      setForm({ username: "", name: "", email: "", password: "", role: "staff" });
      notify("Team member created.");
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <PageTitle eyebrow="ACCESS MANAGEMENT" title="Team" subtitle="Manage users in your business.">
        <Button
          icon="plus"
          onClick={() => {
            setError("");
            setOpen(true);
          }}
        >
          Add member
        </Button>
      </PageTitle>
      <section className="panel">
        <ErrorBox error={resource.error} />
        <DataTable
          rows={resource.data || []}
          columns={[
            { key: "username", label: "Username" },
            { key: "name", label: "Name" },
            { key: "role", label: "Role", render: (r) => <Badge tone="blue">{r.role}</Badge> },
            {
              key: "active",
              label: "Status",
              render: (r) => (
                <Badge tone={r.active ? "green" : "gray"}>{r.active ? "Active" : "Inactive"}</Badge>
              ),
            },
            {
              key: "edit",
              label: "Actions",
              render: (r) => (
                <button className="link-btn" onClick={() => setEditing(r)}>
                  Edit
                </button>
              ),
            },
          ]}
        />
      </section>
      <section className="panel" style={{ marginTop: 20 }}>
        <div className="panel-heading">
          <div>
            <h2>Activity log</h2>
            <p>Recent account and business actions.</p>
          </div>
        </div>
        <ErrorBox error={activity.error} />
        <DataTable
          rows={activity.data || []}
          columns={[
            { key: "username", label: "User" },
            { key: "action", label: "Action" },
            { key: "reference", label: "Reference" },
            { key: "created_at", label: "Date", render: (r) => day(r.created_at) },
          ]}
        />
      </section>
      {editing && (
        <EditMember
          member={editing}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            setRevision((r) => r + 1);
            notify("Team member updated.");
          }}
        />
      )}
      {open && (
        <Modal title="Add team member" onClose={() => setOpen(false)}>
          <form onSubmit={submit}>
            <ErrorBox error={error} />
            <p className="muted">
              Business code <strong>{business.code}</strong> · Assigned automatically
            </p>
            {["username", "name", "email", "password"].map((k) => (
              <Field key={k} label={k[0].toUpperCase() + k.slice(1)}>
                <input
                  required={k === "username" || k === "password"}
                  type={k === "password" ? "password" : k === "email" ? "email" : "text"}
                  minLength={k === "password" ? 8 : undefined}
                  value={form[k]}
                  onChange={(e) => setForm({ ...form, [k]: e.target.value })}
                />
              </Field>
            ))}
            <Field label="Role">
              <select
                value={form.role}
                onChange={(e) => setForm({ ...form, role: e.target.value })}
              >
                <option value="staff">Cashier</option>
                <option value="admin">Administrator</option>
              </select>
            </Field>
            <div className="modal-actions">
              <Button disabled={busy}>Create account</Button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}

function EditMember({ member, onClose, onSaved }) {
  const [form, setForm] = useState({
      name: member.name,
      email: member.email || "",
      role: member.role,
      active: member.active,
      password: "",
    }),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const data = { name: form.name, email: form.email };
    if (form.role !== member.role) data.role = form.role;
    if (form.active !== member.active) data.active = form.active;
    if (form.password) data.password = form.password;
    try {
      await api(`staff/${member.id}/`, { method: "PATCH", body: data });
      onSaved();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal title={`Edit ${member.username}`} onClose={onClose}>
      <form onSubmit={submit}>
        <ErrorBox error={error} />
        <Field label="Name">
          <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
        </Field>
        <Field label="Email">
          <input
            type="email"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
          />
        </Field>
        <Field label="Role">
          <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
            <option value="staff">Cashier</option>
            <option value="admin">Administrator</option>
          </select>
        </Field>
        <Field label="Account active">
          <input
            type="checkbox"
            checked={form.active}
            onChange={(e) => setForm({ ...form, active: e.target.checked })}
          />
        </Field>
        <Field label="New password (optional)">
          <input
            type="password"
            autoComplete="new-password"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
          />
        </Field>
        <div className="modal-actions">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button disabled={busy}>Save changes</Button>
        </div>
      </form>
    </Modal>
  );
}
