import { Inbox, MessageSquare, ScrollText, ShoppingCart, Ticket, Users } from "lucide-react";
import type { ReactNode } from "react";

const nav = [
  ["/inbox", "Inbox", Inbox],
  ["/customers", "Customers", Users],
  ["/orders", "Orders", ShoppingCart],
  ["/tickets", "Tickets", Ticket],
  ["/policies", "Policies", ScrollText],
  ["/internal-chat", "Internal Chat", MessageSquare]
] as const;

export function Layout({ children }: { children: ReactNode }) {
  return (
    <div className="shell">
      <aside>
        <h1>SupportOps</h1>
        <nav>
          {nav.map(([href, label, Icon]) => (
            <a key={href} href={href} data-testid={`nav-${label.toLowerCase().replace(" ", "-")}`}>
              <Icon size={18} /> {label}
            </a>
          ))}
        </nav>
      </aside>
      <main>{children}</main>
    </div>
  );
}
