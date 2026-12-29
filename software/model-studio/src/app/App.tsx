import React, { useCallback, useEffect, useState } from 'react';
import {
  Box,
  Circle,
  Copy,
  Cylinder,
  Download,
  Eye,
  EyeOff,
  GitBranch,
  Grid3x3,
  Layers,
  Move,
  Play,
  Redo2,
  RotateCw,
  Scale,
  Trash2,
  Undo2,
} from 'lucide-react';
import { StudioViewport } from '../viewport/StudioViewport';
import {
  DEFAULT_MATERIAL,
  DEFAULT_SCRIPTS,
  type ObjectKind,
  type StudioObject,
  type StudioSceneState,
  type TransformTool,
  type Vec3,
  type ViewportShading,
} from '../scene/types';
import { createHistory, pushHistory, redoHistory, undoHistory } from '../history/history';
import { exportSceneToGLB } from '../import-export/glb';
import { runStudioProject } from '../scripting/runner';
import { ShopCatalog } from './ShopCatalog';

function createInitialState(): StudioSceneState {
  const initialCube: StudioObject = {
    id: 'default_cube',
    name: 'Cube',
    kind: 'box',
    position: { x: 0, y: 0.5, z: 0 },
    rotation: { x: 0, y: 0, z: 0 },
    scale: { x: 1, y: 1, z: 1 },
    params: { width: 1, height: 1, depth: 1 },
    material: { ...DEFAULT_MATERIAL, color: '#6b8cae' },
    modifiers: [],
    visible: true,
    locked: false,
  };
  return {
    objects: [initialCube],
    selectedId: initialCube.id,
    mode: 'object',
    shading: 'solid',
    tool: 'translate',
    showGrid: true,
    showAxes: true,
    scripts: { ...DEFAULT_SCRIPTS },
    activeScript: 'main.py',
  };
}

let uid = 1;
const nextId = (prefix: string) => `${prefix}_${Date.now().toString(36)}_${uid++}`;

export const App: React.FC = () => {
  const [history, setHistory] = useState(() => createHistory(createInitialState()));
  const [logs, setLogs] = useState<string[]>(['Hotel3D Model Studio ready.']);
  const [showCatalog, setShowCatalog] = useState(false);
  const [showScriptPane, setShowScriptPane] = useState(true);

  const state = history.present;
  const selected = state.objects.find((o) => o.id === state.selectedId) ?? null;

  const commit = useCallback((updater: (prev: StudioSceneState) => StudioSceneState) => {
    setHistory((h) => pushHistory(h, updater(h.present)));
  }, []);

  const undo = useCallback(() => setHistory((h) => undoHistory(h)), []);
  const redo = useCallback(() => setHistory((h) => redoHistory(h)), []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'z') {
        e.preventDefault();
        if (e.shiftKey) redo();
        else undo();
      } else if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'y') {
        e.preventDefault();
        redo();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [undo, redo]);

  const addPrimitive = (kind: ObjectKind) => {
    const id = nextId(kind);
    const label = kind === 'curve' ? 'BezierCurve' : kind.charAt(0).toUpperCase() + kind.slice(1);
    const obj: StudioObject = {
      id,
      name: `${label}_${uid}`,
      kind,
      position: { x: 0, y: kind === 'curve' ? 0 : 0.6, z: 0 },
      rotation: { x: 0, y: 0, z: 0 },
      scale: { x: 1, y: 1, z: 1 },
      params:
        kind === 'curve'
          ? {
              points: [
                { x: -1.1, y: 0.3, z: 0 },
                { x: 0, y: 1.0, z: 0.35 },
                { x: 1.1, y: 0.3, z: 0 },
              ],
              radius: 0.06,
            }
          : { width: 1, height: 1, depth: 1, radius: 0.5, tubeRadius: 0.18 },
      material: { ...DEFAULT_MATERIAL, color: kind === 'curve' ? '#d4a656' : '#7a9ab8' },
      modifiers: [],
      visible: true,
      locked: false,
    };
    commit((s) => ({ ...s, objects: [...s.objects, obj], selectedId: id }));
    setLogs((l) => [...l, `Added ${obj.name}`]);
  };

  const deleteSelected = () => {
    if (!selected) return;
    commit((s) => {
      const next = s.objects.filter((o) => o.id !== selected.id);
      return { ...s, objects: next, selectedId: next[0]?.id ?? null };
    });
    setLogs((l) => [...l, `Deleted ${selected.name}`]);
  };

  const duplicateSelected = () => {
    if (!selected) return;
    const copy: StudioObject = {
      ...selected,
      id: nextId(selected.kind),
      name: `${selected.name}_copy`,
      position: { ...selected.position, x: Number((selected.position.x + 1.2).toFixed(2)) },
      material: { ...selected.material },
      modifiers: selected.modifiers.map((m) => ({ ...m })),
    };
    commit((s) => ({ ...s, objects: [...s.objects, copy], selectedId: copy.id }));
    setLogs((l) => [...l, `Duplicated ${selected.name}`]);
  };

  const handleTransformCommit = (id: string, pos: Vec3, rot: Vec3, scale: Vec3) => {
    commit((s) => ({
      ...s,
      objects: s.objects.map((o) => (o.id === id ? { ...o, position: pos, rotation: rot, scale } : o)),
    }));
  };

  const updateSelected = (patch: Partial<StudioObject>) => {
    if (!selected) return;
    commit((s) => ({
      ...s,
      objects: s.objects.map((o) => (o.id === selected.id ? { ...o, ...patch } : o)),
    }));
  };

  const handleRunScripts = () => {
    const res = runStudioProject('main.py', state.scripts, state.objects);
    setLogs((l) => [...l, ...res.logs]);
    if (!res.error) {
      commit((s) => ({ ...s, objects: res.objects }));
    }
  };

  const handleExportGLB = async () => {
    try {
      const bytes = await exportSceneToGLB(state.objects, 'hotel3d_model.glb');
      setLogs((l) => [...l, `Exported hotel3d_model.glb (${(bytes / 1024).toFixed(1)} KB)`]);
    } catch (err) {
      setLogs((l) => [...l, `GLB export failed: ${String(err)}`]);
    }
  };

  const btn: React.CSSProperties = {
    background: '#2b2f38',
    color: '#e5e7eb',
    border: '1px solid #3c4250',
    borderRadius: 4,
    padding: '4px 8px',
    fontSize: 12,
    cursor: 'pointer',
    display: 'inline-flex',
    alignItems: 'center',
    gap: 4,
  };

  const activeBtn: React.CSSProperties = { ...btn, background: '#3b82f6', borderColor: '#60a5fa' };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', width: '100vw', overflow: 'hidden' }}>
      {/* Top Toolbar */}
      <header style={{ height: 42, background: '#14161a', borderBottom: '1px solid #2b2f38', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 10px', gap: 8 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
          <strong style={{ fontSize: 13, marginRight: 6, color: '#93c5fd' }}>Hotel3D Model Studio</strong>
          <button style={btn} onClick={undo} disabled={history.past.length === 0} title="Undo (Ctrl+Z)"><Undo2 size={14} /></button>
          <button style={btn} onClick={redo} disabled={history.future.length === 0} title="Redo (Ctrl+Shift+Z)"><Redo2 size={14} /></button>
          <span style={{ width: 1, height: 18, background: '#2b2f38' }} />
          {(['translate', 'rotate', 'scale'] as TransformTool[]).map((t) => (
            <button key={t} style={state.tool === t ? activeBtn : btn} onClick={() => commit((s) => ({ ...s, tool: t }))} title={t}>
              {t === 'translate' ? <Move size={14} /> : t === 'rotate' ? <RotateCw size={14} /> : <Scale size={14} />}
            </button>
          ))}
          <span style={{ width: 1, height: 18, background: '#2b2f38' }} />
          <button style={btn} onClick={() => addPrimitive('box')}><Box size={14} />Box</button>
          <button style={btn} onClick={() => addPrimitive('sphere')}><Circle size={14} />Sphere</button>
          <button style={btn} onClick={() => addPrimitive('cylinder')}><Cylinder size={14} />Cyl</button>
          <button style={btn} onClick={() => addPrimitive('torus')}>Torus</button>
          <button style={btn} onClick={() => addPrimitive('curve')}><GitBranch size={14} />Curve</button>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          {(['solid', 'wireframe'] as ViewportShading[]).map((sh) => (
            <button key={sh} style={state.shading === sh ? activeBtn : btn} onClick={() => commit((s) => ({ ...s, shading: sh }))}>
              {sh}
            </button>
          ))}
          <button style={state.showGrid ? activeBtn : btn} onClick={() => commit((s) => ({ ...s, showGrid: !s.showGrid }))} title="Toggle Grid"><Grid3x3 size={14} /></button>
          <button style={btn} onClick={() => setShowCatalog(true)}>Katalog Kedai</button>
          <button style={btn} onClick={() => setShowScriptPane((v) => !v)}>Scripts</button>
          <button style={{ ...btn, background: '#16a34a', borderColor: '#22c55e' }} onClick={handleExportGLB}><Download size={14} />Export GLB</button>
        </div>
      </header>

      {/* Main Split Workspace */}
      <div style={{ flex: 1, display: 'flex', minHeight: 0 }}>
        {/* Left Outliner */}
        <aside style={{ width: 220, background: '#181a1f', borderRight: '1px solid #2b2f38', padding: 8, overflowY: 'auto' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11, fontWeight: 700, color: '#9ca3af', marginBottom: 6 }}>
            <Layers size={13} /> SCENE OUTLINER ({state.objects.length})
          </div>
          {state.objects.map((o) => (
            <div
              key={o.id}
              onClick={() => commit((s) => ({ ...s, selectedId: o.id }))}
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '5px 6px',
                borderRadius: 4,
                fontSize: 12,
                cursor: 'pointer',
                background: o.id === state.selectedId ? '#2563eb33' : 'transparent',
                border: o.id === state.selectedId ? '1px solid #3b82f6' : '1px solid transparent',
                marginBottom: 2,
              }}
            >
              <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{o.name}</span>
              <button
                style={{ background: 'none', border: 'none', color: '#9ca3af', cursor: 'pointer', padding: 0 }}
                onClick={(e) => {
                  e.stopPropagation();
                  commit((s) => ({
                    ...s,
                    objects: s.objects.map((x) => (x.id === o.id ? { ...x, visible: !x.visible } : x)),
                  }));
                }}
              >
                {o.visible ? <Eye size={13} /> : <EyeOff size={13} />}
              </button>
            </div>
          ))}
        </aside>

        {/* Center 3D Viewport */}
        <main style={{ flex: 1, minWidth: 0, position: 'relative' }}>
          <StudioViewport
            objects={state.objects}
            selectedId={state.selectedId}
            shading={state.shading}
            tool={state.tool}
            showGrid={state.showGrid}
            showAxes={state.showAxes}
            onSelect={(id) => commit((s) => ({ ...s, selectedId: id }))}
            onTransformCommit={handleTransformCommit}
          />
          <div style={{ position: 'absolute', left: 10, bottom: 10, fontSize: 11, color: '#9ca3af', background: '#111827aa', padding: '4px 8px', borderRadius: 4, pointerEvents: 'none' }}>
            Drag: Orbit · Right-Drag: Pan · Scroll: Zoom · Click: Select
          </div>
        </main>

        {/* Right Properties Inspector */}
        <aside style={{ width: 250, background: '#181a1f', borderLeft: '1px solid #2b2f38', padding: 10, overflowY: 'auto', fontSize: 12 }}>
          <div style={{ fontSize: 11, fontWeight: 700, color: '#9ca3af', marginBottom: 8 }}>PROPERTIES INSPECTOR</div>
          {!selected ? (
            <div style={{ color: '#6b7280' }}>No object selected.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <label>
                <div style={{ color: '#9ca3af', fontSize: 11 }}>Name</div>
                <input
                  value={selected.name}
                  onChange={(e) => updateSelected({ name: e.target.value })}
                  style={{ width: '100%', background: '#111317', color: '#e5e7eb', border: '1px solid #374151', borderRadius: 4, padding: '4px 6px' }}
                />
              </label>

              <div style={{ display: 'flex', gap: 6 }}>
                <button style={btn} onClick={duplicateSelected}><Copy size={13} />Duplicate</button>
                <button style={{ ...btn, color: '#f87171' }} onClick={deleteSelected}><Trash2 size={13} />Delete</button>
              </div>

              <div>
                <div style={{ color: '#9ca3af', fontSize: 11, marginBottom: 4 }}>Position (m)</div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 4 }}>
                  {(['x', 'y', 'z'] as const).map((axis) => (
                    <input
                      key={axis}
                      type="number"
                      step={0.1}
                      value={selected.position[axis]}
                      onChange={(e) =>
                        updateSelected({ position: { ...selected.position, [axis]: Number(e.target.value) } })
                      }
                      style={{ width: '100%', background: '#111317', color: '#e5e7eb', border: '1px solid #374151', borderRadius: 4, padding: '3px 4px' }}
                    />
                  ))}
                </div>
              </div>

              <div>
                <div style={{ color: '#9ca3af', fontSize: 11, marginBottom: 4 }}>Scale</div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 4 }}>
                  {(['x', 'y', 'z'] as const).map((axis) => (
                    <input
                      key={axis}
                      type="number"
                      step={0.1}
                      value={selected.scale[axis]}
                      onChange={(e) =>
                        updateSelected({ scale: { ...selected.scale, [axis]: Math.max(0.05, Number(e.target.value)) } })
                      }
                      style={{ width: '100%', background: '#111317', color: '#e5e7eb', border: '1px solid #374151', borderRadius: 4, padding: '3px 4px' }}
                    />
                  ))}
                </div>
              </div>

              <div style={{ borderTop: '1px solid #2b2f38', paddingTop: 8 }}>
                <div style={{ color: '#9ca3af', fontSize: 11, marginBottom: 6 }}>PBR MATERIAL</div>
                <label style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                  <span>Base Color</span>
                  <input
                    type="color"
                    value={selected.material.color}
                    onChange={(e) => updateSelected({ material: { ...selected.material, color: e.target.value } })}
                  />
                </label>
                <label style={{ display: 'block', marginBottom: 6 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span>Roughness</span><span>{selected.material.roughness.toFixed(2)}</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={1}
                    step={0.05}
                    value={selected.material.roughness}
                    onChange={(e) => updateSelected({ material: { ...selected.material, roughness: Number(e.target.value) } })}
                    style={{ width: '100%' }}
                  />
                </label>
                <label style={{ display: 'block' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span>Metalness</span><span>{selected.material.metalness.toFixed(2)}</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={1}
                    step={0.05}
                    value={selected.material.metalness}
                    onChange={(e) => updateSelected({ material: { ...selected.material, metalness: Number(e.target.value) } })}
                    style={{ width: '100%' }}
                  />
                </label>
              </div>
            </div>
          )}
        </aside>
      </div>

      {/* Bottom Multi-File Scripting & Console */}
      {showScriptPane && (
        <section style={{ height: 195, background: '#14161a', borderTop: '1px solid #2b2f38', display: 'flex' }}>
          <div style={{ width: 145, borderRight: '1px solid #2b2f38', padding: 6, overflowY: 'auto' }}>
            <div style={{ fontSize: 10, fontWeight: 700, color: '#9ca3af', marginBottom: 4 }}>SCRIPTS</div>
            {Object.keys(state.scripts).map((fn) => (
              <div
                key={fn}
                onClick={() => commit((s) => ({ ...s, activeScript: fn }))}
                style={{
                  padding: '4px 6px',
                  fontSize: 12,
                  borderRadius: 4,
                  cursor: 'pointer',
                  background: state.activeScript === fn ? '#2563eb33' : 'transparent',
                  color: state.activeScript === fn ? '#93c5fd' : '#d1d5db',
                }}
              >
                {fn}
              </div>
            ))}
            <button style={{ ...activeBtn, width: '100%', justifyContent: 'center', marginTop: 8 }} onClick={handleRunScripts}>
              <Play size={12} /> Run Project
            </button>
          </div>
          <textarea
            value={state.scripts[state.activeScript] ?? ''}
            onChange={(e) => {
              const val = e.target.value;
              const fn = state.activeScript;
              setHistory((h) => ({
                ...h,
                present: { ...h.present, scripts: { ...h.present.scripts, [fn]: val } },
              }));
            }}
            spellCheck={false}
            style={{
              flex: 1,
              background: '#0f1115',
              color: '#e5e7eb',
              border: 'none',
              padding: 8,
              fontFamily: 'ui-monospace, SFMono-Regular, monospace',
              fontSize: 12,
              resize: 'none',
              outline: 'none',
            }}
          />
          <div style={{ width: 260, borderLeft: '1px solid #2b2f38', padding: 6, overflowY: 'auto', fontFamily: 'monospace', fontSize: 11, color: '#9ca3af' }}>
            <div style={{ fontSize: 10, fontWeight: 700, marginBottom: 4 }}>CONSOLE</div>
            {logs.slice(-10).map((line, i) => (
              <div key={i} style={{ marginBottom: 2 }}>{line}</div>
            ))}
          </div>
        </section>
      )}
      {showCatalog && <ShopCatalog onClose={() => setShowCatalog(false)} />}
    </div>
  );
};
