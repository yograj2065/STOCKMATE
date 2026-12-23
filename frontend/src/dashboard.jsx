import React, { lazy, Suspense, useState } from "react";
import { Icon } from "./icons";
const RevenueChart = lazy(() => import("./revenue-chart"));
import { Badge, Button, DataTable, Empty, PageTitle, day, fmt, localDate, qty } from "./ui";

export function DateRange({ range, setRange }) {
  const [preset, setPreset] = useState("week");
  function change(value) {
    setPreset(value);
    if (value === "today") setRange({ start: localDate(), end: localDate() });
    if (value === "week") setRange({ start: localDate(-6), end: localDate() });
    if (value === "month") setRange({ start: localDate(-29), end: localDate() });
    if (value === "calendar-week")
      setRange({ start: localDate(-((new Date().getDay() + 6) % 7)), end: localDate() });
    if (value === "calendar-month")
      setRange({ start: localDate(1 - new Date().getDate()), end: localDate() });
  }
  return (
    <div className="range-control">
      <Icon name="calendar" size={17} />
      <select value={preset} onChange={(e) => change(e.target.value)} aria-label="Date range">
        <option value="today">Today</option>
        <option value="week">Last 7 days</option>
        <option value="month">Last 30 days</option>
        <option value="custom">Custom range</option>
        <option value="calendar-week">This week</option>
        <option value="calendar-month">This month</option>
      </select>
      {preset === "custom" && (
        <>
          <input
            type="date"
            value={range.start}
            onChange={(e) => setRange({ ...range, start: e.target.value })}
          />
          <span>–</span>
          <input
            type="date"
            value={range.end}
            onChange={(e) => setRange({ ...range, end: e.target.value })}
          />
        </>
      )}
    </div>
  );
}

export function Dashboard({ data, business, range, setRange, navigate, openInvoice }) {
  const metrics = [
    [
      "Revenue",
      `${business.currency} ${fmt(data.revenue)}`,
      "wallet",
      "Revenue in selected period",
      "mint",
    ],
    ["Sales", qty(data.sale_count), "bill", "Completed transactions", "blue"],
    ["Active products", qty(data.product_count), "box", "Currently in catalogue", "sand"],
    ["Low stock", qty(data.low_stock_count), "alert", "Products to review", "rose"],
  ];
  return (
    <>
      <PageTitle
        eyebrow="WORKSPACE OVERVIEW"
        title="Overview"
        subtitle="Your inventory and sales at a glance."
      >
        <DateRange range={range} setRange={setRange} />
      </PageTitle>
      <div className="metric-grid">
        {metrics.map(([label, value, icon, note, tone]) => (
          <div className="metric-card" key={label}>
            <div className="metric-top">
              <span>{label}</span>
              <span className={`metric-icon ${tone}`}>
                <Icon name={icon} />
              </span>
            </div>
            <strong>{value}</strong>
            <small>{note}</small>
          </div>
        ))}
      </div>
      <div className="dashboard-grid">
        <section className="panel chart-panel">
          <div className="panel-heading">
            <div>
              <h2>Revenue trend</h2>
              <p>Daily sales value · {business.currency}</p>
            </div>
            <span className="legend">
              <i />
              Revenue
            </span>
          </div>
          <Suspense fallback={<div className="loading">Loading chart…</div>}>
            <RevenueChart
              data={data.daily_sales || []}
              currency={business.currency}
              range={range}
            />
          </Suspense>
        </section>
        <section className="panel stock-panel">
          <div className="panel-heading">
            <div>
              <h2>Stock alerts</h2>
              <p>At or below minimum level</p>
            </div>
            <span className="metric-icon rose">
              <Icon name="alert" size={18} />
            </span>
          </div>
          <div className="alert-list">
            {data.low_stock?.length ? (
              data.low_stock.map((p) => (
                <div className="alert-row" key={p.id}>
                  <span className="product-tile">
                    <Icon name="box" size={17} />
                  </span>
                  <div>
                    <b>{p.name}</b>
                    <small>{p.code}</small>
                  </div>
                  <Badge tone="amber">
                    {qty(p.stock)} {p.unit}
                  </Badge>
                </div>
              ))
            ) : (
              <Empty>No low-stock products.</Empty>
            )}
          </div>
          <Button variant="text" icon="arrow" onClick={() => navigate("Products")}>
            View inventory
          </Button>
        </section>
      </div>
      <section className="panel recent-panel">
        <div className="panel-heading">
          <div>
            <h2>Recent sales</h2>
            <p>Latest transactions in this period</p>
          </div>
          <Button variant="secondary" onClick={() => navigate("Reports")}>
            View reports <Icon name="arrow" size={15} />
          </Button>
        </div>
        <DataTable
          rows={data.recent_sales || []}
          columns={[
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
              label: "Amount",
              render: (r) => (
                <b>
                  {business.currency} {fmt(r.total)}
                </b>
              ),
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
          ]}
        />
      </section>
    </>
  );
}
