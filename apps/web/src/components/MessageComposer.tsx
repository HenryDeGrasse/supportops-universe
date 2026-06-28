import { Send } from "lucide-react";
import { useState } from "react";
import { postJson } from "../api/client";

export function MessageComposer({ customerId, ticketId, onSent }: { customerId?: string; ticketId?: string; onSent?: () => void }) {
  const [body, setBody] = useState("");
  const [error, setError] = useState("");
  async function send() {
    setError("");
    try {
      await postJson("/api/messages/send", { channel: "email", customer_id: customerId, recipient_id: customerId, ticket_id: ticketId, body });
      setBody("");
      onSent?.();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : String(exc));
    }
  }
  return (
    <div className="composer">
      <textarea data-testid="message-body-input" value={body} onChange={(event) => setBody(event.target.value)} />
      <button data-testid="send-message-button" onClick={send} disabled={!body.trim()}>
        <Send size={16} /> Send
      </button>
      {error && <p className="error" data-testid="message-error">{error}</p>}
    </div>
  );
}
