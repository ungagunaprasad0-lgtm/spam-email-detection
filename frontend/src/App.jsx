import React, { useEffect, useState } from 'react';
import { ShieldCheck, ScanLine, History, ChartNoAxesCombined, ArrowUpRight, ArrowRight, Mail, CircleCheck, TriangleAlert, Trash2, LoaderCircle, LockKeyhole } from 'lucide-react';

export async function api(path, options) {
  const response = await fetch(`/api/${path}`, options);
  const body = await response.json();
  if (!response.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Please check your email text and try again.');
  return body;
}
const samples = {
  spam: 'Congratulations! You have won a cash prize. Claim your exclusive reward now. Limited time offer! Visit https://example.com/claim to collect your money today.',
  ham: 'Hi team,\n\nPlease review the meeting notes before our project discussion tomorrow at 10 AM. Let me know if you have any questions about the updated schedule.\n\nThanks,\nAlex'
};
const percent = value => `${(value * 100).toFixed(1)}%`;

export default function App() {
  const [tab, setTab] = useState('analyze');
  const [text, setText] = useState('');
  const [save, setSave] = useState(false);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [health, setHealth] = useState(null);
  const [model, setModel] = useState(null);
  const [history, setHistory] = useState([]);
  const [stats, setStats] = useState({ total: 0, spam: 0, legitimate: 0 });
  async function refresh() {
    const [rows, counts] = await Promise.all([api('history'), api('stats')]);
    setHistory(rows); setStats(counts);
  }
  useEffect(() => {
    Promise.all([api('health'), refresh()]).then(async ([status]) => {
      setHealth(status);
      if (status.model_ready) setModel(await api('model'));
    }).catch(err => setError(err.message || 'Cannot reach the server.'));
  }, []);
  async function analyze(event) {
    event.preventDefault(); setBusy(true); setError(''); setResult(null);
    const submittedText = text;
    try {
      const prediction = await api('predict', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: submittedText, save_history: save }) });
      setResult(prediction);
      await refresh();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  async function clearHistory() {
    setError('');
    try { await api('history', { method: 'DELETE' }); await refresh(); }
    catch (err) { setError(err.message); }
  }
  function setEmail(value) { if (busy) return; setText(value); setResult(null); setError(''); }
  return <div className="app-shell">
    <aside className="sidebar">
      <a className="brand" href="/" aria-label="MailGuard home"><span className="brand-icon"><ShieldCheck size={25}/></span>MailGuard<span className="brand-dot">.</span></a>
      <div className="workspace-label">YOUR WORKSPACE</div>
      <nav aria-label="Main navigation">
        {[['analyze', ScanLine, 'Email analyzer'], ['history', History, 'Scan history'], ['model', ChartNoAxesCombined, 'Model insights']].map(([key, Icon, label]) =>
          <button key={key} onClick={() => setTab(key)} className={tab === key ? 'nav-item active' : 'nav-item'} aria-current={tab === key ? 'page' : undefined}><Icon size={19}/>{label}{key === 'analyze' && <span className="nav-dot"/>}</button>)}
      </nav>
      <div className="sidebar-note"><div className="mini-icon"><LockKeyhole size={19}/></div><strong>Your inbox. Your control.</strong><p>Email content is processed locally and never stored in scan history.</p><span>Built for a more focused inbox <ArrowUpRight size={14}/></span></div>
      <div className="sidebar-bottom"><span className={`status-dot ${health?.model_ready ? '' : 'offline'}`}/>{health?.model_ready ? 'Model ready' : 'Model unavailable'}<span className="version">v1.0</span></div>
    </aside>
    <main>
      <header className="topbar"><span>Workspace <span className="slash">/</span> <strong>{tab === 'analyze' ? 'Email analyzer' : tab === 'history' ? 'Scan history' : 'Model insights'}</strong></span><span className="local-badge"><span className="status-dot"/>Local workspace</span></header>
      <div className="page-content">
        <div className="page-heading"><div><div className="eyebrow">A LITTLE CLARITY FOR YOUR INBOX</div><h1>{tab === 'analyze' ? 'Good mail in. Spam out.' : tab === 'history' ? 'Your recent scans.' : 'Behind the prediction.'}</h1><p>{tab === 'analyze' ? 'Spot unwanted emails with machine learning. Paste, analyze, and stay informed.' : tab === 'history' ? 'A record of the results you chose to save. Email content stays private.' : 'Measured performance, transparent methods, and honest limitations.'}</p></div><span className="heading-icon"><ShieldCheck size={35}/></span></div>
        {error && <div className="error" role="alert"><TriangleAlert size={18}/>{error}</div>}
        {health && !health.model_ready && <div className="error">Train a model with the setup instructions, then restart the server to begin.</div>}
        <div className="stats-grid">
          {[[Mail, 'Saved scans', stats.total, 'Your analysis activity'], [ShieldCheck, 'Legitimate', stats.legitimate, 'Classified as regular mail'], [TriangleAlert, 'Spam detected', stats.spam, 'Classified as unwanted mail']].map(([Icon, label, value, caption], i) => <div className="stat-card" key={label}><span className={`stat-icon color-${i}`}><Icon size={21}/></span><div><div className="stat-label">{label}</div><strong>{value.toLocaleString()}</strong><small>{caption}</small></div></div>)}
        </div>
        {tab === 'analyze' && <div className="analysis-grid">
          <section className="card composer"><div className="card-header"><span className="section-icon"><Mail size={20}/></span><div><h2>Analyze an email</h2><p>A second opinion before you click.</p></div><span className="tag">TEXT ANALYSIS</span></div>
            <form onSubmit={analyze}><label className="field-label" htmlFor="email">Email content</label><textarea id="email" placeholder={'Paste the subject and email body here…\n\nInclude the full message for a more useful prediction.'} value={text} onChange={e => setEmail(e.target.value)} maxLength={50000} required/><div className="input-meta"><span>Subject + body recommended</span><span>{text.length.toLocaleString()} / 50,000</span></div><div className="samples"><span>Try an example</span><button type="button" onClick={() => setEmail(samples.ham)}>Legitimate email <ArrowUpRight size={13}/></button><button type="button" onClick={() => setEmail(samples.spam)}>Spam email <ArrowUpRight size={13}/></button></div><div className="composer-actions"><label className="checkbox"><input type="checkbox" checked={save} onChange={e => setSave(e.target.checked)}/>Save result to history</label><button className="primary" disabled={busy || !text.trim() || !health?.model_ready}>{busy ? <LoaderCircle className="spin" size={17}/> : <ScanLine size={17}/>} {busy ? 'Analyzing…' : 'Analyze email'} {!busy && <ArrowRight size={16}/>}</button></div></form>
            <div className="privacy-note"><LockKeyhole size={14}/>Only the result is saved when you opt in. Never the email text.</div>
          </section>
          <section className={`card result-card ${result ? 'has-result' : ''}`} aria-live="polite"><div className="result-top"><h2>Analysis result</h2><span className="tag">{result ? 'COMPLETE' : 'READY WHEN YOU ARE'}</span></div>
            {!result ? <div className="empty-result"><div className="scan-illustration"><div className="paper"><span/><span/><span/><Mail size={27}/></div><span className="float-shield"><ShieldCheck size={25}/></span></div><h3>A clearer picture, in seconds.</h3><p>Your prediction will appear here.<br/>Add an email to get started.</p><span className="waiting"><span/>Waiting for your email</span></div> : <div className={`result-body ${result.prediction === 'SPAM' ? 'spam' : 'ham'}`}>{result.prediction === 'SPAM' ? <TriangleAlert size={43}/> : <CircleCheck size={43}/>}<div className="eyebrow">MODEL CLASSIFICATION</div><h3>{result.prediction === 'SPAM' ? 'Likely spam' : 'Likely legitimate'}</h3><p>{result.prediction === 'SPAM' ? 'This message resembles unwanted mail in the training dataset.' : 'This message resembles regular mail in the training dataset.'}</p><div className="probability-label"><span>Estimated spam probability</span><strong>{percent(result.spam_probability)}</strong></div><div className="probability-track"><div style={{ width: percent(result.spam_probability) }}/></div><p className="result-warning">{result.warning} Probabilities are uncalibrated.</p></div>}
            <div className="result-footer"><span className="status-dot"/>Powered by TF-IDF + {model?.model || 'machine learning'}</div>
          </section>
        </div>}
        {tab === 'history' && <section className="card history-card"><div className="card-header"><div><h2>Saved results</h2><p>Latest 20 scans · up to 1,000 retained locally</p></div><button className="text-button" onClick={clearHistory} disabled={!history.length}><Trash2 size={16}/>Clear history</button></div>{history.length ? <div className="table-scroll"><table><thead><tr><th>Scan</th><th>Date & time</th><th>Classification</th><th>Spam probability</th></tr></thead><tbody>{history.map(row => <tr key={row.id}><td>#{row.id}</td><td>{new Date(row.created_at).toLocaleString()}</td><td><span className={`pill ${row.prediction === 'SPAM' ? 'spam' : 'ham'}`}>{row.prediction}</span></td><td>{percent(row.spam_probability)}</td></tr>)}</tbody></table></div> : <div className="empty-history"><History size={32}/><h3>No saved scans yet</h3><p>Enable “Save result to history” when you analyze an email.</p></div>}</section>}
        {tab === 'model' && <section className="card model-card"><h2>{model?.model || 'No trained model available'}</h2>{model && <><p>Selected by three-fold cross-validation on training data. Evaluated once on a separate test set.</p><div className="metric-grid">{['accuracy', 'precision', 'recall', 'f1'].map(key => <div key={key}><span>{key === 'f1' ? 'F1 score' : key}</span><strong>{percent(model.test_metrics[key])}</strong></div>)}</div><div className="model-details"><span>Training emails <strong>{model.train_rows}</strong></span><span>Test emails <strong>{model.test_rows}</strong></span><span>Cross-validation F1 <strong>{percent(model.cv_f1)}</strong></span></div><h3>Confusion matrix</h3><p>Rows: actual class. Columns: predicted class.</p><table><thead><tr><th>Actual / predicted</th><th>Legitimate</th><th>Spam</th></tr></thead><tbody>{model.test_metrics.confusion_matrix.map((row, i) => <tr key={i}><th>{i ? 'Spam' : 'Legitimate'}</th>{row.map((value, j) => <td key={j}>{value}</td>)}</tr>)}</tbody></table><div className="model-limits"><TriangleAlert size={20}/><p>{model.limitations}</p></div></>}</section>}
        <section className="how-it-works"><div><span className="eyebrow">SIMPLE INPUT. INFORMED DECISIONS.</span><h2>From message to insight.</h2></div><div className="step"><span>01</span><div><strong>Clean the text</strong><p>Normalize and prepare the email.</p></div></div><div className="step"><span>02</span><div><strong>Find the patterns</strong><p>Convert words into TF-IDF features.</p></div></div><div className="step"><span>03</span><div><strong>Get a prediction</strong><p>Classify with a trained model.</p></div></div></section>
        <footer><span>MailGuard <span className="footer-dot">·</span> A smarter first look.</span><span>Always review unexpected links and attachments carefully.</span></footer>
      </div>
    </main>
  </div>;
}
