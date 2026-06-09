import { useCallback, useMemo, useState } from "react";
import {
  Background,
  Controls,
  Edge,
  MiniMap,
  Node,
  ReactFlow,
  ReactFlowProvider,
  useEdgesState,
  useNodesState
} from "@xyflow/react";
import { Brain, FolderSearch, GitBranch, Loader2, RefreshCw } from "lucide-react";
import RepoNode from "./RepoNode";

const API_BASE = "";

type RepoStats = {
  files: number;
  folders: number;
  linesOfCode: number;
};

type GraphResponse = {
  root: string;
  nodes: Node[];
  edges: Edge[];
  stats: RepoStats;
};

type SelectedFile = {
  label: string;
  path: string;
  relativePath: string;
  metrics: {
    loc: number;
    imports: number;
    complexity: number;
  };
};

const demoPath = "C:/path/to/your/repository";

function App() {
  const [repoPath, setRepoPath] = useState("");
  const [stats, setStats] = useState<RepoStats | null>(null);
  const [root, setRoot] = useState("");
  const [selectedFile, setSelectedFile] = useState<SelectedFile | null>(null);
  const [summary, setSummary] = useState("Select a file node to generate a short AI summary.");
  const [loadingGraph, setLoadingGraph] = useState(false);
  const [loadingSummary, setLoadingSummary] = useState(false);
  const [error, setError] = useState("");
  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);

  const nodeTypes = useMemo(() => ({ repoNode: RepoNode }), []);

  const analyze = useCallback(async () => {
    setLoadingGraph(true);
    setError("");
    setSelectedFile(null);
    setSummary("Select a file node to generate a short AI summary.");
    try {
      const response = await fetch(`${API_BASE}/api/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: repoPath })
      });
      if (!response.ok) {
        const body = await response.json();
        throw new Error(body.detail ?? "Unable to analyze repository.");
      }
      const graph: GraphResponse = await response.json();
      setRoot(graph.root);
      setStats(graph.stats);
      setNodes(layoutNodes(graph.nodes));
      setEdges(graph.edges);
    } catch (event) {
      setError(event instanceof Error ? event.message : "Unexpected error.");
    } finally {
      setLoadingGraph(false);
    }
  }, [repoPath, setEdges, setNodes]);

  const summarize = useCallback(async (node: Node) => {
    const data = node.data as SelectedFile & { kind: string };
    if (data.kind !== "file") {
      setSelectedFile(null);
      setSummary("Select a file node to generate a short AI summary.");
      return;
    }
    setSelectedFile(data);
    setLoadingSummary(true);
    setSummary("");
    try {
      const response = await fetch(`${API_BASE}/api/summarize`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: data.path })
      });
      if (!response.ok) {
        const body = await response.json();
        throw new Error(body.detail ?? "Unable to summarize file.");
      }
      const payload = await response.json();
      setSummary(payload.summary);
    } catch (event) {
      setSummary(event instanceof Error ? event.message : "Unexpected summary error.");
    } finally {
      setLoadingSummary(false);
    }
  }, []);

  return (
    <ReactFlowProvider>
      <main className="shell">
        <aside className="sidebar">
          <div className="brand">
            <GitBranch size={28} />
            <div>
              <h1>Repo Visualiser</h1>
              <p>Structure, dependencies, metrics, and AI summaries.</p>
            </div>
          </div>

          <label className="field">
            <span>Repository path</span>
            <input
              value={repoPath}
              onChange={(event) => setRepoPath(event.target.value)}
              placeholder={demoPath}
            />
          </label>

          <button className="primary" onClick={analyze} disabled={loadingGraph || !repoPath.trim()}>
            {loadingGraph ? <Loader2 className="spin" size={18} /> : <FolderSearch size={18} />}
            Analyze repository
          </button>

          {error && <div className="error">{error}</div>}

          <div className="stats">
            <Metric label="Files" value={stats?.files ?? 0} />
            <Metric label="Folders" value={stats?.folders ?? 0} />
            <Metric label="LoC" value={stats?.linesOfCode ?? 0} />
          </div>

          <section className="panel">
            <div className="panelTitle">
              <Brain size={18} />
              <h2>AI summary</h2>
            </div>
            {selectedFile && (
              <div className="selected">
                <strong>{selectedFile.label}</strong>
                <span>{selectedFile.relativePath}</span>
                <div>
                  LoC {selectedFile.metrics.loc} · Imports {selectedFile.metrics.imports} · Complexity{" "}
                  {selectedFile.metrics.complexity}
                </div>
              </div>
            )}
            <p className="summary">
              {loadingSummary ? (
                <>
                  <Loader2 className="spin" size={16} /> Asking AI for the short version...
                </>
              ) : (
                summary
              )}
            </p>
          </section>
        </aside>

        <section className="canvas">
          <header className="topbar">
            <div>
              <span>Current root</span>
              <strong>{root || "No repository analyzed yet"}</strong>
            </div>
            <button className="ghost" onClick={analyze} disabled={loadingGraph || !repoPath.trim()} title="Refresh">
              <RefreshCw size={18} />
            </button>
          </header>
          <ReactFlow
            nodes={nodes}
            edges={edges}
            nodeTypes={nodeTypes}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onNodeClick={(_, node) => summarize(node)}
            fitView
          >
            <Background />
            <Controls />
            <MiniMap nodeStrokeWidth={3} zoomable pannable />
          </ReactFlow>
        </section>
      </main>
    </ReactFlowProvider>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="metric">
      <strong>{value.toLocaleString()}</strong>
      <span>{label}</span>
    </div>
  );
}

function layoutNodes(nodes: Node[]) {
  const columns = 5;
  return nodes.map((node, index) => ({
    ...node,
    position: {
      x: (index % columns) * 250,
      y: Math.floor(index / columns) * 150
    }
  }));
}

export default App;
