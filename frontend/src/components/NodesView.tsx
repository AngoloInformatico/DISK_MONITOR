import React, { useEffect, useState } from 'react';
import { Copy, Plus, RefreshCw, Server, ShieldCheck, Terminal, Trash2 } from 'lucide-react';
import { api, formatDateTime } from '../api';
import type { RemoteNode, SshNode } from '../types';

interface NodesViewProps {
  onNodesChanged: () => void;
}

export const NodesView: React.FC<NodesViewProps> = ({ onNodesChanged }) => {
  const [sshNodes, setSshNodes] = useState<SshNode[]>([]);
  const [nodes, setNodes] = useState<RemoteNode[]>([]);

  // SSH form (NAS / Remote Server)
  const [sshName, setSshName] = useState('');
  const [sshHost, setSshHost] = useState('');
  const [sshPort, setSshPort] = useState(22);
  const [sshUser, setSshUser] = useState('');
  const [sshPass, setSshPass] = useState('');
  const [scanningId, setScanningId] = useState<string | null>(null);
  const [sshMessage, setSshMessage] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  // Agent form
  const [name, setName] = useState('');
  const [hostname, setHostname] = useState('');
  const [osType, setOsType] = useState('Windows 11');
  const [description, setDescription] = useState('');
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const load = () => {
    api.getSshNodes().then(setSshNodes).catch(() => {});
    api.getNodes().then(setNodes).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreateSsh = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sshName.trim() || !sshHost.trim() || !sshUser.trim()) return;
    setSshMessage(null);
    try {
      const created = await api.createSshNode({
        name: sshName.trim(),
        host: sshHost.trim(),
        port: Number(sshPort) || 22,
        username: sshUser.trim(),
        password: sshPass,
      });
      setSshPass('');
      load();
      await handleScanSsh(created.id, created.name);
    } catch (err) {
      setSshMessage({ type: 'err', text: err instanceof Error ? err.message : 'Errore creazione nodo SSH' });
    }
  };

  const handleScanSsh = async (id: string, label: string) => {
    setScanningId(id);
    setSshMessage(null);
    try {
      const found = await api.scanSshNode(id);
      setSshMessage({
        type: 'ok',
        text: `Scansione SSH su "${label}" completata: rilevati ${found.length} dischi fisici con dati S.M.A.R.T. reali! Ora li trovi nella Dashboard.`,
      });
      load();
      onNodesChanged();
    } catch (err) {
      setSshMessage({
        type: 'err',
        text: err instanceof Error ? err.message : 'Errore durante la scansione SSH',
      });
      load();
    } finally {
      setScanningId(null);
    }
  };

  const handleDeleteSsh = async (id: string) => {
    await api.deleteSshNode(id);
    load();
    onNodesChanged();
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !hostname.trim()) return;
    await api.createNode({ name: name.trim(), hostname: hostname.trim(), os_type: osType, description: description.trim() });
    setName('');
    setHostname('');
    setDescription('');
    load();
    onNodesChanged();
  };

  const handleDelete = async (id: string) => {
    await api.deleteNode(id);
    load();
    onNodesChanged();
  };

  const copyCommand = (node: RemoteNode) => {
    const cmd = `python backend/agent/remote_agent.py --server ${window.location.origin} --node-id ${node.id} --api-key ${node.api_key}`;
    navigator.clipboard.writeText(cmd);
    setCopiedId(node.id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Multi-Nodo LAN & Connessione Diretta ZimaOS (SSH)</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Collega ZimaOS, TrueNAS, Proxmox o qualsiasi server Linux via SSH per leggere i veri dati S.M.A.R.T., temperature e settori danneggiati dei dischi fisici del NAS.
        </p>
      </div>

      {/* Direct SSH Connection Form (Recommended for ZimaOS) */}
      <form
        onSubmit={handleCreateSsh}
        className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-sky-500/40 shadow-sm space-y-4"
      >
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-2 font-bold text-sm text-sky-600 dark:text-sky-400">
            <ShieldCheck className="w-5 h-5" /> Connetti ZimaOS / NAS Linux via SSH (S.M.A.R.T. Reale)
          </div>
          <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-sky-500/15 text-sky-500 font-semibold">
            Nessun agente da installare sul NAS
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 text-xs">
          <input
            required
            placeholder="Nome (es. ZimaOS)"
            value={sshName}
            onChange={(e) => setSshName(e.target.value)}
            className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
          />
          <input
            required
            placeholder="IP / Host (es. 192.168.1.2)"
            value={sshHost}
            onChange={(e) => setSshHost(e.target.value)}
            className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono"
          />
          <input
            type="number"
            placeholder="Porta (22)"
            value={sshPort}
            onChange={(e) => setSshPort(Number(e.target.value))}
            className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono"
          />
          <input
            required
            placeholder="Utente SSH (es. root)"
            value={sshUser}
            onChange={(e) => setSshUser(e.target.value)}
            className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono"
          />
          <input
            type="password"
            placeholder="Password SSH"
            value={sshPass}
            onChange={(e) => setSshPass(e.target.value)}
            className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
          />
          <button
            type="submit"
            disabled={scanningId !== null}
            className="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold bg-sky-500 hover:bg-sky-600 text-white disabled:opacity-50"
          >
            <RefreshCw className={`w-4 h-4 ${scanningId ? 'animate-spin' : ''}`} />
            Salva & Scansiona
          </button>
        </div>

        {sshMessage && (
          <div
            className={`p-3 rounded-xl text-xs font-medium border ${
              sshMessage.type === 'ok'
                ? 'bg-emerald-500/15 border-emerald-500/30 text-emerald-600 dark:text-emerald-400'
                : 'bg-rose-500/15 border-rose-500/30 text-rose-500'
            }`}
          >
            {sshMessage.text}
          </div>
        )}
      </form>

      {/* Saved SSH Nodes List */}
      {sshNodes.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-sm font-bold uppercase tracking-wider text-slate-500">Server SSH Collegati</h2>
          {sshNodes.map((n) => (
            <div
              key={n.id}
              className="rounded-2xl p-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-3"
            >
              <div className="flex items-center gap-3">
                <div className="p-2.5 rounded-xl bg-sky-500/15 text-sky-500">
                  <Server className="w-5 h-5" />
                </div>
                <div>
                  <div className="font-bold text-sm">{n.name}</div>
                  <div className="text-xs text-slate-500 font-mono">
                    ssh://{n.username}@{n.host}:{n.port} • Dischi rilevati: {n.drive_count} • Ultima scansione: {formatDateTime(n.last_scan_at)}
                  </div>
                  {n.last_error && <div className="text-xs text-rose-500 mt-1">{n.last_error}</div>}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span
                  className={`text-xs font-bold uppercase px-2.5 py-1 rounded-full ${
                    n.status === 'online'
                      ? 'bg-emerald-500/15 text-emerald-500'
                      : n.status === 'error'
                      ? 'bg-rose-500/15 text-rose-500'
                      : 'bg-slate-200 dark:bg-slate-800 text-slate-500'
                  }`}
                >
                  {n.status}
                </span>
                <button
                  onClick={() => handleScanSsh(n.id, n.name)}
                  disabled={scanningId === n.id}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold bg-sky-500/15 text-sky-500 hover:bg-sky-500/25 disabled:opacity-50"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${scanningId === n.id ? 'animate-spin' : ''}`} />
                  Scansiona Ora
                </button>
                <button
                  onClick={() => handleDeleteSsh(n.id)}
                  className="p-2 rounded-xl text-slate-400 hover:text-rose-500 hover:bg-rose-500/10"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Optional Push Agent Form */}
      <form
        onSubmit={handleCreate}
        className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4"
      >
        <div className="flex items-center gap-2 font-bold text-sm">
          <Plus className="w-4 h-4 text-slate-400" /> Alternativa: Registra Nodo con Agente Push (remote_agent.py)
        </div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
          <input
            required
            placeholder="Nome nodo (es. Server Backup)"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
          />
          <input
            required
            placeholder="Hostname / IP"
            value={hostname}
            onChange={(e) => setHostname(e.target.value)}
            className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono"
          />
          <select
            value={osType}
            onChange={(e) => setOsType(e.target.value)}
            className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
          >
            <option value="Linux">Linux Server</option>
            <option value="Windows">Windows PC/Server</option>
            <option value="ZimaOS / TrueNAS / Proxmox">ZimaOS / TrueNAS / Proxmox</option>
          </select>
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-white"
          >
            <Server className="w-4 h-4" /> Genera Chiave Agente
          </button>
        </div>
      </form>

      {/* Push Nodes List */}
      <div className="space-y-3">
        {nodes.map((node) => (
          <div
            key={node.id}
            className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3"
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="p-2.5 rounded-xl bg-slate-100 dark:bg-slate-800 text-sky-500">
                  <Server className="w-5 h-5" />
                </div>
                <div>
                  <div className="font-bold text-sm">{node.name}</div>
                  <div className="text-xs text-slate-500 font-mono">
                    {node.hostname} • {node.os_type} • Dischi: {node.drive_count} • Ultimo contatto: {formatDateTime(node.last_seen_at)}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span
                  className={`text-xs font-bold uppercase px-2.5 py-1 rounded-full ${
                    node.status === 'online'
                      ? 'bg-emerald-500/15 text-emerald-500'
                      : 'bg-slate-200 dark:bg-slate-800 text-slate-500'
                  }`}
                >
                  {node.status}
                </span>
                <button
                  onClick={() => handleDelete(node.id)}
                  className="p-2 rounded-xl text-slate-400 hover:text-rose-500 hover:bg-rose-500/10"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>

            <div className="p-3 rounded-xl bg-slate-950 text-slate-200 font-mono text-[11px] flex items-center justify-between gap-3 overflow-x-auto">
              <div className="flex items-center gap-2 whitespace-nowrap">
                <Terminal className="w-4 h-4 text-sky-400 shrink-0" />
                <span>
                  python backend/agent/remote_agent.py --server {window.location.origin} --node-id {node.id} --api-key {node.api_key}
                </span>
              </div>
              <button
                onClick={() => copyCommand(node)}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-sky-400 shrink-0"
              >
                <Copy className="w-3.5 h-3.5" />
                {copiedId === node.id ? 'Copiato!' : 'Copia'}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
