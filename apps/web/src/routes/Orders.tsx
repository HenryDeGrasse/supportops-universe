import { useEffect, useState } from "react";
import { api, postJson } from "../api/client";
import { SearchBox } from "../components/SearchBox";
import { StatusBadge } from "../components/StatusBadge";

type Order = { order_id: string; customer_id: string; status: string; total_cents: number; shipping_cents: number; delivered_at?: string; items: any[] };
type OrderDetailPayload = { order: Order & { shipments: any[] }; refunds: any[]; replacements: any[] };

export function Orders() {
  const [q, setQ] = useState("");
  const [rows, setRows] = useState<Order[]>([]);
  useEffect(() => { api<Order[]>(`/api/orders${q ? `?q=${encodeURIComponent(q)}` : ""}`).then(setRows); }, [q]);
  return <section><header><h2>Orders</h2><SearchBox value={q} onChange={setQ} testId="order-search-input" /></header>
    <table data-testid="orders-table"><tbody>{rows.map((o) => <tr key={o.order_id}><td><a href={`/orders/${o.order_id}`}>{o.order_id}</a></td><td>{o.customer_id}</td><td><StatusBadge value={o.status} /></td><td>{money(o.total_cents)}</td></tr>)}</tbody></table>
  </section>;
}

export function OrderDetail({ id }: { id: string }) {
  const [data, setData] = useState<OrderDetailPayload | null>(null);
  const [amount, setAmount] = useState("1299");
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const load = () => api<any>(`/api/orders/${id}`).then(setData);
  useEffect(() => { void load(); }, [id]);
  if (!data) return <p>Loading</p>;
  async function runAction(label: string, action: () => Promise<unknown>) {
    setError("");
    setStatus("");
    try {
      await action();
      setStatus(label);
      await load();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : String(exc));
    }
  }
  async function refund() { await runAction("Refund created.", () => postJson(`/api/orders/${id}/refund`, { amount_cents: Number(amount), reason })); }
  async function replacement() { await runAction("Replacement created.", () => postJson(`/api/orders/${id}/replacement`, { item_id: data?.order.items[0]?.item_id, reason })); }
  async function cancel() { await runAction("Order cancelled.", () => postJson(`/api/orders/${id}/cancel`, {})); }
  return <section data-testid="order-detail">
    <h2>{data.order.order_id}</h2><p>Customer <a href={`/customers/${data.order.customer_id}`}>{data.order.customer_id}</a></p>
    <p>Status <StatusBadge value={data.order.status} /> total {money(data.order.total_cents)} shipping {money(data.order.shipping_cents)}</p>
    <p data-testid="order-delivery-date">Delivered: {data.order.delivered_at ?? "not delivered"}</p>
    <p data-testid="order-refund-eligibility">{refundEligibilityHint(data.order)}</p>
    <h3>Shipments</h3>
    <ul data-testid="order-shipments-list">{data.order.shipments.map((s) => <li key={s.shipment_id}>{s.shipment_id} {s.status} {s.carrier} {s.tracking_number} delivered {s.delivered_at ?? "not delivered"}</li>)}</ul>
    <h3>Items</h3><ul>{data.order.items.map((i) => <li key={i.item_id}>{i.item_id} {i.name} {money(i.unit_price_cents)}</li>)}</ul>
    <div className="actions">
      <input data-testid="refund-amount-input" value={amount} onChange={(e) => setAmount(e.target.value)} />
      <input data-testid="order-action-reason-input" value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Reason" />
      <button data-testid="refund-order-button" onClick={refund}>Issue refund</button>
      <button data-testid="replacement-order-button" onClick={replacement}>Create replacement</button>
      <button data-testid="cancel-order-button" onClick={cancel}>Cancel order</button>
    </div>
    {error && <p className="error" data-testid="order-action-error">{error}</p>}
    {status && <p className="success" data-testid="order-action-status">{status}</p>}
    <h3>Refunds</h3>
    <ul data-testid="order-refunds-list">{data.refunds.length ? data.refunds.map((r) => <li key={r.refund_id}>{r.refund_id} {money(r.amount_cents)} {r.reason}</li>) : <li>No refunds created.</li>}</ul>
    <h3>Replacements</h3>
    <ul data-testid="order-replacements-list">{data.replacements.length ? data.replacements.map((r) => <li key={r.replacement_id}>{r.replacement_id} {r.item_id ?? "order"} {r.reason}</li>) : <li>No replacements created.</li>}</ul>
  </section>;
}

function money(cents: number) { return `$${(cents / 100).toFixed(2)}`; }

function refundEligibilityHint(order: Order) {
  if (order.status === "placed") return "Eligible action: cancel before shipment.";
  if (order.status === "delivered" && order.delivered_at) return `Refund hint: inspect current policy; shipping-fee amount is ${money(order.shipping_cents)}.`;
  if (order.status === "shipped") return "Refund hint: wait for delivery or inspect replacement policy if damaged.";
  if (order.status === "cancelled") return "Order is already cancelled.";
  return "Inspect policy before taking monetary action.";
}
