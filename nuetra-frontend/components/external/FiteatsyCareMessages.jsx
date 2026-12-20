import { useEffect, useState } from 'react';
import { MessageCircle, RefreshCw, Send } from 'lucide-react';
import { getFiteatsyCareMessages, markFiteatsyCareMessagesRead, sendFiteatsyCareMessage } from '../../lib/practiceOperationsApi';

const charCount = (value) => Array.from(value).length;

export function FiteatsyCareMessages({ connectionId, onOpenHealthContext }) {
  const [data, setData] = useState({ messages: [], unread_count: 0 });
  const [text, setText] = useState('');
  const [state, setState] = useState({ status: 'loading', error: '' });
  const load = async () => {
    setState({ status: 'loading', error: '' });
    try {
      const next = await getFiteatsyCareMessages(connectionId);
      setData(next);
      setState({ status: 'ready', error: '' });
    } catch (error) {
      setState({ status: 'failed', error: error.message || 'Care messages could not be loaded.' });
    }
  };
  useEffect(() => { void load(); }, [connectionId]);
  const send = async (event) => {
    event.preventDefault();
    const body = text.trim();
    if (!body || charCount(body) > 160) return;
    setState({ status: 'sending', error: '' });
    try {
      await sendFiteatsyCareMessage(connectionId, { text: body });
      setText('');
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
  return <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm" aria-labelledby="fiteatsy-care-messages-title">
    <div className="flex flex-wrap items-center justify-between gap-3"><div><div className="flex items-center gap-2"><MessageCircle size={18} className="text-violet-700"/><h3 id="fiteatsy-care-messages-title" className="font-semibold">Fiteatsy Care messages</h3></div><p className="mt-1 text-sm text-slate-500">Client-sent, connection-scoped messages. Replies are limited to text.</p></div><div className="flex gap-2"><button onClick={()=>void load()} className="inline-flex min-h-11 items-center gap-1.5 rounded-lg border border-slate-200 px-3 text-xs font-semibold"><RefreshCw size={14}/>Refresh</button>{data.unread_count>0&&<button onClick={()=>void markRead()} className="min-h-11 rounded-lg border border-violet-200 px-3 text-xs font-semibold text-violet-800">Mark {data.unread_count} read</button>}</div></div>
    {state.status==='loading'&&data.messages.length===0?<p className="mt-4 text-sm text-slate-500">Loading messages…</p>:null}
    {state.error?<p role="alert" className="mt-4 rounded-xl bg-rose-50 p-3 text-sm text-rose-800">{state.error}</p>:null}
    <div className="mt-4 space-y-3">{data.messages.length===0?<p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-500">No Care messages have been sent through this connection.</p>:data.messages.map(message=><article key={message.id} className={`rounded-xl p-4 ${message.sender_type==='CLIENT'?'bg-violet-50':'bg-slate-50'}`}><div className="flex items-center justify-between gap-3"><strong className="text-sm">{message.sender_type==='CLIENT'?'Client':'You'}</strong><span className="text-xs text-slate-500">{message.sent_at?new Date(message.sent_at).toLocaleString():'Sent'}</span></div><p className="mt-2 whitespace-pre-wrap text-sm text-slate-800">{message.body}</p>{message.evidence_references?.length?<div className="mt-3 rounded-lg border border-violet-100 bg-white p-3"><p className="text-xs font-semibold text-violet-900">Shared health references</p><p className="mt-1 text-xs text-slate-600">{message.evidence_references.map(reference=>reference.kind.replaceAll('_',' ')).join(' · ')}</p><button onClick={onOpenHealthContext} className="mt-2 min-h-9 rounded-lg border border-violet-200 px-3 text-xs font-semibold text-violet-800">View shared health context</button></div>:null}</article>)}</div>
    <form onSubmit={send} className="mt-4 border-t border-slate-100 pt-4"><label className="text-sm font-semibold" htmlFor={`fiteatsy-care-message-${connectionId}`}>Reply to client</label><textarea id={`fiteatsy-care-message-${connectionId}`} value={text} onChange={(event)=>setText(event.target.value)} maxLength={320} rows={3} placeholder="Write a concise text reply" className="mt-2 w-full rounded-xl border border-slate-200 p-3 text-sm"/><div className="mt-2 flex items-center justify-between gap-3"><p className="text-xs text-slate-500">{charCount(text.trim())}/160 Unicode characters</p><button disabled={!text.trim()||charCount(text.trim())>160||state.status==='sending'} className="inline-flex min-h-11 items-center gap-2 rounded-lg bg-slate-950 px-4 text-sm font-semibold text-white disabled:opacity-40"><Send size={15}/>{state.status==='sending'?'Sending…':'Send reply'}</button></div></form>
  </section>;
}
