import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { localAgentService } from "./localAgentService";
import type { RegistrationSummary } from "./localAgentService";

export function LocalAgentInventory({ query = "" }: { query?: string }) {
  const [items, setItems] = useState<RegistrationSummary[]>([]);
  const [cursor, setCursor] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const pending = useRef(false);
  const generation = useRef(0);
  const unique = (rows: RegistrationSummary[]) => [...new Map(rows.map(item => [item.id, item])).values()];
  useEffect(() => {
    const version = ++generation.current;
    const controller = new AbortController();
    localAgentService.list(controller.signal).then((page) => {
      if (controller.signal.aborted || generation.current !== version) return;
      setItems(unique(page.items)); setCursor(page.next_cursor); setError("");
    })
      .catch(() => { if (!controller.signal.aborted) setError("Universal inventory unavailable; legacy history is unchanged."); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => { controller.abort(); generation.current++; };
  }, []);
  async function more() {
    if (!cursor || pending.current || loading) return;
    const version = generation.current;
    const requestedCursor = cursor;
    pending.current = true; setLoading(true);
    try {
      const page = await localAgentService.list(undefined, requestedCursor);
      if (version !== generation.current) return;
      setItems(old => unique([...old, ...page.items]));
      setCursor(page.next_cursor);
      setError(page.next_cursor === requestedCursor ? "Pagination did not advance; additional registrations may not be loaded." : "");
    } catch { if (version === generation.current) setError("Next page unavailable; no check or execution was attempted."); }
    finally { pending.current = false; if (version === generation.current) setLoading(false); }
  }
  const filtered = items.filter(item => `${item.name} ${item.endpoint_url} ${item.protocol} Universal local agent`.toLowerCase().includes(query.trim().toLowerCase()));
  return <section><h2>Universal local agents</h2><Link to="/targets/local-agents/onboard">Fresh universal registration</Link>
    <p>{filtered.length} of {items.length} loaded universal registrations. {cursor ? "More registrations are not loaded; search covers loaded pages only." : loading || error ? "Page coverage is not confirmed." : "All available pages loaded."}</p>
    {loading && <p role="status">Loading saved universal registrations…</p>}
    {error && <p role="status">{error}</p>}<ul>{filtered.map((item) => <li key={`universal:${item.id}`}>
      <Link to={"/targets/local-agents/"+encodeURIComponent(item.id)}>{item.name}</Link> — Universal local agent · {item.connection_status}
    </li>)}</ul>
    {!loading && !error && filtered.length === 0 && <p>No matching loaded universal registrations.</p>}
    {cursor && <button disabled={loading} onClick={() => void more()}>{loading ? "Loading registrations…" : "Load more saved registrations"}</button>}
  </section>;
}
