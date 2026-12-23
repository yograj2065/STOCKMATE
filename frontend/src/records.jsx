import React, { useEffect, useMemo, useState } from "react";
import { api } from "./api";
import { Icon } from "./icons";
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
  qty,
  localDate,
} from "./ui";
import { DateRange } from "./dashboard";

export function useResource(path, revision = 0) {
  const [data, setData] = useState(null),
    [error, setError] = useState(""),
    [loading, setLoading] = useState(true);
  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    api(path)
      .then((d) => {
        if (active) setData(d);
      })
      .catch((e) => {
        if (active) setError(e.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [path, revision]);
  return { data, error, loading };
}

const configs = {
  Products: {
    path: "products/",
    singular: "product",
    icon: "box",
    fields: [
      ["name", "Product name", "text"],
      ["code", "Product code", "text"],
      ["category", "Category", "category"],
      ["unit", "Unit", "text"],
      ["cost", "Purchase price", "number"],
      ["price", "Selling price", "number"],
      ["minimum_stock", "Minimum stock", "number"],
      ["active", "Active", "checkbox"],
    ],
  },
  Customers: {
    path: "customers/",
    singular: "customer",
    icon: "users",
    fields: [
      ["name", "Name", "text"],
      ["phone", "Phone", "text"],
      ["address", "Address", "text"],
    ],
  },
  Suppliers: {
    path: "suppliers/",
    singular: "supplier",
    icon: "truck",
    fields: [
      ["name", "Supplier name", "text"],
      ["phone", "Phone", "text"],
      ["address", "Address", "text"],
    ],
  },
};
function RecordForm({ config, initial, categories, onClose, onSaved }) {
  const [form, setForm] = useState(
    initial || { unit: "pcs", cost: "0", price: "", minimum_stock: "5", active: true }
  );
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const change = (key, value) => setForm((f) => ({ ...f, [key]: value }));
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const payload = {};
    config.fields.forEach(([k, , type]) => {
      payload[k] = type === "category" ? (form[k] ? Number(form[k]) : null) : (form[k] ?? "");
    });
    try {
      await api(config.path + (initial ? initial.id + "/" : ""), {
        method: initial ? "PATCH" : "POST",
        body: payload,
      });
      onSaved();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal
      title={`${initial ? "Edit" : "Add"} ${config.singular}`}
      onClose={onClose}
      wide={config.singular === "product"}
    >
      <form onSubmit={submit}>
        <ErrorBox error={error} />
        <div className="form-grid">
          {config.fields.map(([k, label, type]) => (
            <Field key={k} label={label}>
              {type === "category" ? (
                <select value={form[k] ?? ""} onChange={(e) => change(k, e.target.value)}>
                  <option value="">Uncategorized</option>
                  {categories
                    .filter((c) => c.active || c.id === form[k])
                    .map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                        {!c.active ? " (inactive)" : ""}
                      </option>
                    ))}
                </select>
              ) : type === "checkbox" ? (
                <input
                  type="checkbox"
                  checked={!!form[k]}
                  onChange={(e) => change(k, e.target.checked)}
                />
              ) : (
                <input
                  required={k === "name" || k === "code" || k === "price" || k === "unit"}
                  type={type}
                  min={type === "number" ? "0" : undefined}
                  step={type === "number" ? "0.001" : undefined}
                  value={form[k] ?? ""}
                  onChange={(e) => change(k, e.target.value)}
                />
              )}
            </Field>
          ))}
        </div>
        <div className="modal-actions">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button disabled={busy}>{busy ? "Saving…" : "Save changes"}</Button>
        </div>
      </form>
    </Modal>
  );
}
function CategoryForm({ categories, onClose, onSaved }) {
  const [name, setName] = useState(""),
    [description, setDescription] = useState(""),
    [error, setError] = useState(""),
    [editing, setEditing] = useState(null);
  async function submit(e) {
    e.preventDefault();
    try {
      await api(editing ? `categories/${editing.id}/` : "categories/", {
        method: editing ? "PATCH" : "POST",
        body: { name, description, active: editing ? editing.active : true },
      });
      onSaved();
    } catch (e) {
      setError(e.message);
    }
  }
  return (
    <Modal title="Product categories" onClose={onClose}>
      <ErrorBox error={error} />
      <form onSubmit={submit}>
        <Field label={editing ? "Category name" : "New category"}>
          <input required value={name} onChange={(e) => setName(e.target.value)} />
        </Field>
        {editing && (
          <Field label="Active">
            <input
              type="checkbox"
              checked={editing.active}
              onChange={(e) => setEditing({ ...editing, active: e.target.checked })}
            />
          </Field>
        )}
        <Field label="Description (optional)">
          <input
            maxLength={250}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
        </Field>
        <div className="modal-actions">
          {editing && (
            <Button
              type="button"
              variant="secondary"
              onClick={() => {
                setEditing(null);
                setName("");
                setDescription("");
              }}
            >
              Cancel edit
            </Button>
          )}
          <Button>{editing ? "Save category" : "Add category"}</Button>
        </div>
      </form>
      <div className="category-list">
        {categories.map((c) => (
          <button
            key={c.id}
            className="link-btn"
            onClick={() => {
              setEditing(c);
              setName(c.name);
              setDescription(c.description || "");
            }}
          >
            {c.name}
            {!c.active ? " (inactive)" : ""} · Edit
          </button>
        ))}
      </div>
    </Modal>
  );
}
function AdjustForm({ product, onClose, onSaved }) {
  const [change, setChange] = useState(""),
    [reason, setReason] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    try {
      await api("adjustments/", {
        method: "POST",
        body: { product_id: product.id, quantity_change: change, reason },
      });
      onSaved();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal title={`Adjust ${product.name}`} onClose={onClose}>
      <form onSubmit={submit}>
        <ErrorBox error={error} />
        <p className="muted">
          Current balance: {qty(product.stock)} {product.unit}. Use a negative quantity to reduce
          stock.
        </p>
        <Field label="Quantity change">
          <input
            type="number"
            step=".001"
            required
            value={change}
            onChange={(e) => setChange(e.target.value)}
          />
        </Field>
        <Field label="Reason">
          <input
            required
            maxLength="250"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
          />
        </Field>
        <div className="modal-actions">
          <Button disabled={busy}>Save adjustment</Button>
        </div>
      </form>
    </Modal>
  );
}
export function RecordsPage({ type, admin, business, notify }) {
  const config = configs[type],
    [revision, setRevision] = useState(0),
    [search, setSearch] = useState(""),
    [modal, setModal] = useState(null);
  const { data = [], error, loading } = useResource(config.path, revision);
  const cats = useResource(type === "Products" ? "categories/" : "categories/", revision);
  const rows = useMemo(
    () =>
      (data || []).filter((r) =>
        Object.values(r).some((v) =>
          String(v ?? "")
            .toLowerCase()
            .includes(search.toLowerCase())
        )
      ),
    [data, search]
  );
  const saved = () => {
    setModal(null);
    setRevision((r) => r + 1);
    notify("Changes saved.");
  };
  const columns =
    type === "Products"
      ? [
          {
            key: "name",
            label: "Product",
            render: (r) => (
              <div className="name-cell">
                <span className="product-tile">
                  <Icon name="box" size={17} />
                </span>
                <div>
                  <b>{r.name}</b>
                  <small>{r.code}</small>
                </div>
              </div>
            ),
          },
          { key: "category_name", label: "Category", render: (r) => r.category_name || "—" },
          { key: "price", label: "Price", render: (r) => `${business.currency} ${fmt(r.price)}` },
          {
            key: "stock",
            label: "Stock",
            render: (r) => (
              <span>
                {qty(r.stock)} {r.unit}
              </span>
            ),
          },
          {
            key: "status",
            label: "Status",
            render: (r) => (
              <Badge
                tone={
                  !r.active
                    ? "gray"
                    : Number(r.stock) <= Number(r.minimum_stock)
                      ? "amber"
                      : "green"
                }
              >
                {!r.active
                  ? "Inactive"
                  : Number(r.stock) <= Number(r.minimum_stock)
                    ? "Low stock"
                    : "In stock"}
              </Badge>
            ),
          },
        ]
      : [
          { key: "name", label: "Name", render: (r) => <b>{r.name}</b> },
          { key: "phone", label: "Phone", render: (r) => r.phone || "—" },
          { key: "address", label: "Address", render: (r) => r.address || "—" },
        ];
  if (admin || type === "Customers")
    columns.push({
      key: "actions",
      label: "Actions",
      render: (r) => (
        <div className="row-actions">
          <button className="link-btn" onClick={() => setModal({ kind: "edit", row: r })}>
            Edit
          </button>
          {type === "Products" && admin && (
            <button className="link-btn" onClick={() => setModal({ kind: "adjust", row: r })}>
              Adjust
            </button>
          )}
        </div>
      ),
    });
  return (
    <>
      <PageTitle
        eyebrow="RECORD MANAGEMENT"
        title={type}
        subtitle={
          type === "Products"
            ? "Manage your catalogue, pricing and stock levels."
            : `Manage ${type.toLowerCase()} and contact details.`
        }
      >
        {type === "Products" && admin && (
          <Button variant="secondary" icon="tag" onClick={() => setModal({ kind: "categories" })}>
            Categories
          </Button>
        )}
        {(admin || type === "Customers") && (
          <Button icon="plus" onClick={() => setModal({ kind: "edit" })}>
            Add {config.singular}
          </Button>
        )}
      </PageTitle>
      <section className="panel">
        <div className="table-toolbar">
          <div className="search-box">
            <Icon name="search" size={18} />
            <input
              placeholder={`Search ${type.toLowerCase()}…`}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <span className="muted">{rows.length} records</span>
        </div>
        <ErrorBox error={error} />
        {loading ? (
          <div className="loading">Loading records…</div>
        ) : (
          <DataTable columns={columns} rows={rows} />
        )}
      </section>
      {modal?.kind === "edit" && (
        <RecordForm
          config={config}
          initial={modal.row}
          categories={cats.data || []}
          onClose={() => setModal(null)}
          onSaved={saved}
        />
      )}
      {modal?.kind === "categories" && (
        <CategoryForm categories={cats.data || []} onClose={() => setModal(null)} onSaved={saved} />
      )}
      {modal?.kind === "adjust" && (
        <AdjustForm product={modal.row} onClose={() => setModal(null)} onSaved={saved} />
      )}
    </>
  );
}

function SettlementModal({ sale, purchase, onClose, onSaved }) {
  const [method, setMethod] = useState(
      sale.payment_method === "unrecorded" ? "cash" : sale.payment_method
    ),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api(`${purchase ? "purchases" : "sales"}/${sale.id}/settle/`, {
        method: "POST",
        body: { payment_method: method },
      });
      onSaved();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal
      title={`Record payment · ${purchase ? "PUR-" + sale.id : sale.invoice_number}`}
      onClose={onClose}
    >
      <form onSubmit={submit}>
        <ErrorBox error={error} />
        <Field label="Payment method">
          <select value={method} onChange={(e) => setMethod(e.target.value)}>
            <option value="cash">Cash</option>
            <option value="card">Card</option>
            <option value="other">Other</option>
          </select>
        </Field>
        <div className="modal-actions">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button disabled={busy}>{busy ? "Saving…" : "Mark as paid"}</Button>
        </div>
      </form>
    </Modal>
  );
}

export function TransactionPage({ kind, business, notify, openInvoice }) {
  const purchase = kind === "Purchases",
    [revision, setRevision] = useState(0),
    [lines, setLines] = useState([]),
    [search, setSearch] = useState("");
  const [party, setParty] = useState(""),
    [discount, setDiscount] = useState("0"),
    [discountType, setDiscountType] = useState("fixed"),
    [method, setMethod] = useState("cash"),
    [payment, setPayment] = useState(purchase ? "pending" : "paid");
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [requestId, setRequestId] = useState(() => crypto.randomUUID());
  const [settlement, setSettlement] = useState(null);
  const products = useResource("products/", revision),
    parties = useResource(purchase ? "suppliers/" : "customers/", revision);
  const history = useResource(purchase ? "purchases/" : "sales/", revision);
  const resetId = () => setRequestId(crypto.randomUUID());
  const available = (products.data || []).filter(
    (p) => p.active && (p.name + " " + p.code).toLowerCase().includes(search.toLowerCase())
  );
  function add(p) {
    setLines((old) =>
      old.some((l) => l.product.id === p.id)
        ? old
        : [...old, { product: p, quantity: "1", unit_cost: p.cost }]
    );
    setSearch("");
    resetId();
  }
  function edit(id, key, value) {
    setLines((old) => old.map((l) => (l.product.id === id ? { ...l, [key]: value } : l)));
    resetId();
  }
  const subtotal = lines.reduce(
    (a, l) => a + Number(l.quantity || 0) * Number(purchase ? l.unit_cost : l.product.price),
    0
  );
  const disc = purchase
      ? 0
      : discountType === "percent"
        ? (subtotal * Number(discount || 0)) / 100
        : Number(discount || 0),
    tax = purchase ? 0 : (Math.max(0, subtotal - disc) * Number(business.tax_rate)) / 100;
  function completed(result) {
    setLines([]);
    setParty("");
    setDiscount("0");
    resetId();
    setRevision((r) => r + 1);
    setError("");
    notify(purchase ? "Purchase received." : "Sale confirmed.");
    if (!purchase) openInvoice(result);
  }
  async function checkStatus() {
    setBusy(true);
    try {
      const result = await api(
        `${purchase ? "purchases" : "sales"}/request-status/?request_id=${requestId}`
      );
      if (result.found) completed(purchase ? result.purchase : result.sale);
      else setError("No confirmed transaction found. You can retry this unchanged form.");
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  async function submit(e) {
    e.preventDefault();
    setError("");
    if (!lines.length) {
      setError("Add at least one product.");
      return;
    }
    if (purchase && !party) {
      setError("Select a supplier.");
      return;
    }
    setBusy(true);
    const items = lines.map((l) => ({
      product_id: l.product.id,
      quantity: l.quantity,
      ...(purchase ? { unit_cost: l.unit_cost } : {}),
    }));
    const body = {
      request_id: requestId,
      items,
      payment_method: method,
      payment_status: payment,
      ...(purchase
        ? { supplier_id: Number(party) }
        : { customer_id: party ? Number(party) : null, discount, discount_type: discountType }),
    };
    try {
      const result = await api(purchase ? "purchases/" : "sales/", { method: "POST", body });
      completed(result);
    } catch (e) {
      setError(e.message + " If the connection was interrupted, retry without changing the form.");
    } finally {
      setBusy(false);
    }
  }
  const [tab, setTab] = useState("new");
  return (
    <>
      <PageTitle
        eyebrow={purchase ? "INBOUND INVENTORY" : "POINT OF SALE"}
        title={purchase ? "Purchases" : "Billing"}
        subtitle={
          purchase
            ? "Receive supplier deliveries into stock."
            : "Create a bill and update inventory in one step."
        }
      />
      <div className="tabs">
        <button className={tab === "new" ? "selected" : ""} onClick={() => setTab("new")}>
          {purchase ? "Receive purchase" : "New bill"}
        </button>
        <button className={tab === "history" ? "selected" : ""} onClick={() => setTab("history")}>
          History
        </button>
      </div>
      {tab === "new" ? (
        <form onSubmit={submit}>
          <ErrorBox error={error || products.error || parties.error} />
          {error && lines.length > 0 && (
            <Button type="button" variant="secondary" disabled={busy} onClick={checkStatus}>
              Check transaction status
            </Button>
          )}
          <div className="transaction-grid">
            <section className="panel">
              <div className="panel-heading">
                <div>
                  <h2>Select products</h2>
                  <p>Search the active catalogue</p>
                </div>
              </div>
              <div className="search-box">
                <Icon name="search" size={18} />
                <input
                  placeholder="Search name or scan code…"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      const match = (products.data || []).find(
                        (p) => p.active && p.code.toLowerCase() === search.trim().toLowerCase()
                      );
                      if (match && (purchase || Number(match.stock) > 0)) add(match);
                    }
                  }}
                />
              </div>
              <div className="product-picker">
                {available.map((p) => (
                  <button
                    type="button"
                    className="pick-row"
                    key={p.id}
                    onClick={() => add(p)}
                    disabled={
                      lines.some((l) => l.product.id === p.id) ||
                      (!purchase && Number(p.stock) <= 0)
                    }
                  >
                    <span className="product-tile">
                      <Icon name="box" size={17} />
                    </span>
                    <span>
                      <b>{p.name}</b>
                      <small>
                        {p.code} · {qty(p.stock)} {p.unit} available
                      </small>
                    </span>
                    <strong>
                      {business.currency} {fmt(p.price)}
                    </strong>
                    <Icon name="plus" size={17} />
                  </button>
                ))}
              </div>
            </section>
            <section className="panel">
              <div className="panel-heading">
                <div>
                  <h2>{purchase ? "Purchase receipt" : "Bill summary"}</h2>
                  <p>{lines.length} line items</p>
                </div>
              </div>
              <Field label={purchase ? "Supplier" : "Customer (optional)"}>
                <select
                  value={party}
                  required={purchase}
                  onChange={(e) => {
                    setParty(e.target.value);
                    resetId();
                  }}
                >
                  <option value="">{purchase ? "Select supplier" : "Walk-in customer"}</option>
                  {(parties.data || []).map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              </Field>
              {!lines.length && <div className="empty">Select a product to begin.</div>}
              {lines.map((l) => (
                <div className="cart-line" key={l.product.id}>
                  <div className="cart-line-head">
                    <b>{l.product.name}</b>
                    <button
                      type="button"
                      className="icon-btn"
                      aria-label="Remove item"
                      onClick={() => {
                        setLines((a) => a.filter((x) => x !== l));
                        resetId();
                      }}
                    >
                      <Icon name="close" size={16} />
                    </button>
                  </div>
                  <div className="cart-inputs">
                    <Field label="Quantity">
                      <input
                        type="number"
                        min=".001"
                        step=".001"
                        required
                        value={l.quantity}
                        onChange={(e) => edit(l.product.id, "quantity", e.target.value)}
                      />
                    </Field>
                    {purchase ? (
                      <Field label="Unit cost">
                        <input
                          type="number"
                          min="0"
                          step=".01"
                          required
                          value={l.unit_cost}
                          onChange={(e) => edit(l.product.id, "unit_cost", e.target.value)}
                        />
                      </Field>
                    ) : (
                      <span className="muted">
                        {fmt(l.product.price)} / {l.product.unit}
                      </span>
                    )}
                  </div>
                </div>
              ))}
              {!purchase && (
                <>
                  <div className="form-grid">
                    <Field label="Discount type">
                      <select
                        value={discountType}
                        onChange={(e) => {
                          setDiscountType(e.target.value);
                          resetId();
                        }}
                      >
                        <option value="fixed">Fixed amount</option>
                        <option value="percent">Percentage</option>
                      </select>
                    </Field>
                    <Field label={discountType === "percent" ? "Discount (%)" : "Discount amount"}>
                      <input
                        type="number"
                        min="0"
                        max={discountType === "percent" ? 100 : undefined}
                        step=".01"
                        value={discount}
                        onChange={(e) => {
                          setDiscount(e.target.value);
                          resetId();
                        }}
                      />
                    </Field>
                  </div>
                  <div className="form-grid">
                    <Field label="Payment method">
                      <select
                        value={method}
                        onChange={(e) => {
                          setMethod(e.target.value);
                          resetId();
                        }}
                      >
                        <option value="cash">Cash</option>
                        <option value="card">Card</option>
                        <option value="other">Other</option>
                      </select>
                    </Field>
                    <Field label="Status">
                      <select
                        value={payment}
                        onChange={(e) => {
                          setPayment(e.target.value);
                          resetId();
                        }}
                      >
                        <option value="paid">Paid</option>
                        <option value="pending">Pending</option>
                      </select>
                    </Field>
                  </div>
                </>
              )}
              {purchase && (
                <div className="form-grid">
                  <Field label="Payment method">
                    <select
                      value={method}
                      onChange={(e) => {
                        setMethod(e.target.value);
                        resetId();
                      }}
                    >
                      <option value="cash">Cash</option>
                      <option value="card">Card</option>
                      <option value="other">Other</option>
                    </select>
                  </Field>
                  <Field label="Payment status">
                    <select
                      value={payment}
                      onChange={(e) => {
                        setPayment(e.target.value);
                        resetId();
                      }}
                    >
                      <option value="pending">Pending</option>
                      <option value="paid">Paid</option>
                    </select>
                  </Field>
                </div>
              )}
              <div className="totals">
                <div>
                  <span>Subtotal</span>
                  <b>{fmt(subtotal)}</b>
                </div>
                {!purchase && (
                  <>
                    <div>
                      <span>Discount</span>
                      <b>− {fmt(disc)}</b>
                    </div>
                    <div>
                      <span>Tax ({business.tax_rate}%)</span>
                      <b>{fmt(tax)}</b>
                    </div>
                  </>
                )}
                <div className="grand">
                  <span>Estimated total</span>
                  <b>
                    {business.currency} {fmt(subtotal - disc + tax)}
                  </b>
                </div>
              </div>
              <Button className="btn primary full" disabled={busy || !lines.length} icon="check">
                {busy ? "Processing…" : purchase ? "Confirm receipt" : "Confirm sale"}
              </Button>
              <small className="muted">Final totals are validated by the server.</small>
            </section>
          </div>
        </form>
      ) : (
        <section className="panel">
          <ErrorBox error={history.error} />
          <DataTable
            rows={history.data || []}
            columns={
              purchase
                ? [
                    { key: "id", label: "Receipt", render: (r) => `PUR-${r.id}` },
                    { key: "supplier_name", label: "Supplier" },
                    { key: "created_at", label: "Date", render: (r) => day(r.created_at) },
                    { key: "total", label: "Total", render: (r) => fmt(r.total) },
                    { key: "payment_status", label: "Status" },
                    {
                      key: "payment",
                      label: "Payment",
                      render: (r) =>
                        r.payment_status === "pending" || r.payment_status === "unrecorded" ? (
                          <button className="link-btn" onClick={() => setSettlement(r)}>
                            Record payment
                          </button>
                        ) : (
                          "—"
                        ),
                    },
                  ]
                : [
                    {
                      key: "invoice_number",
                      label: "Invoice",
                      render: (r) => (
                        <button className="link-btn" onClick={() => openInvoice(r)}>
                          {r.invoice_number}
                        </button>
                      ),
                    },
                    { key: "created_at", label: "Date", render: (r) => day(r.created_at) },
                    { key: "total", label: "Total", render: (r) => fmt(r.total) },
                    { key: "payment_status", label: "Status" },
                    {
                      key: "payment",
                      label: "Payment",
                      render: (r) =>
                        r.payment_status === "pending" ? (
                          <button className="link-btn" onClick={() => setSettlement(r)}>
                            Record payment
                          </button>
                        ) : (
                          "—"
                        ),
                    },
                  ]
            }
          />
        </section>
      )}
      {settlement && (
        <SettlementModal
          sale={settlement}
          purchase={purchase}
          onClose={() => setSettlement(null)}
          onSaved={() => {
            setSettlement(null);
            setRevision((r) => r + 1);
            notify("Payment recorded.");
          }}
        />
      )}
    </>
  );
}
