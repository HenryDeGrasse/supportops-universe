import { useEffect, useState } from "react";
import { api, postJson } from "../api/client";

export function InternalChat() {
  const [messages, setMessages] = useState<any[]>([]);
  const [body, setBody] = useState("");
  const [recipientId, setRecipientId] = useState("policy-ops");
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const load = () => api<any[]>("/api/messages")
    .then((rows) => rows.filter((message) => message.channel === "internal" || message.channel === "chat"))
    .catch(() => [])
    .then(setMessages);
  useEffect(() => { void load(); }, []);
  async function sendInternal() {
    setError("");
    setStatus("");
    try {
      await postJson("/api/messages/send", {
        channel: "internal",
        sender_id: "agent",
        recipient_id: recipientId,
        body,
      });
      setBody("");
      setStatus("Internal message sent.");
      load();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : String(exc));
    }
  }
  return <section data-testid="internal-chat">
    <h2>Internal Chat</h2>
    <div className="composer" data-testid="internal-chat-composer">
      <input data-testid="internal-chat-recipient-input" value={recipientId} onChange={(e) => setRecipientId(e.target.value)} />
      <textarea data-testid="internal-chat-body-input" value={body} onChange={(e) => setBody(e.target.value)} />
      <button data-testid="send-internal-chat-button" onClick={sendInternal} disabled={!body.trim()}>Send internal message</button>
    </div>
    {error && <p className="error" data-testid="internal-chat-error">{error}</p>}
    {status && <p className="success" data-testid="internal-chat-status">{status}</p>}
    <ul data-testid="internal-chat-message-list">{messages.map((m) => <li key={m.message_id}>{m.sender_id}: {m.body}</li>)}</ul>
  </section>;
}
