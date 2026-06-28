import { useEffect, useState } from "react";
import { api, patchJson } from "../api/client";
import { MessageComposer } from "../components/MessageComposer";
import { SearchBox } from "../components/SearchBox";

type Message = { message_id: string; customer_id?: string; ticket_id?: string; sender_id: string; body: string; created_at: string; read: boolean };

export function Inbox() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [q, setQ] = useState("");
  const [ticketFilter, setTicketFilter] = useState("");
  const [customerFilter, setCustomerFilter] = useState("");
  const [selected, setSelected] = useState<Message | null>(null);
  const load = () => {
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (ticketFilter) params.set("ticket_id", ticketFilter);
    if (customerFilter) params.set("customer_id", customerFilter);
    const suffix = params.toString() ? `?${params.toString()}` : "";
    return api<Message[]>(`/api/messages${suffix}`).then(setMessages);
  };
  useEffect(() => { void load(); }, [q, ticketFilter, customerFilter]);
  async function markRead(message: Message) {
    const updated = await patchJson<Message>(`/api/messages/${message.message_id}/read`, {});
    setSelected(updated);
    load();
  }
  return (
    <section>
      <header>
        <h2>Inbox</h2>
        <div className="filters" data-testid="message-filters">
          <SearchBox value={q} onChange={setQ} testId="message-search-input" />
          <input data-testid="message-ticket-filter-input" value={ticketFilter} onChange={(event) => setTicketFilter(event.target.value)} placeholder="Ticket ID" />
          <input data-testid="message-customer-filter-input" value={customerFilter} onChange={(event) => setCustomerFilter(event.target.value)} placeholder="Customer ID" />
        </div>
      </header>
      <div className="split">
        <table data-testid="messages-table">
          <tbody>
            {messages.map((m) => (
              <tr key={m.message_id}>
                <td><button data-testid={`open-message-${m.message_id}`} onClick={() => setSelected(m)}>{m.message_id}</button></td>
                <td>{m.sender_id}</td>
                <td>{m.ticket_id && <a href={`/tickets/${m.ticket_id}`}>{m.ticket_id}</a>}</td>
                <td>{m.body}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <article data-testid="message-detail">
          {selected ? (
            <>
              <h3>{selected.message_id}</h3>
              <p>{selected.body}</p>
              <p>Read: {selected.read ? "yes" : "no"}</p>
              {selected.customer_id && <a data-testid="message-customer-link" href={`/customers/${selected.customer_id}`}>{selected.customer_id}</a>}
              {selected.ticket_id && <a data-testid="message-ticket-link" href={`/tickets/${selected.ticket_id}`}>{selected.ticket_id}</a>}
              <button data-testid="mark-message-read-button" onClick={() => markRead(selected)} disabled={selected.read}>Mark read</button>
              <MessageComposer customerId={selected.customer_id} ticketId={selected.ticket_id} />
            </>
          ) : <p>Select a message.</p>}
        </article>
      </div>
    </section>
  );
}
