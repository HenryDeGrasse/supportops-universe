import { useEffect, useState } from "react";
import { api, patchJson, postJson } from "../api/client";
import { SearchBox } from "../components/SearchBox";
import { StatusBadge } from "../components/StatusBadge";

type Customer = { customer_id: string; name: string; email: string; tier: string; region: string; risk_score: number; account_owner_id?: string; account_status: string };
type Detail = { customer: Customer; orders: any[]; tickets: any[]; risk_flags: any[]; notes: any[] };

export function Customers() {
  const [q, setQ] = useState("");
  const [rows, setRows] = useState<Customer[]>([]);
  useEffect(() => { api<Customer[]>(`/api/customers${q ? `?q=${encodeURIComponent(q)}` : ""}`).then(setRows); }, [q]);
  return (
    <section>
      <header><h2>Customers</h2><SearchBox value={q} onChange={setQ} testId="customer-search-input" /></header>
      <table data-testid="customers-table"><tbody>{rows.map((c) => (
        <tr key={c.customer_id}><td><a href={`/customers/${c.customer_id}`}>{c.customer_id}</a></td><td>{c.name}</td><td>{c.email}</td><td>{c.tier}</td><td>{c.risk_score}</td></tr>
      ))}</tbody></table>
    </section>
  );
}

export function CustomerDetail({ id }: { id: string }) {
  const [data, setData] = useState<Detail | null>(null);
  const [note, setNote] = useState("");
  const [accountStatus, setAccountStatus] = useState("active");
  const [error, setError] = useState("");
  const [statusMessage, setStatusMessage] = useState("");
  const load = () => api<Detail>(`/api/customers/${id}`).then((payload) => {
    setData(payload);
    setAccountStatus(payload.customer.account_status);
  });
  useEffect(() => { void load(); }, [id]);
  async function runAction(label: string, action: () => Promise<unknown>) {
    setError("");
    setStatusMessage("");
    try {
      await action();
      setStatusMessage(label);
      await load();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : String(exc));
    }
  }
  async function addNote() { await runAction("Customer note added.", async () => { await postJson(`/api/customers/${id}/notes`, { body: note }); setNote(""); }); }
  async function updateStatus() { await runAction("Customer status updated.", () => patchJson(`/api/customers/${id}`, { account_status: accountStatus })); }
  if (!data) return <p>Loading</p>;
  return (
    <section data-testid="customer-detail">
      <h2>{data.customer.name} <span>{data.customer.customer_id}</span></h2>
      <p>{data.customer.email} · {data.customer.region} · <StatusBadge value={data.customer.tier} /> · <StatusBadge value={data.customer.account_status} /></p>
      <p>Risk score: {data.customer.risk_score}</p>
      <div className="actions" data-testid="customer-status-panel">
        <select data-testid="customer-account-status-select" value={accountStatus} onChange={(e) => setAccountStatus(e.target.value)}>
          <option>active</option>
          <option>watchlist</option>
          <option>restricted</option>
          <option>suspended</option>
        </select>
        <button data-testid="update-customer-status-button" onClick={updateStatus}>Update account status</button>
      </div>
      {error && <p className="error" data-testid="customer-action-error">{error}</p>}
      {statusMessage && <p className="success" data-testid="customer-action-status">{statusMessage}</p>}
      <h3>Risk Flags</h3>
      <ul>{data.risk_flags.map((f) => <li key={f.flag_id}>{f.flag_id}: {f.kind} {f.severity}</li>)}</ul>
      <h3>Orders</h3>
      <ul>{data.orders.map((o) => <li key={o.order_id}><a href={`/orders/${o.order_id}`}>{o.order_id}</a> {o.status}</li>)}</ul>
      <h3>Tickets</h3>
      <ul>{data.tickets.map((t) => <li key={t.ticket_id}><a href={`/tickets/${t.ticket_id}`}>{t.ticket_id}</a> {t.status}</li>)}</ul>
      <textarea data-testid="customer-note-input" value={note} onChange={(e) => setNote(e.target.value)} />
      <button data-testid="add-customer-note-button" onClick={addNote}>Add note</button>
    </section>
  );
}
