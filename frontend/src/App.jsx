import ToolsPanel from "./ToolsPanel";
import { useEffect, useRef, useState } from "react";
import {
  ArrowDown,
  ArrowUp,
  Check,
  ChevronDown,
  Command,
  FileText,
  Menu,
  MessageSquareText,
  Mic,
  Plus,
  Search,
  Sparkles,
  Wrench,
  X,
} from "lucide-react";

const suggestions = [
  {
    icon: FileText,
    title: "Write something",
    prompt: "Help me write a clear, friendly email about ",
  },
  {
    icon: Search,
    title: "Understand a topic",
    prompt: "Explain this topic in simple terms: ",
  },
  {
    icon: MessageSquareText,
    title: "Think it through",
    prompt: "Help me think through this and suggest a few next steps: ",
  },
];

function App() {
  const [view, setView] = useState("chat");
  const [authenticated, setAuthenticated] = useState(null);
  const [loginToken, setLoginToken] = useState("");
  const [loginError, setLoginError] = useState("");
  const [sessionId, setSessionId] = useState(() => crypto.randomUUID());
  const [pending, setPending] = useState(null);
  const [messages, setMessages] = useState([]);
  const [modelStatus, setModelStatus] = useState(null);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [copiedIndex, setCopiedIndex] = useState(null);
  const textareaRef = useRef(null);
  const bottomRef = useRef(null);
  const chatRequestRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  async function login(token) {
    const response = await fetch("/api/auth", { method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({token}) });
    if (!response.ok) throw new Error("Invalid local operator token");
    setAuthenticated(true);
    setLoginToken("");
    setLoginError("");
  }

  useEffect(() => {
    const fragment = new URLSearchParams(location.hash.slice(1)).get("balaji-token");
    if (fragment) {
      history.replaceState(null, "", location.pathname + location.search);
      login(fragment).catch(error => {setLoginError(error.message); setAuthenticated(false);});
    } else {
      fetch("/api/auth/status").then(response => response.json()).then(data => setAuthenticated(data.authenticated)).catch(() => setAuthenticated(false));
    }
  }, []);

  useEffect(() => {
    if (!authenticated) return;
    const controller = new AbortController();
    fetch("/api/status", { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error("Local status unavailable");
        return response.json();
      })
      .then(setModelStatus)
      .catch(() => {});
    return () => controller.abort();
  }, [authenticated]);

  const modelName = modelStatus?.model || "Local model";
  const modelAvailable = modelStatus?.available === true;

  useEffect(() => () => chatRequestRef.current?.abort(), []);

  function startNewChat() {
    chatRequestRef.current?.abort();
    chatRequestRef.current = null;
    setIsLoading(false);
    setMessages([]);
    setView("chat");
    setPending(null);
    setSessionId(crypto.randomUUID());
    setInput("");
    setError("");
    setSidebarOpen(false);
    textareaRef.current?.focus();
  }

  async function sendMessage(event) {
    event?.preventDefault();
    const content = input.trim();
    if (!content || chatRequestRef.current || pending || isLoading) return;
    const controller = new AbortController();
    chatRequestRef.current = controller;

    const nextMessages = [...messages, { role: "user", content }];
    setMessages(nextMessages);
    setInput("");
    setError("");
    setIsLoading(true);
    if (textareaRef.current) textareaRef.current.style.height = "auto";

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: content, session_id: sessionId }),
        signal: controller.signal,
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "The assistant couldn't answer. Please try again.");
      }
      if (typeof data.answer !== "string" || !data.answer.trim()) {
        throw new Error("The assistant returned an empty reply. Please try again.");
      }
      if (chatRequestRef.current !== controller) return;
      if (controller.signal.aborted) throw new DOMException("Request stopped", "AbortError");
      setMessages([...nextMessages, { role: "assistant", content: data.answer }]);
      setPending(data.pending_approval);
    } catch (requestError) {
      if (chatRequestRef.current !== controller) return;
      setMessages(messages);
      setError(controller.signal.aborted
        ? "Generation stopped."
        : requestError instanceof Error
          ? requestError.message
          : "Something went wrong. Please try again.");
    } finally {
      if (chatRequestRef.current === controller) {
        chatRequestRef.current = null;
        setIsLoading(false);
        textareaRef.current?.focus();
      }
    }
  }

  async function decideApproval(approved) {
    if (!pending || isLoading) return;
    const token = pending.id;
    const session = sessionId;
    const controller = new AbortController();
    chatRequestRef.current = controller;
    setIsLoading(true);
    try {
      const response = await fetch(`/api/approvals/${token}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ approved, session_id: session }), signal: controller.signal,
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Approval unavailable");
      if (chatRequestRef.current === controller) {
        setMessages(previous => [...previous, { role: "assistant", content: data.result }]);
        setPending(null);
      }
    } catch (failure) {
      if (chatRequestRef.current === controller) setError(controller.signal.aborted ? "Execution stopped." : failure.message);
    } finally {
      if (chatRequestRef.current === controller) {
        chatRequestRef.current = null;
        setIsLoading(false);
      }
    }
  }

  function handleInputKeyDown(event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendMessage();
    }
  }

  async function copyMessage(content, index) {
    try {
      await navigator.clipboard.writeText(content);
      setCopiedIndex(index);
      window.setTimeout(() => setCopiedIndex(null), 1600);
    } catch {
      setError("Couldn't copy the reply. Check your browser clipboard permissions.");
    }
  }

  if (authenticated !== true) return <main className="main-panel" style={{display:"grid",placeItems:"center"}}><form className="tools-card" style={{width:"min(400px,90vw)"}} onSubmit={event => {event.preventDefault(); login(loginToken).catch(error => setLoginError(error.message));}}>
    <h2>Local dashboard sign-in</h2><p>Enter the token from your Balaji application data directory.</p><label>Local token<input type="password" value={loginToken} onChange={event => setLoginToken(event.target.value)} autoComplete="off" required /></label>
    <button className="send-button" style={{width:"auto",padding:"0 16px"}}>Sign in</button>{loginError && <p role="alert">{loginError}</p>}
  </form></main>;

  return (
    <div className="app-shell">
      {sidebarOpen && (
        <button
          className="mobile-backdrop"
          aria-label="Close menu"
          onClick={() => setSidebarOpen(false)}
        />
      )}
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="sidebar-top">
          <a className="brand" href="#" onClick={startNewChat} aria-label="Balaji home">
            <span className="brand-mark"><Sparkles size={17} strokeWidth={2.2} /></span>
            <span>balaji</span>
          </a>
          <button
            className="icon-button sidebar-close"
            aria-label="Close navigation"
            onClick={() => setSidebarOpen(false)}
          >
            <X size={18} />
          </button>
        </div>

        <button className="new-chat-button" onClick={startNewChat}>
          <Plus size={17} />
          <span>New chat</span>
          <span className="shortcut"><Command size={11} /> K</span>
        </button>

        <div className="sidebar-section">
          <p className="section-label">YOUR SPACE</p>
          <button className="nav-item" onClick={() => setView("chat")}>
            <MessageSquareText size={17} />
            <span>Chat</span>
          </button>
          <button className="nav-item tools-nav" onClick={() => { setView("tools"); setSidebarOpen(false); }}><Wrench size={17} /><span>Tools & activity</span></button>
        </div>

        <div className="recent-section">
          <p className="section-label">RECENT</p>
          {messages.length > 0 ? (
            <button className="recent-item" title={messages[0].content}>
              <MessageSquareText size={15} />
              <span>{messages[0].content}</span>
            </button>
          ) : (
            <p className="empty-history">Your conversations will appear here.</p>
          )}
        </div>

        <div className="sidebar-footer">
          <div className="avatar">B</div>
          <div className="profile-copy">
            <span className="profile-name">Your workspace</span>
            <span className="profile-caption">Private & local</span>
          </div>
          <span className="online-dot" title="Local assistant" />
        </div>
      </aside>

      <main className="main-panel">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="icon-button mobile-menu"
              aria-label="Open navigation"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu size={19} />
            </button>
            <span className="breadcrumb">Workspace</span>
            <span className="breadcrumb-divider">/</span>
            <span className="breadcrumb-current">{view === "tools" ? "Tools" : "Chat"}</span>
          </div>
          <div className="model-wrap">
            <button
              className={`model-button ${menuOpen ? "model-button-active" : ""}`}
              onClick={() => setMenuOpen(!menuOpen)}
              aria-expanded={menuOpen}
            >
              <span className="model-indicator"><Sparkles size={13} /></span>
              <span>{modelName}</span>
              <span className="local-tag">LOCAL</span>
              <ChevronDown size={14} />
            </button>
            {menuOpen && (
              <>
                <button className="menu-dismiss" aria-label="Close model menu" onClick={() => setMenuOpen(false)} />
                <div className="model-menu">
                  <div className="model-menu-label">AVAILABLE MODEL</div>
                  <div className="model-option">
                    <span className="model-indicator"><Sparkles size={13} /></span>
                    <span className="model-option-copy">
                      <strong>{modelName}</strong>
                      <small>{modelAvailable ? "Installed locally" : "Setup or runtime unavailable"}</small>
                    </span>
                    {modelAvailable && <Check size={15} className="model-check" />}
                  </div>
                </div>
              </>
            )}
          </div>
        </header>

        {view === "tools" ? <ToolsPanel sessionId={sessionId} onApproval={(id, result) => {
          if (pending?.id === id) {
            setPending(null);
            setMessages(previous => [...previous, { role: "assistant", content: result }]);
          }
        }} /> : <>
        <section className={`conversation ${messages.length ? "conversation-active" : ""}`}>
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-icon">
                <span className="welcome-icon-core"><Sparkles size={22} strokeWidth={1.8} /></span>
                <span className="orbit orbit-one" />
                <span className="orbit orbit-two" />
              </div>
              <div className="eyebrow"><span /> YOUR PERSONAL AI</div>
              <h1>A little help goes<br />a <span>long way.</span></h1>
              <p className="welcome-copy">
                A thought partner for the things you want to get done.<br className="desktop-break" />
                What’s on your mind?
              </p>

              <div className="suggestion-grid">
                {suggestions.map(({ icon: Icon, title, prompt }) => (
                  <button
                    className="suggestion-card"
                    key={title}
                    onClick={() => {
                      setInput(prompt);
                      textareaRef.current?.focus();
                    }}
                  >
                    <span className="suggestion-icon"><Icon size={16} /></span>
                    <span className="suggestion-title">{title}</span>
                    <ArrowDown className="suggestion-arrow" size={14} />
                  </button>
                ))}
              </div>
              <div className="privacy-note"><span className="privacy-dot" /> Your conversations stay on this device</div>
            </div>
          ) : (
            <div className="message-list" aria-live="polite">
              {messages.map((message, index) => (
                <article className={`message message-${message.role}`} key={`${index}-${message.role}`}>
                  {message.role === "assistant" ? (
                    <div className="assistant-avatar"><Sparkles size={15} /></div>
                  ) : (
                    <div className="user-avatar">Y</div>
                  )}
                  <div className="message-content">
                    <div className="message-author">{message.role === "assistant" ? "Balaji" : "You"}</div>
                    <p className="message-text">{message.content}</p>
                    {message.role === "assistant" && (
                      <button
                        className="copy-button"
                        onClick={() => copyMessage(message.content, index)}
                        aria-label="Copy response"
                      >
                        {copiedIndex === index ? <Check size={14} /> : <FileText size={14} />}
                        {copiedIndex === index ? "Copied" : "Copy"}
                      </button>
                    )}
                  </div>
                </article>
              ))}
              {isLoading && (
                <div className="message message-assistant">
                  <div className="assistant-avatar"><Sparkles size={15} /></div>
                  <div className="message-content">
                    <div className="message-author">Balaji</div>
                    <div className="typing-indicator" aria-label="Balaji is thinking">
                      <span /><span /><span />
                    </div>
                  </div>
                </div>
              )}
              <div ref={bottomRef} />
            </div>
          )}
        </section>

        <div className="composer-area">
          {error && (
            <div className="error-banner" role="alert">
              <span>{error}</span>
              <button aria-label="Dismiss error" onClick={() => setError("")}><X size={15} /></button>
            </div>
          )}
          {pending && <section className="tools-card"><h2>Approval required</h2><p>{pending.tool_name} · {pending.destination}</p>
            <pre>{JSON.stringify(pending.arguments, null, 2)}</pre><div className="tool-actions">
              <button disabled={isLoading} onClick={() => decideApproval(false)}>Deny</button>
              <button disabled={isLoading} onClick={() => decideApproval(true)}>Approve once</button>
            </div></section>}
          <form className="composer" onSubmit={sendMessage}>
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(event) => {
                setInput(event.target.value);
                event.target.style.height = "auto";
                event.target.style.height = `${Math.min(event.target.scrollHeight, 180)}px`;
              }}
              onKeyDown={handleInputKeyDown}
              placeholder="Message Balaji..."
              rows={1}
              aria-label="Message Balaji"
              disabled={isLoading || Boolean(pending)}
            />
            <div className="composer-bottom">
              <div className="composer-hint"><Mic size={14} /><span>Just start with a thought</span></div>
              <div className="composer-actions">
                <span className="enter-hint">↵ to send</span>
                <button className="send-button" type={isLoading ? "button" : "submit"} disabled={!isLoading && (!input.trim() || Boolean(pending))}
                        aria-label={isLoading ? "Stop generation" : "Send message"}
                        onClick={isLoading ? () => chatRequestRef.current?.abort() : undefined}>
                  {isLoading ? <X size={18} /> : <ArrowUp size={18} strokeWidth={2.3} />}
                </button>
              </div>
            </div>
          </form>
          <p className="disclaimer">Balaji can make mistakes. Double-check anything important.</p>
        </div>
        </>}
      </main>
    </div>
  );
}

export default App;
