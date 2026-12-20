import { useEffect, useRef, useState } from 'react';
import { MessageCircle, RefreshCw, Send } from 'lucide-react';
import { getFiteatsyCareEvidence, getFiteatsyCareMessageTemplates, getFiteatsyCareMessages, markFiteatsyCareMessagesRead, sendFiteatsyCareMessage } from '../../lib/practiceOperationsApi';

const charCount = (value) => Array.from(value).length;
const messageDay = (value) => value ? new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric', year: 'numeric' }).format(new Date(value)) : 'Earlier';
const mergeMessages = (older, current) => {
  const byId = new Map();
  [...older, ...current].forEach((message) => byId.set(message.id, message));
  return [...byId.values()].sort((left, right) => String(left.sent_at || '').localeCompare(String(right.sent_at || '')));
};

export function FiteatsyCareMessages({ connectionId, onOpenHealthContext }) {
  const [data, setData] = useState({ messages: [], unread_count: 0, page: null });
  const [text, setText] = useState('');
  const [templates, setTemplates] = useState([]);
  const [evidence, setEvidence] = useState([]);
  const [templateId, setTemplateId] = useState('');
  const [selectedEvidenceIds, setSelectedEvidenceIds] = useState([]);
  const [state, setState] = useState({ status: 'loading', error: '' });
  const [loadingEarlier, setLoadingEarlier] = useState(false);
  const mountedRef = useRef(true);
  const requestRef = useRef(0);
  useEffect(() => () => { mountedRef.current = false; }, []);
  const load = async ({ before, append = false } = {}) => {
    const request = ++requestRef.current;
    if (append) setLoadingEarlier(true);
    else setState({ status: 'loading', error: '' });
    try {
      const [next, templateResponse, evidenceResponse] = await Promise.all([
        getFiteatsyCareMessages(connectionId, { limit: 30, before }),
        append ? Promise.resolve(null) : getFiteatsyCareMessageTemplates(connectionId).catch(() => ({ items: [] })),
        append ? Promise.resolve(null) : getFiteatsyCareEvidence(connectionId).catch(() => ({ evidence: [] })),
      ]);
      if (!mountedRef.current || request !== requestRef.current) return;
      setData((current) => append ? { ...next, messages: mergeMessages(next.messages || [], current.messages || []) } : next);
      if (!append) {
        setTemplates(Array.isArray(templateResponse?.items) ? templateResponse.items : []);
        setEvidence(Array.isArray(evidenceResponse?.evidence) ? evidenceResponse.evidence : []);
      }
      setState({ status: 'ready', error: '' });
    } catch (error) {
      if (mountedRef.current && request === requestRef.current) setState({ status: 'failed', error: error.message || 'Care messages could not be loaded.' });
    } finally {
      if (mountedRef.current && request === requestRef.current) setLoadingEarlier(false);
    }
  };
  useEffect(() => { void load(); }, [connectionId]);
  const send = async (event) => {
    event.preventDefault();
    const body = text.trim();
    if (!body || charCount(body) > 4000) return;
    setState({ status: 'sending', error: '' });
    try {
      await sendFiteatsyCareMessage(connectionId, {
        text: body,
        ...(templateId ? { template_id: templateId } : {}),
        evidence_references: evidence.filter(item => selectedEvidenceIds.includes(item.id)).map(({ id, kind, scope }) => ({ id, kind, scope })),
      });
      setText(''); setTemplateId(''); setSelectedEvidenceIds([]);
      await load();
    } catch (error) {
      setState({ status: 'failed', error: error.message || 'Care reply could not be sent.' });
    }
  };
  const markRead = async () => {
    try {
      await markFiteatsyCareMessagesRead(connectionId);
      await load();
    } catch (error) { setState({ status: 'failed', error: error.message || 'Messages could not be marked as read.' }); }
  };
  const loadEarlier = () => {
    const cursor = data.page?.next_cursor;
    if (!cursor || loadingEarlier) return;
    void load({ before: cursor, append: true });
  };
  return <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm" aria-labelledby="fiteatsy-care-messages-title">
    <div className="flex flex-wrap items-center justify-between gap-3"><div><div className="flex items-center gap-2"><MessageCircle size={18} className="text-violet-700"/><h3 id="fiteatsy-care-messages-title" className="font-semibold">Fiteatsy Care messages</h3></div><p className="mt-1 text-sm text-slate-500">Connection-scoped professional communication. You can initiate a message at any time.</p></div><div className="flex gap-2"><button onClick={()=>void load()} className="inline-flex min-h-11 items-center gap-1.5 rounded-lg border border-slate-200 px-3 text-xs font-semibold"><RefreshCw size={14}/>Refresh</button>{data.unread_count>0&&<button onClick={()=>void markRead()} className="min-h-11 rounded-lg border border-violet-200 px-3 text-xs font-semibold text-violet-800">Mark {data.unread_count} read</button>}</div></div>
    {state.status==='loading'&&data.messages.length===0?<p className="mt-4 text-sm text-slate-500">Loading messages…</p>:null}
    {state.error?<p role="alert" className="mt-4 rounded-xl bg-rose-50 p-3 text-sm text-rose-800">{state.error}</p>:null}
    <div className="mt-4 space-y-3">{data.page?.has_more?<button onClick={loadEarlier} disabled={loadingEarlier} className="mx-auto block min-h-9 rounded-lg border border-violet-200 px-3 text-xs font-semibold text-violet-800 disabled:opacity-40">{loadingEarlier?'Loading earlier messages…':'Load earlier messages'}</button>:null}{data.messages.length===0?<p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-500">No Care messages have been sent through this connection.</p>:data.messages.map((message,index)=><div key={message.id}>{index===0||messageDay(data.messages[index-1].sent_at)!==messageDay(message.sent_at)?<p className="text-center text-xs text-slate-500">{messageDay(message.sent_at)}</p>:null}<article className={`rounded-xl p-4 ${message.sender_type==='CLIENT'?'bg-violet-50':'bg-slate-50'}`}><div className="flex items-center justify-between gap-3"><strong className="text-sm">{message.sender_type==='CLIENT'?'Client':'You'}</strong><span className="text-xs text-slate-500">{message.sent_at?new Date(message.sent_at).toLocaleString():'Sent'}</span></div><p className="mt-2 whitespace-pre-wrap text-sm text-slate-800">{message.body}</p>{message.evidence_references?.length?<div className="mt-3 rounded-lg border border-violet-100 bg-white p-3"><p className="text-xs font-semibold text-violet-900">Shared health references</p><p className="mt-1 text-xs text-slate-600">{message.evidence_references.map(reference=>reference.kind.replaceAll('_',' ')).join(' · ')}</p><button onClick={onOpenHealthContext} className="mt-2 min-h-9 rounded-lg border border-violet-200 px-3 text-xs font-semibold text-violet-800">View shared health context</button></div>:null}</article></div>)}</div>
    <form onSubmit={send} className="mt-4 border-t border-slate-100 pt-4"><label className="text-sm font-semibold" htmlFor={`fiteatsy-care-message-${connectionId}`}>Message client</label>{templates.length?<select value={templateId} onChange={(event)=>{const next=event.target.value;setTemplateId(next);const template=templates.find(item=>item.id===next);if(template)setText(template.body);}} className="mt-2 min-h-11 w-full rounded-lg border border-slate-200 px-3 text-sm"><option value="">Start with a Care template (optional)</option>{templates.map(template=><option key={template.id} value={template.id}>{template.category?`${template.category.replaceAll('_',' ')} · ${template.label}`:template.label}</option>)}</select>:null}{evidence.length?<fieldset className="mt-3"><legend className="text-xs font-semibold text-slate-600">Attach consented Care evidence (optional)</legend><div className="mt-2 flex flex-wrap gap-2">{evidence.map(item=><label key={item.id} className="inline-flex min-h-9 items-center gap-2 rounded-lg border border-violet-100 bg-violet-50 px-3 text-xs text-violet-900"><input type="checkbox" checked={selectedEvidenceIds.includes(item.id)} onChange={()=>setSelectedEvidenceIds(current=>current.includes(item.id)?current.filter(id=>id!==item.id):[...current,item.id])}/>{item.title}</label>)}</div></fieldset>:null}<textarea id={`fiteatsy-care-message-${connectionId}`} value={text} onChange={(event)=>{const next=event.target.value;setText(next);if(templateId&&templates.find(item=>item.id===templateId)?.body!==next)setTemplateId('');}} maxLength={4000} rows={3} placeholder="Write a clear, supportive message" className="mt-2 w-full rounded-xl border border-slate-200 p-3 text-sm"/><div className="mt-2 flex items-center justify-between gap-3"><p className="text-xs text-slate-500">{charCount(text.trim())}/4000 Unicode characters</p><button disabled={!text.trim()||charCount(text.trim())>4000||state.status==='sending'} className="inline-flex min-h-11 items-center gap-2 rounded-lg bg-slate-950 px-4 text-sm font-semibold text-white disabled:opacity-40"><Send size={15}/>{state.status==='sending'?'Sending…':'Send message'}</button></div></form>
  </section>;
}
