"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  Download,
  FileJson,
  Library,
  RefreshCw,
  Save,
  Upload,
} from "lucide-react";
import { apiClient, ApiError } from "@/lib/api";
import { DemoBadge, DemoWriteNotice, SourcePill } from "@/components/badges";
import { EmptyState, ErrorState } from "@/components/states";
import type { Preset, PresetSummary } from "@/types";

const KIND_COLORS: Record<string, string> = {
  combat: "border-rose-800/60 bg-rose-950/40 text-rose-300",
  "monte-carlo": "border-brand-800/60 bg-brand-950/40 text-brand-300",
  loot: "border-amber-800/60 bg-amber-950/40 text-amber-300",
  xp: "border-cyan-800/60 bg-cyan-950/40 text-cyan-300",
  economy: "border-emerald-800/60 bg-emerald-950/40 text-emerald-300",
  balance: "border-violet-800/60 bg-violet-950/40 text-violet-300",
};

export default function PresetsPage() {
  const [summaries, setSummaries] = useState<PresetSummary[]>([]);
  const [demo, setDemo] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selected, setSelected] = useState<Preset | null>(null);
  const [editorText, setEditorText] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const [writeDemo, setWriteDemo] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const loadList = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const { data, demo } = await apiClient.listPresets();
      setSummaries(data.presets);
      setDemo(demo);
    } catch (err) {
      setError(err instanceof ApiError ? `${err.message} (HTTP ${err.status})` : "Failed to load presets");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadList();
  }, [loadList]);

  const handleLoad = async (name: string) => {
    setNotice(null);
    try {
      const { data } = await apiClient.getPreset(name);
      setSelected(data);
      setEditorText(JSON.stringify(data, null, 2));
    } catch (err) {
      setError(err instanceof ApiError ? `${err.message} (HTTP ${err.status})` : "Failed to load preset");
    }
  };

  const handleSave = async () => {
    setNotice(null);
    setError(null);
    let parsed: Preset;
    try {
      parsed = JSON.parse(editorText) as Preset;
    } catch {
      setError("Editor content is not valid JSON.");
      return;
    }
    try {
      const { data, demo } = await apiClient.savePreset(parsed);
      setWriteDemo(demo);
      setNotice(`Saved preset "${data.preset.name}".`);
      if (!demo) await loadList();
    } catch (err) {
      setError(err instanceof ApiError ? `${err.message} (HTTP ${err.status})` : "Save failed");
    }
  };

  const handleExport = () => {
    if (!editorText) return;
    const blob = new Blob([editorText], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    let name = "config";
    try {
      name = (JSON.parse(editorText) as Preset).name || "config";
    } catch {
      /* keep default name */
    }
    a.href = url;
    a.download = `${name}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleImportFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const text = String(reader.result ?? "");
      try {
        const parsed = JSON.parse(text) as Preset;
        setSelected(parsed);
        setEditorText(JSON.stringify(parsed, null, 2));
        setNotice(`Imported "${parsed.name ?? file.name}" into the editor.`);
      } catch {
        setError("Imported file is not valid JSON.");
      }
    };
    reader.readAsText(file);
    e.target.value = "";
  };

  return (
    <div className="mx-auto max-w-7xl px-6 py-8">
      <header className="mb-6 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-ink-50">
            <Library className="h-6 w-6 text-brand-400" />
            Preset Library
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-ink-400">
            Load, edit, and save shareable JSON simulation configs. Import a file
            from disk or export the current editor contents.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {!loading && <SourcePill demo={demo} />}
          <button onClick={loadList} className="btn-secondary text-xs" title="Reload list">
            <RefreshCw className="h-4 w-4" />
          </button>
        </div>
      </header>

      <div className="grid gap-6 lg:grid-cols-[380px_1fr]">
        <aside className="space-y-3">
          {loading ? (
            <div className="space-y-3">
              {Array.from({ length: 4 }).map((_, i) => (
                <div key={i} className="card h-20 animate-pulse" />
              ))}
            </div>
          ) : error && summaries.length === 0 ? (
            <ErrorState message={error} onRetry={loadList} />
          ) : summaries.length === 0 ? (
            <EmptyState title="No presets" description="Save one from the editor to get started." />
          ) : (
            summaries.map((p) => (
              <button
                key={p.name}
                onClick={() => handleLoad(p.name)}
                className={`w-full rounded-xl border p-4 text-left transition-colors ${
                  selected?.name === p.name
                    ? "border-brand-600 bg-ink-900"
                    : "border-ink-800 bg-ink-900/50 hover:border-ink-600"
                }`}
              >
                <div className="mb-1 flex items-center justify-between gap-2">
                  <span className="font-mono text-sm font-semibold text-ink-100">{p.name}</span>
                  <span
                    className={`rounded-full border px-2 py-0.5 text-[10px] font-medium uppercase ${
                      KIND_COLORS[p.kind] ?? "border-ink-700 bg-ink-800 text-ink-300"
                    }`}
                  >
                    {p.kind}
                  </span>
                </div>
                <p className="line-clamp-2 text-xs text-ink-400">{p.description || "No description."}</p>
              </button>
            ))
          )}
        </aside>

        <section className="space-y-4">
          <div className="card">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h3 className="flex items-center gap-2 text-sm font-semibold text-ink-200">
                <FileJson className="h-4 w-4 text-ink-400" />
                Config editor
                {demo && selected && <DemoBadge />}
              </h3>
              <div className="flex flex-wrap gap-2">
                <button onClick={() => fileInputRef.current?.click()} className="btn-secondary text-xs">
                  <Upload className="h-4 w-4" /> Import
                </button>
                <button onClick={handleExport} disabled={!editorText} className="btn-secondary text-xs">
                  <Download className="h-4 w-4" /> Export
                </button>
                <button onClick={handleSave} disabled={!editorText} className="btn-primary text-xs">
                  <Save className="h-4 w-4" /> Save
                </button>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="application/json,.json"
                  className="hidden"
                  onChange={handleImportFile}
                />
              </div>
            </div>

            {!editorText ? (
              <EmptyState
                title="Select a preset to edit"
                description="Pick one from the library, or import a JSON file. The editor expects { name, kind, params }."
                icon={<FileJson className="h-8 w-8" />}
              />
            ) : (
              <textarea
                value={editorText}
                onChange={(e) => setEditorText(e.target.value)}
                spellCheck={false}
                className="h-[420px] w-full resize-y rounded-lg border border-ink-700 bg-ink-950 p-4 font-mono text-xs leading-relaxed text-ink-200 outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500"
                aria-label="Config JSON editor"
              />
            )}
          </div>

          {error && editorText && <ErrorState message={error} />}
          {notice && writeDemo && <DemoWriteNotice />}
          {notice && !writeDemo && (
            <div className="rounded-lg border border-emerald-800/50 bg-emerald-950/40 p-3 text-xs text-emerald-300">
              {notice}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
