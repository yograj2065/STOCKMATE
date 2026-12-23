import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { api, getToken, setToken } from "./api";
import { Icon } from "./icons";
import { Button, ErrorBox, Field, Invoice, PageTitle, localDate } from "./ui";
import { Dashboard } from "./dashboard";
import { RecordsPage, TransactionPage, useResource } from "./records";
import { MovementsPage, ReportsPage, SettingsPage, TeamPage } from "./admin";
import "./styles.css";

const navigation = [
  ["Overview", "grid", "Workspace", true],
  ["Products", "box", "Workspace"],
  ["Billing", "bill", "Workspace"],
  ["Purchases", "truck", "Workspace", true],
  ["Customers", "users", "Workspace"],
  ["Suppliers", "store", "Workspace", true],
  ["Reports", "chart", "Insights", true],
  ["Stock history", "history", "Insights", true],
  ["Team", "users", "Management", true],
  ["Settings", "settings", "Management", true],
];
function Brand({ large = false }) {
  return (
    <div className={"brand " + (large ? "large" : "")}>
      <div className="brand-mark">
        <svg viewBox="0 0 40 40" fill="none" aria-hidden="true">
          <path d="m20 5 14 7.5L20 20 6 12.5 20 5Z" fill="#b7f3d7" />
          <path d="m6 17 14 7.5L34 17v5L20 30 6 22v-5Z" fill="#73d6ad" />
          <path d="m6 26 14 7.5L34 26v4.5L20 38 6 30.5V26Z" fill="#46b88b" />
        </svg>
      </div>
      <div>
        <strong>StockMate</strong>
        <small>Inventory workspace</small>
      </div>
    </div>
  );
}
function Login({ onLogin }) {
  const [businessCode, setBusinessCode] = useState("");
  useEffect(() => {
    localStorage.removeItem("stockmate_business_code");
  }, []);
  const [registered, setRegistered] = useState(null),
    [copied, setCopied] = useState(false);
  const [username, setUsername] = useState(""),
    [password, setPassword] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [register, setRegister] = useState(false),
    [businessName, setBusinessName] = useState(""),
    [name, setName] = useState(""),
    [email, setEmail] = useState("");
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const data = await api("login/", {
        method: "POST",
        body: { business_code: businessCode, username, password },
      });
      setToken(data.token);
      onLogin(data.user);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  async function createBusiness(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const data = await api("register/", {
        method: "POST",
        body: { business_name: businessName, name, email, username, password },
      });
      setRegistered(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  async function copyCode() {
    try {
      await navigator.clipboard.writeText(registered.user.business.code);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }
  if (registered)
    return (
      <div className="registration-result">
        <section className="registration-card">
          <Brand large />
          <div className="eyebrow">BUSINESS REGISTERED</div>
          <h1>Save your business code</h1>
          <p>
            Your code for <strong>{registered.user.business.name}</strong> was generated
            automatically. Use it with your username and password when you sign in.
          </p>
          <div className="registration-code" aria-label="Your business code">
            {registered.user.business.code}
          </div>
          <p>Share this code with your staff. You can also find it in the dashboard header.</p>
          <div className="row-actions">
            <Button variant="secondary" onClick={copyCode}>
              {copied ? "Copied" : "Copy code"}
            </Button>
            <Button
              className="btn primary"
              onClick={() => {
                setToken(registered.token);
                onLogin(registered.user);
              }}
            >
              Continue to dashboard
            </Button>
          </div>
        </section>
      </div>
    );
  return (
    <div className="login-layout">
      <div className="login-visual">
        <Brand large />
        <div className="login-art" aria-hidden="true">
          <svg viewBox="0 0 420 300" fill="none">
            <defs>
              <linearGradient id="tile" x1="0" y1="0" x2="1" y2="1">
                <stop stopColor="#a2e7c7" />
                <stop offset="1" stopColor="#4fb58f" />
              </linearGradient>
            </defs>
            {[0, 1, 2].map((n) => (
              <g key={n} transform={`translate(${n * 83},${n % 2 ? 38 : 0})`}>
                <path d="M42 82 111 44l70 38-70 39-69-39Z" fill="url(#tile)" />
                <path d="M42 82v73l69 39v-73L42 82Z" fill="#4ba583" />
                <path d="M111 121v73l70-39V82l-70 39Z" fill="#26785f" />
                <path d="m79 62 69 39 13-7-69-39-13 7Z" fill="#d4f5e2" opacity=".65" />
              </g>
            ))}
          </svg>
        </div>
        <div className="login-copy">
          <div className="eyebrow">RETAIL OPERATIONS</div>
          <h1>
            Inventory and billing
            <br />
            in one workspace.
          </h1>
          <p>
            Manage products, receive stock and create invoices with a consistent transaction
            history.
          </p>
        </div>
      </div>
      <div className="login-form">
        <div className="login-inner">
          <div className="eyebrow">SECURE WORKSPACE</div>
          <h1>{register ? "Register a business" : "Welcome back"}</h1>
          <p className="muted">
            {register
              ? "Create your business and administrator account."
              : "Sign in to your StockMate account."}
          </p>
          <form onSubmit={register ? createBusiness : submit}>
            <ErrorBox error={error} />
            {register && (
              <>
                <Field label="Business name">
                  <input
                    required
                    maxLength="160"
                    value={businessName}
                    onChange={(e) => setBusinessName(e.target.value)}
                  />
                </Field>
                <Field label="Administrator name">
                  <input
                    required
                    maxLength="150"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                </Field>
              </>
            )}
            {register && (
              <Field label="Administrator email (optional)">
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
              </Field>
            )}
            {!register && (
              <Field label="Business code">
                <input
                  required
                  inputMode="numeric"
                  pattern="[0-9]+"
                  value={businessCode}
                  onChange={(e) => setBusinessCode(e.target.value)}
                  placeholder="e.g. 101"
                />
              </Field>
            )}
            <Field label="Username">
              <input
                autoFocus
                autoComplete="username"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Enter your username"
              />
            </Field>
            <Field label="Password">
              <input
                autoComplete="current-password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
              />
            </Field>
            <Button className="btn primary full" disabled={busy} icon="arrow">
              {busy ? "Please wait…" : register ? "Create business" : "Sign in"}
            </Button>
          </form>
          <button
            className="link-btn"
            type="button"
            onClick={() => {
              setRegister(!register);
              setError("");
            }}
          >
            {register ? "Back to sign in" : "Register a new business"}
          </button>
          {import.meta.env.DEV && (
            <div className="demo-box">
              <b>Local demo accounts</b>
              <p>Use the seeded sample data to explore the workspace.</p>
              <div className="row-actions">
                <Button
                  variant="secondary"
                  onClick={() => {
                    setUsername("admin_demo");
                    setPassword("StockMateDemo!27");
                  }}
                >
                  Admin demo
                </Button>
                <Button
                  variant="secondary"
                  onClick={() => {
                    setUsername("cashier_demo");
                    setPassword("CashierDemo!27");
                  }}
                >
                  Cashier demo
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
function Overview({ business, range, setRange, navigate, openInvoice }) {
  const { data, error, loading } = useResource(`dashboard/?start=${range.start}&end=${range.end}`);
  if (error) return <ErrorBox error={error} />;
  if (loading || !data) return <div className="loading">Loading workspace overview…</div>;
  return (
    <Dashboard
      data={data}
      business={business}
      range={range}
      setRange={setRange}
      navigate={navigate}
      openInvoice={openInvoice}
    />
  );
}
function App() {
  const [user, setUser] = useState(null),
    [initial, setInitial] = useState(!!getToken()),
    [page, setPage] = useState("Overview");
  const [range, setRange] = useState({ start: localDate(-6), end: localDate() }),
    [invoice, setInvoice] = useState(null),
    [toast, setToast] = useState(""),
    [menu, setMenu] = useState(false);
  useEffect(() => {
    const expired = () => {
      setUser(null);
      setInvoice(null);
      setMenu(false);
    };
    window.addEventListener("stockmate-session-expired", expired);
    return () => window.removeEventListener("stockmate-session-expired", expired);
  }, []);
  useEffect(() => {
    if (!getToken()) {
      setInitial(false);
      return;
    }
    api("me/")
      .then((u) => {
        setUser(u);
        setPage(u.role === "admin" ? "Overview" : "Billing");
      })
      .catch(() => setToken(null))
      .finally(() => setInitial(false));
  }, []);
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(""), 3500);
    return () => clearTimeout(t);
  }, [toast]);
  function login(u) {
    setUser(u);
    setPage(u.role === "admin" ? "Overview" : "Billing");
  }
  function navigate(p) {
    setPage(p);
    setMenu(false);
    window.scrollTo(0, 0);
  }
  async function logout() {
    try {
      await api("logout/", { method: "POST" });
    } catch {}
    setToken(null);
    setUser(null);
    setInvoice(null);
    setMenu(false);
  }
  if (initial) return <div className="loading">Opening StockMate…</div>;
  if (!user) return <Login onLogin={login} />;
  const admin = user.role === "admin",
    business = user.business;
  const allowed = navigation.filter((n) => admin || !n[3]);
  return (
    <div className="app-shell">
      {menu && <div className="sidebar-scrim" onClick={() => setMenu(false)} />}
      <aside className={"sidebar " + (menu ? "open" : "")}>
        <Brand />
        <div className="business-chip">
          <span>
            <Icon name="store" size={18} />
          </span>
          <div>
            <small>BUSINESS</small>
            <b>{business.name}</b>
          </div>
        </div>
        <nav>
          {["Workspace", "Insights", "Management"].map((group) => {
            const items = allowed.filter((n) => n[2] === group);
            return items.length ? (
              <div className="nav-group" key={group}>
                <div className="nav-label">{group}</div>
                {items.map(([label, icon]) => (
                  <button
                    key={label}
                    className={"nav-item " + (page === label ? "active" : "")}
                    onClick={() => navigate(label)}
                  >
                    <Icon name={icon} size={19} />
                    <span>{label}</span>
                    {page === label && <i />}
                  </button>
                ))}
              </div>
            ) : null;
          })}
        </nav>
        <div className="sidebar-bottom">
          <div className="user-avatar">{(user.name || user.username)[0].toUpperCase()}</div>
          <div className="user-info">
            <b>{user.name}</b>
            <small>{admin ? "Administrator" : "Cashier"}</small>
          </div>
          <button className="logout-btn" title="Sign out" aria-label="Sign out" onClick={logout}>
            <Icon name="logout" size={19} />
          </button>
        </div>
      </aside>
      <main className="main">
        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="icon-btn mobile-menu"
              onClick={() => setMenu(true)}
              aria-label="Open menu"
            >
              <Icon name="menu" />
            </button>
            <span>Workspace</span>
            <span className="crumb-sep">/</span>
            <b>{page}</b>
          </div>
          <div className="top-user">
            <span className="online-dot" />{" "}
            <span>
              {business.name} · Code {business.code}
            </span>
            <div className="mini-avatar">{(user.name || user.username)[0].toUpperCase()}</div>
          </div>
        </header>
        <div className="content">
          {page === "Overview" && (
            <Overview
              business={business}
              range={range}
              setRange={setRange}
              navigate={navigate}
              openInvoice={setInvoice}
            />
          )}
          {["Products", "Customers", "Suppliers"].includes(page) && (
            <RecordsPage
              key={page}
              type={page}
              admin={admin}
              business={business}
              notify={setToast}
            />
          )}
          {["Billing", "Purchases"].includes(page) && (
            <TransactionPage
              key={page}
              kind={page}
              business={business}
              notify={setToast}
              openInvoice={setInvoice}
            />
          )}
          {page === "Reports" && <ReportsPage business={business} openInvoice={setInvoice} />}
          {page === "Stock history" && <MovementsPage />}
          {page === "Settings" && (
            <SettingsPage
              business={business}
              onBusiness={(b) => setUser((u) => ({ ...u, business: b }))}
              notify={setToast}
            />
          )}
          {page === "Team" && <TeamPage notify={setToast} business={business} />}
        </div>
      </main>
      {invoice && <Invoice sale={invoice} business={business} onClose={() => setInvoice(null)} />}
      {toast && (
        <div className="toast" role="status">
          <Icon name="check" size={17} />
          {toast}
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
