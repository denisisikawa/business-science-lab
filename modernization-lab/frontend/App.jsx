import React, {useEffect, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {request} from './client.cjs';

export function App() {
  const [rows, setRows] = useState([]);
  const [title, setTitle] = useState('Resumo sintético de capacidade');
  const [kind, setKind] = useState('summary');
  const [editing, setEditing] = useState(null);
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  // Keep the key after a transport failure: a retry must not duplicate the request.
  const [key, setKey] = useState(() => crypto.randomUUID());
  async function refresh() { setRows(await request('/api/requests')); }
  useEffect(() => { refresh().catch(e => setMessage(e.message)); }, []);
  async function act(action) {
    setBusy(true);
    try { await action(); await refresh(); }
    catch (e) { setMessage(e.message); }
    finally { setBusy(false); }
  }
  function reset() { setEditing(null); setKey(crypto.randomUUID()); }
  return <main>
    <a href="https://denisisikawa.github.io/business-science-lab/">Portfólio Denis Isikawa</a>
    <p className="eyebrow">LABORATÓRIO INDEPENDENTE · DADOS SINTÉTICOS</p>
    <h1>Modernização com interfaces claras.</h1>
    <p>React CRUD + serviço local. Nenhuma conexão com Microsoft 365 ou Databricks é feita nesta tela.</p>
    <form onSubmit={e => { e.preventDefault(); act(async () => {
      const payload = {title, kind};
      const result = editing
        ? await request('/api/requests/' + editing.id, 'PATCH', {version: editing.version, payload})
        : await request('/api/requests', 'POST', payload, key);
      setMessage(`Solicitação ${result.id}: ${result.status}`); reset();
    }); }}>
      <h2>{editing ? 'Editar solicitação pendente' : 'Nova solicitação'}</h2>
      <label>Título fictício<input maxLength={100} required value={title} onChange={e => setTitle(e.target.value)}/></label>
      <label>Serviço<select value={kind} onChange={e => setKind(e.target.value)}>
        <option value="summary">Resumo sintético</option><option value="retry-demo">Falha transitória simulada</option><option value="fail-demo">Falha persistente simulada</option>
      </select></label>
      <button disabled={busy}>{editing ? 'Salvar edição' : 'Solicitar'}</button>{editing && <button type="button" onClick={reset}>Cancelar edição</button>}
    </form>
    <section><h2>Acompanhar execução</h2>
      <p>O worker avança uma solicitação por clique. Após falha, aguarde o prazo de nova tentativa (2, 4 segundos). Três falhas levam ao estado dead. A execução é manual para permitir inspecionar cada etapa.</p>
      <button disabled={busy} onClick={() => act(async () => {
        const r = await request('/api/worker', 'POST', {}); setMessage(r.processed ? 'Etapa processada' : 'Nenhuma solicitação elegível agora');
      })}>Executar próxima etapa</button>
      <button disabled={busy} onClick={() => act(refresh)}>Atualizar lista</button>
      <a className="button" href="/api/export" target="_blank" rel="noreferrer">Inspecionar JSON analítico</a>
      <p role="status" aria-live="polite">{message}</p>
      <ul>{rows.map(row => <li key={row.id}>
        <h3>{row.title}</h3><p>{row.kind} · {row.status} · tentativa {row.attempts} · versão {row.version}</p>
        {row.result && <pre>{row.result}</pre>}{row.error && <p>Falha: {row.error}</p>}
        {row.status === 'pending' && row.attempts === 0 && <>
          <button disabled={busy} onClick={() => {setEditing(row); setTitle(row.title); setKind(row.kind);}}>Editar</button>
          <button disabled={busy} onClick={() => act(async () => {await request('/api/requests/' + row.id, 'DELETE', {version: row.version}); if (editing?.id === row.id) reset(); setMessage('Solicitação excluída; chave e trilha preservadas.');})}>Excluir</button>
        </>}
      </li>)}</ul>
    </section>
    <footer>Protótipo local sem autenticação. Use somente dados fictícios. Não publique este servidor na internet.</footer>
  </main>;
}
createRoot(document.getElementById('root')).render(<App/>);
