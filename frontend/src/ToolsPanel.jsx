import { useCallback, useEffect, useState } from "react";

async function api(path, body) {
  const options = body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  };
  const response = await fetch(`/api/${path}`, options);
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Local request failed.");
  return data;
}

export default function ToolsPanel({ sessionId, onApproval }) {
  const [tools, setTools] = useState([]);
  const [servers, setServers] = useState([]);
  const [executions, setExecutions] = useState([]);
  const [audit, setAudit] = useState([]);
  const [pending, setPending] = useState([]);
  const [selected, setSelected] = useState("");
  const [args, setArgs] = useState("{}");
  const [result, setResult] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [tab, setTab] = useState("tools");
  const refresh = useCallback(async () => {
    try {
      const [available, mcp, history, logs, approvals] = await Promise.all([
        api("tools"), api("mcp"), api("executions?limit=30"), api("audit?limit=30"), api(`approvals/${sessionId}`),
      ]);
      setTools(available); setServers(mcp); setExecutions(history); setAudit(logs); setPending(approvals);
    } catch (failure) { setError(failure.message); }
  }, [sessionId]);

  useEffect(() => {
    refresh();
    const interval = window.setInterval(refresh, 2000);
    return () => window.clearInterval(interval);
  }, [refresh]);

  async function action(path, body) {
    setError("");
    try {
      const response = await api(path, body);
      if (response.text || response.result) setResult(response.text || response.result);
      if (path.startsWith("approvals/") && response.result) onApproval(path.split("/")[1], response.result);
    } catch (failure) { setError(failure.message); }
    finally { await refresh(); }
  }

  async function invoke(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResult("");
    try { await action(`tools/${encodeURIComponent(selected)}/invoke`, { arguments: JSON.parse(args), session_id: sessionId }); }
    catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  }

  const selectedTool = tools.find(tool => tool.id === selected);
  return <section className="tools-panel">
    <header className="tools-heading"><h1>Tools & activity</h1><button onClick={refresh}>Refresh</button></header>
    <nav className="tools-tabs" aria-label="Tool management">
      {[["tools", "Available tools"], ["mcp", "MCP servers"], ["activity", "Execution history"], ["audit", "Audit log"]].map(([id, label]) =>
        <button key={id} className={tab === id ? "active" : ""} onClick={() => setTab(id)}>{label}</button>)}
    </nav>
    {error && <p className="error-banner" role="alert">{error}</p>}
    {pending.length > 0 && <section className="tools-card"><h2>Approval requests</h2>
      {pending.map(item => <article key={item.id} className="tool-row">
        <div><strong>{item.tool_name}</strong><p>{item.scope} · {item.destination}</p><pre>{JSON.stringify(item.arguments, null, 2)}</pre></div>
        <div className="tool-actions"><button onClick={() => action(`approvals/${item.id}`, { approved: false, session_id: sessionId })}>Deny</button>
          <button onClick={() => action(`approvals/${item.id}`, { approved: true, session_id: sessionId })}>Approve once</button></div>
      </article>)}
    </section>}
    {tab === "tools" && <>
      <section className="tools-card"><h2>Registry and permissions</h2>
        {tools.map(tool => <article key={tool.id} className="tool-row">
          <div><strong>{tool.name}</strong><p>{tool.description}</p><small>{tool.permissions.join(", ")} · {tool.risk} risk · v{tool.version}{tool.health && ` · ${tool.health.failures}/${tool.health.samples} recent failures · ${tool.health.mean_duration_ms} ms mean`}</small></div>
          <div className="tool-actions"><select aria-label={`Permission for ${tool.name}`} value={tool.permission}
            onChange={event => action(`permissions/${encodeURIComponent(tool.id)}`, { mode: event.target.value })}>
            {((tool.network || tool.side_effect !== "read" || ["HIGH", "CRITICAL"].includes(tool.risk)) ? ["deny", "ask"] : ["deny", "ask", "once", "session", "always"]).map(mode =>
              <option key={mode} value={mode}>{mode}</option>)}
          </select><button onClick={() => action(`tools/${encodeURIComponent(tool.id)}/enabled`, { enabled: !tool.enabled })}>{tool.enabled ? "Disable" : "Enable"}</button></div>
        </article>)}
      </section>
      <form className="tools-card" onSubmit={invoke}><h2>Run a tool</h2>
        <label>Tool<select required value={selected} onChange={event => { setSelected(event.target.value); setArgs("{}"); }}>
          <option value="">Select a tool</option>{tools.filter(tool => tool.enabled).map(tool => <option key={tool.id} value={tool.id}>{tool.name}</option>)}
        </select></label>
        {selectedTool && <details><summary>Input schema</summary><pre>{JSON.stringify(selectedTool.input_schema, null, 2)}</pre></details>}
        <label>Arguments (JSON)<textarea value={args} onChange={event => setArgs(event.target.value)} rows={4} /></label>
        <button disabled={busy || !selected} type="submit">{busy ? "Running…" : "Run tool"}</button>
      </form>
    </>}
    {tab === "mcp" && <section className="tools-card"><h2>Registered MCP servers</h2>
      {servers.map(peer => <article className="tool-row" key={peer.id}><div><strong>{peer.id}</strong>
        <p>{peer.kind} · {peer.connected ? "Connected" : "Disconnected"} · {peer.approved ? "Approved" : "Approval required"}</p>
        {peer.network_blocked && <small>Offline policy blocks connection</small>}</div>
        <button disabled={!peer.approved || peer.network_blocked} onClick={() => action(`mcp/${peer.id}/connection`, { enabled: !peer.connected })}>{peer.connected ? "Disconnect" : "Connect"}</button>
      </article>)}<p>Register new executables or HTTPS endpoints using <code>balaji mcp add</code>.</p></section>}
    {tab === "activity" && <section className="tools-card"><h2>Execution history</h2>{executions.length === 0 && <p>No executions yet.</p>}
      {executions.map(item => <article key={item.id} className="tool-row"><div><strong>{item.tool_id}</strong><p>{item.state} · {item.verification} · {item.duration_ms} ms</p><small>{item.updated_at} · {item.error || item.id}</small></div>
        {["requested", "validating", "authorizing", "approved", "executing", "verifying"].includes(item.state) && item.session_id === sessionId &&
          <button onClick={() => action(`executions/${item.id}/cancel`, {})}>Cancel</button>}</article>)}
    </section>}
    {tab === "audit" && <section className="tools-card"><h2>Audit events</h2>{audit.length === 0 && <p>No events yet.</p>}
      {audit.map((item, index) => <article key={`${item.request_id}-${index}`} className="tool-row"><div><strong>{item.tool_id}</strong><p>{item.reason} · {item.outcome}</p><small>{item.timestamp} · {item.latency_ms} ms</small></div></article>)}
    </section>}
    {result && <section className="tools-card" aria-live="polite"><h2>Tool result</h2><pre>{result}</pre></section>}
  </section>;
}
