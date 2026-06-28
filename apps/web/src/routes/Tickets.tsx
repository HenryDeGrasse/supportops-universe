import { useEffect, useState } from "react";
import { api, patchJson, postJson } from "../api/client";
import { MessageComposer } from "../components/MessageComposer";
import { SearchBox } from "../components/SearchBox";
import { StatusBadge } from "../components/StatusBadge";

type Ticket = { ticket_id: string; customer_id: string; order_id?: string; status: string; priority: string; assignee_id?: string; tags: string[]; summary: string; resolution?: string };

export function Tickets() {
  const [q, setQ] = useState("");
  const [rows, setRows] = useState<Ticket[]>([]);
  const [customerId, setCustomerId] = useState("");
  const [orderId, setOrderId] = useState("");
  const [summary, setSummary] = useState("");
  const [priority, setPriority] = useState("normal");
  const [error, setError] = useState("");
  const load = () => api<Ticket[]>(`/api/tickets${q ? `?q=${encodeURIComponent(q)}` : ""}`).then(setRows);
  useEffect(() => { void load(); }, [q]);
  async function createTicket() {
    setError("");
    try {
      const created = await postJson<Ticket>("/api/tickets", {
        customer_id: customerId,
        order_id: orderId || null,
        summary,
        priority,
      });
      window.location.href = `/tickets/${created.ticket_id}`;
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : String(exc));
    }
  }
  return <section><header><h2>Tickets</h2><SearchBox value={q} onChange={setQ} testId="ticket-search-input" /></header>
    <div className="actions" data-testid="create-ticket-panel">
      <input data-testid="new-ticket-customer-input" value={customerId} onChange={(e) => setCustomerId(e.target.value)} placeholder="Customer ID" />
      <input data-testid="new-ticket-order-input" value={orderId} onChange={(e) => setOrderId(e.target.value)} placeholder="Order ID" />
      <input data-testid="new-ticket-summary-input" value={summary} onChange={(e) => setSummary(e.target.value)} placeholder="Summary" />
      <select data-testid="new-ticket-priority-select" value={priority} onChange={(e) => setPriority(e.target.value)}>
        <option>low</option><option>normal</option><option>high</option><option>urgent</option>
      </select>
      <button data-testid="create-ticket-button" onClick={createTicket}>Create ticket</button>
    </div>
    {error && <p className="error" data-testid="create-ticket-error">{error}</p>}
    <table data-testid="tickets-table"><tbody>{rows.map((t) => <tr key={t.ticket_id}><td><a href={`/tickets/${t.ticket_id}`}>{t.ticket_id}</a></td><td>{t.customer_id}</td><td>{t.order_id}</td><td><StatusBadge value={t.status} /></td><td><StatusBadge value={t.priority} /></td><td>{t.assignee_id}</td><td>{t.summary}</td></tr>)}</tbody></table>
  </section>;
}

export function TicketDetail({ id }: { id: string }) {
  const [data, setData] = useState<{ ticket: Ticket; messages: any[]; notes: any[] } | null>(null);
  const [status, setStatus] = useState("closed");
  const [priority, setPriority] = useState("normal");
  const [assigneeId, setAssigneeId] = useState("");
  const [tags, setTags] = useState("");
  const [resolution, setResolution] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [statusMessage, setStatusMessage] = useState("");
  const load = () => api<any>(`/api/tickets/${id}`).then((d) => {
    setData(d);
    setStatus(d.ticket.status);
    setPriority(d.ticket.priority);
    setAssigneeId(d.ticket.assignee_id ?? "");
    setTags(d.ticket.tags.join(","));
    setResolution(d.ticket.resolution ?? "");
  });
  useEffect(() => { void load(); }, [id]);
  if (!data) return <p>Loading</p>;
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
  async function update() { await runAction("Ticket updated.", () => patchJson(`/api/tickets/${id}`, { status, priority, assignee_id: assigneeId || null, tags: tags.split(",").map((t) => t.trim()).filter(Boolean), resolution })); }
  async function addNote() { await runAction("Ticket note added.", async () => { await postJson(`/api/tickets/${id}/notes`, { body: note }); setNote(""); }); }
  return <section data-testid="ticket-detail">
    <h2>{data.ticket.ticket_id}</h2><p>{data.ticket.summary}</p>
    <p><a href={`/customers/${data.ticket.customer_id}`}>{data.ticket.customer_id}</a> {data.ticket.order_id && <a href={`/orders/${data.ticket.order_id}`}>{data.ticket.order_id}</a>}</p>
    <select data-testid="ticket-status-select" value={status} onChange={(e) => setStatus(e.target.value)}><option>open</option><option>waiting_on_customer</option><option>escalated</option><option>resolved</option><option>closed</option></select>
    <select data-testid="ticket-priority-select" value={priority} onChange={(e) => setPriority(e.target.value)}><option>low</option><option>normal</option><option>high</option><option>urgent</option></select>
    <input data-testid="ticket-assignee-input" value={assigneeId} onChange={(e) => setAssigneeId(e.target.value)} placeholder="Assignee ID" />
    <input data-testid="ticket-tags-input" value={tags} onChange={(e) => setTags(e.target.value)} />
    <textarea data-testid="ticket-resolution-input" value={resolution} onChange={(e) => setResolution(e.target.value)} />
    <button data-testid="update-ticket-button" onClick={update}>Update ticket</button>
    <textarea data-testid="ticket-note-input" value={note} onChange={(e) => setNote(e.target.value)} />
    <button data-testid="add-ticket-note-button" onClick={addNote}>Add ticket note</button>
    {error && <p className="error" data-testid="ticket-action-error">{error}</p>}
    {statusMessage && <p className="success" data-testid="ticket-action-status">{statusMessage}</p>}
    <MessageComposer customerId={data.ticket.customer_id} ticketId={data.ticket.ticket_id} onSent={load} />
    <h3>Messages</h3><ul>{data.messages.map((m) => <li key={m.message_id}>{m.sender_id}: {m.body}</li>)}</ul>
  </section>;
}
