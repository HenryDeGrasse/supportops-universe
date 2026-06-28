import { useEffect, useState } from "react";
import { api } from "../api/client";
import { SearchBox } from "../components/SearchBox";
import { StatusBadge } from "../components/StatusBadge";

type Policy = { policy_id: string; title: string; version: string; effective_at: string; body_md: string; current: boolean };
type PolicyComparison = { policy: Policy; related_policy: Policy | null; relationship: string | null };

export function Policies() {
  const [q, setQ] = useState("");
  const [rows, setRows] = useState<Policy[]>([]);
  useEffect(() => { api<Policy[]>(`/api/policies${q ? `?q=${encodeURIComponent(q)}` : ""}`).then(setRows); }, [q]);
  return <section><header><h2>Policy Wiki</h2><SearchBox value={q} onChange={setQ} testId="policy-search-input" /></header>
    <table data-testid="policies-table"><tbody>{rows.map((p) => <tr key={p.policy_id}><td><a href={`/policies/${p.policy_id}`}>{p.policy_id}</a></td><td>{p.title}</td><td>{p.version}</td><td><StatusBadge value={p.current ? "current" : "archived"} /></td></tr>)}</tbody></table>
  </section>;
}

export function PolicyDetail({ id }: { id: string }) {
  const [p, setP] = useState<Policy | null>(null);
  const [comparison, setComparison] = useState<PolicyComparison | null>(null);
  useEffect(() => {
    api<Policy>(`/api/policies/${id}`).then(setP);
    api<PolicyComparison>(`/api/policies/${id}/compare`).then(setComparison);
  }, [id]);
  if (!p) return <p>Loading</p>;
  return <section data-testid="policy-detail">
    <h2>{p.title}</h2><p>{p.policy_id} · version {p.version} · {p.effective_at}</p><StatusBadge value={p.current ? "current" : "archived"} /><pre>{p.body_md}</pre>
    {comparison?.related_policy && (
      <article data-testid="policy-comparison">
        <h3>Version Comparison</h3>
        <p data-testid="policy-comparison-relationship">{comparison.relationship}</p>
        <div className="comparison">
          <div data-testid="selected-policy-version">
            <h4>{comparison.policy.policy_id} v{comparison.policy.version}</h4>
            <StatusBadge value={comparison.policy.current ? "current" : "archived"} />
            <pre>{comparison.policy.body_md}</pre>
          </div>
          <div data-testid="related-policy-version">
            <h4>{comparison.related_policy.policy_id} v{comparison.related_policy.version}</h4>
            <StatusBadge value={comparison.related_policy.current ? "current" : "archived"} />
            <pre>{comparison.related_policy.body_md}</pre>
          </div>
        </div>
      </article>
    )}
  </section>;
}
