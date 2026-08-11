"use client";

import { type FormEvent, useState } from "react";
import {
  ArrowUp,
  Check,
  ChevronDown,
  CircleStop,
  Code2,
  Download,
  FileJson,
  LayoutDashboard,
  Mic,
  Monitor,
  MoreHorizontal,
  Play,
  Plus,
  Send,
  Settings,
  Sparkles,
  Users,
  Workflow,
} from "lucide-react";
import { initialProductSpec, type ProductSpec } from "@/lib/product-spec";

type View = "preview" | "spec" | "api";

const starterTranscript = [
  { speaker: "Maya", role: "Product lead", text: "We need one place to see every customer project and whether it is on track." },
  { speaker: "Daniel", role: "Client", text: "Clients should review milestones, but only admins can change project status." },
];

export function Workspace() {
  const [spec, setSpec] = useState<ProductSpec>(initialProductSpec);
  const [transcript, setTranscript] = useState(starterTranscript);
  const [message, setMessage] = useState("");
  const [view, setView] = useState<View>("preview");
  const [isMeetingActive, setIsMeetingActive] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const [notice, setNotice] = useState("Listening for requirements");

  async function updateSpec(nextTranscript = transcript) {
    setIsGenerating(true);
    setNotice("Updating product specification");
    try {
      const response = await fetch("/api/spec", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          transcript: nextTranscript.map((item) => `${item.speaker}: ${item.text}`).join("\n"),
          currentSpec: spec,
        }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error);
      setSpec(result.spec);
      setNotice(`Version ${result.spec.version} ready via ${result.provider ?? result.mode}`);
    } catch {
      setNotice("Could not update the specification");
    } finally {
      setIsGenerating(false);
    }
  }

  async function sendMessage(event: FormEvent) {
    event.preventDefault();
    const text = message.trim();
    if (!text) return;
    const nextTranscript = [...transcript, { speaker: "You", role: "Founder", text }];
    setTranscript(nextTranscript);
    setMessage("");
    await updateSpec(nextTranscript);
  }

  function approveVersion() {
    setSpec((current) => ({ ...current, status: "approved" }));
    setNotice(`Version ${spec.version} approved`);
  }

  function exportSpec() {
    const blob = new Blob([JSON.stringify(spec, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `${spec.name.toLowerCase().replaceAll(" ", "-")}-spec.json`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand" aria-label="Vorbis AI"><span className="brand-mark">V</span><span>vorbis<span className="brand-dot">.ai</span></span></div>
        <button className="new-project" type="button"><Plus size={17} /> New project</button>
        <nav className="side-nav" aria-label="Primary navigation">
          <button className="active" type="button" onClick={() => setView("preview")}><LayoutDashboard size={18} /> Workspace</button>
          <button type="button" onClick={() => setView("spec")}><Workflow size={18} /> Product spec <span className="nav-count">{spec.version}</span></button>
          <button type="button" onClick={() => setView("api")}><Code2 size={18} /> API contract</button>
          <button type="button"><Users size={18} /> Team</button>
        </nav>
        <div className="recent-projects">
          <p>RECENT PROJECTS</p>
          <button className="recent-active" type="button"><span className="project-swatch coral" /> Client operations</button>
          <button type="button"><span className="project-swatch green" /> Talent portal</button>
        </div>
        <div className="sidebar-footer">
          <button type="button"><Settings size={18} /> Settings</button>
          <div className="profile"><span className="avatar avatar-dark">SK</span><span><strong>Sohel Khan</strong><small>Founder workspace</small></span><MoreHorizontal size={18} /></div>
        </div>
      </aside>

      <main className="workspace">
        <header className="topbar">
          <div>
            <div className="project-title"><h1>{spec.name}</h1><ChevronDown size={16} /></div>
            <p>Meeting room / Discovery session</p>
          </div>
          <div className="topbar-actions">
            <div className={`meeting-pill ${isMeetingActive ? "live" : ""}`}><span />{isMeetingActive ? "Live meeting" : "Meeting ended"}<strong>24:18</strong></div>
            <button className="icon-button" type="button" aria-label="More project options" title="More project options"><MoreHorizontal size={19} /></button>
            <button className="end-button" type="button" onClick={() => setIsMeetingActive((active) => !active)}>
              {isMeetingActive ? <CircleStop size={17} /> : <Play size={17} />}{isMeetingActive ? "End meeting" : "Resume"}
            </button>
          </div>
        </header>

        <div className="work-grid">
          <section className="conversation-panel">
            <div className="panel-heading">
              <div><h2>Conversation</h2><p>Requirements are captured automatically</p></div>
              <div className="participant-stack"><span className="avatar avatar-coral">M</span><span className="avatar avatar-green">D</span><span className="avatar avatar-gold">S</span></div>
            </div>
            <div className="ai-status">
              <span className="ai-icon"><Sparkles size={16} /></span>
              <div><strong>Vorbis is listening</strong><p>{notice}</p></div>
              {isGenerating ? <span className="thinking-dots"><i /><i /><i /></span> : <Check size={17} className="status-check" />}
            </div>
            <div className="transcript" aria-live="polite">
              {transcript.map((item, index) => (
                <article className="transcript-item" key={`${item.speaker}-${index}`}>
                  <span className={`avatar ${index % 2 === 0 ? "avatar-coral" : "avatar-green"}`}>{item.speaker.slice(0, 1)}</span>
                  <div><p><strong>{item.speaker}</strong><small>{item.role}</small><time>{index === transcript.length - 1 ? "Now" : `${index * 3 + 2}m`}</time></p><blockquote>{item.text}</blockquote></div>
                </article>
              ))}
              <div className="decision-note"><Sparkles size={15} /><div><strong>Requirement detected</strong><p>{spec.summary}</p></div></div>
            </div>
            <form className="message-box" onSubmit={sendMessage}>
              <textarea value={message} onChange={(event) => setMessage(event.target.value)} placeholder="Add a requirement or describe a design change..." rows={2} />
              <div>
                <button className="icon-button" type="button" aria-label="Toggle microphone" title="Toggle microphone"><Mic size={18} /></button>
                <span>Enter to update the product</span>
                <button className="send-button" type="submit" aria-label="Send requirement" title="Send requirement" disabled={isGenerating}><Send size={17} /></button>
              </div>
            </form>
          </section>

          <section className="output-panel">
            <div className="output-toolbar">
              <div className="view-tabs" role="tablist" aria-label="Generated output">
                <button className={view === "preview" ? "active" : ""} onClick={() => setView("preview")} type="button"><Monitor size={16} /> Preview</button>
                <button className={view === "spec" ? "active" : ""} onClick={() => setView("spec")} type="button"><FileJson size={16} /> Spec</button>
                <button className={view === "api" ? "active" : ""} onClick={() => setView("api")} type="button"><Code2 size={16} /> API</button>
              </div>
              <div className="version-actions">
                <span>v{spec.version}</span>
                <button className="icon-button" type="button" onClick={exportSpec} aria-label="Export specification" title="Export specification"><Download size={18} /></button>
                <button className="approve-button" type="button" onClick={approveVersion} disabled={spec.status === "approved"}><Check size={16} />{spec.status === "approved" ? "Approved" : "Approve"}</button>
              </div>
            </div>
            <div className="output-canvas">
              {view === "preview" && <ProductPreview spec={spec} />}
              {view === "spec" && <SpecView spec={spec} />}
              {view === "api" && <ApiView spec={spec} />}
            </div>
          </section>
        </div>
      </main>
    </div>
  );
}

function ProductPreview({ spec }: { spec: ProductSpec }) {
  const components = spec.screens[0]?.components ?? [];
  const metrics = components.filter((component) => component.type === "metric");
  return (
    <div className="browser-frame">
      <div className="browser-bar"><span /><span /><span /><div>preview.vorbis.ai/{spec.id}</div></div>
      <div className="product-preview">
        <aside className="preview-nav"><div className="preview-logo"><span>O</span>orbit</div><p>WORKSPACE</p>{spec.screens.map((screen, index) => <button className={index === 0 ? "active" : ""} type="button" key={screen.id}><span>{index === 0 ? "⌂" : "◫"}</span>{screen.name}</button>)}</aside>
        <main className="preview-main">
          <header><div><small>MONDAY, AUGUST 11</small><h2>Good morning, Sohel</h2><p>Here is what needs your attention today.</p></div><button type="button"><Plus size={15} /> New {spec.entities[0]?.name}</button></header>
          <div className="metrics">
            {metrics.slice(0, 2).map((component, index) => <div className="metric" key={component.id}><span>{component.label}</span><strong>{index === 0 ? "24" : "08"}</strong><small><ArrowUp size={13} /> 12% this month</small></div>)}
            <div className="metric"><span>Completion rate</span><strong>86%</strong><small><ArrowUp size={13} /> 4% this month</small></div>
          </div>
          {components.some((component) => component.type === "chart") && <div className="mini-chart"><div><strong>Progress over time</strong><span>Last 6 months</span></div><svg viewBox="0 0 600 120" role="img" aria-label="Rising progress chart"><path d="M5 105 C80 88, 110 94, 170 63 S270 80, 325 45 S430 55, 595 12" fill="none" stroke="currentColor" strokeWidth="3" /><path d="M5 105 C80 88, 110 94, 170 63 S270 80, 325 45 S430 55, 595 12 L595 120 L5 120Z" fill="currentColor" opacity=".08" /></svg></div>}
          <div className="data-table">
            <div className="table-title"><div><strong>{components.find((component) => component.type === "table")?.label ?? "Recent activity"}</strong><span>Updated just now</span></div><button type="button">View all</button></div>
            {["Northstar redesign", "Acme onboarding", "Atlas research"].map((name, index) => <div className="table-row" key={name}><span className={`record-icon record-${index}`}>{name.slice(0, 1)}</span><div><strong>{name}</strong><small>{spec.entities[index % spec.entities.length]?.name ?? "Project"}</small></div><span className="record-status">In progress</span><div className="progress-track"><i style={{ width: `${72 - index * 14}%` }} /></div><strong>{72 - index * 14}%</strong></div>)}
          </div>
        </main>
      </div>
    </div>
  );
}

function SpecView({ spec }: { spec: ProductSpec }) {
  return <div className="document-view"><div className="document-kicker">PRODUCT SPECIFICATION · VERSION {spec.version}</div><h2>{spec.name}</h2><p className="document-summary">{spec.summary}</p><div className="spec-columns"><div><h3>Users & permissions</h3>{spec.actors.map((actor) => <div className="spec-row" key={actor.id}><strong>{actor.name}</strong><span>{actor.permissions.join(" · ")}</span></div>)}<h3>Core entities</h3>{spec.entities.map((entity) => <div className="spec-row" key={entity.id}><strong>{entity.name}</strong><span>{entity.fields.join(", ")}</span></div>)}</div><div><h3>Primary workflow</h3>{spec.workflows[0]?.steps.map((step, index) => <div className="workflow-step" key={step}><span>{index + 1}</span>{step}</div>)}<h3>Open questions</h3>{spec.openQuestions.map((question) => <div className="question-row" key={question}><span>?</span>{question}</div>)}</div></div></div>;
}

function ApiView({ spec }: { spec: ProductSpec }) {
  return <div className="document-view api-view"><div className="document-kicker">OPENAPI HANDOFF</div><h2>Backend contract</h2><p className="document-summary">Generated endpoints give backend developers a stable contract to implement.</p><div className="endpoint-list">{spec.apiOperations.map((operation) => <div className="endpoint" key={operation.id}><span className={`method method-${operation.method.toLowerCase()}`}>{operation.method}</span><code>{operation.path}</code><p>{operation.description}</p><ChevronDown size={17} /></div>)}</div></div>;
}