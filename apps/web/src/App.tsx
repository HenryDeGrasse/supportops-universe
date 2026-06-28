import { Layout } from "./components/Layout";
import CustomerDetail from "./routes/CustomerDetail";
import { Customers } from "./routes/Customers";
import { Inbox } from "./routes/Inbox";
import { InternalChat } from "./routes/InternalChat";
import OrderDetail from "./routes/OrderDetail";
import { Orders } from "./routes/Orders";
import { Policies } from "./routes/Policies";
import PolicyDetail from "./routes/PolicyDetail";
import TicketDetail from "./routes/TicketDetail";
import { Tickets } from "./routes/Tickets";

export function App() {
  const path = window.location.pathname;
  let page = <Inbox />;
  if (path === "/" || path === "/inbox") page = <Inbox />;
  else if (path === "/customers") page = <Customers />;
  else if (path.startsWith("/customers/")) page = <CustomerDetail id={path.split("/")[2]} />;
  else if (path === "/orders") page = <Orders />;
  else if (path.startsWith("/orders/")) page = <OrderDetail id={path.split("/")[2]} />;
  else if (path === "/tickets") page = <Tickets />;
  else if (path.startsWith("/tickets/")) page = <TicketDetail id={path.split("/")[2]} />;
  else if (path === "/policies") page = <Policies />;
  else if (path.startsWith("/policies/")) page = <PolicyDetail id={path.split("/")[2]} />;
  else if (path === "/internal-chat") page = <InternalChat />;
  return <Layout>{page}</Layout>;
}
