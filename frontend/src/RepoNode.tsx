import { Handle, NodeProps, Position } from "@xyflow/react";
import { FileCode, Folder, Workflow } from "lucide-react";

type RepoNodeData = {
  label: string;
  kind: "file" | "folder";
  relativePath: string;
  metrics: {
    loc: number;
    imports: number;
    complexity: number;
  };
};

function RepoNode({ data }: NodeProps) {
  const repoData = data as RepoNodeData;
  const isFolder = repoData.kind === "folder";

  return (
    <div className={`repoNode ${isFolder ? "folder" : "file"}`}>
      <Handle type="target" position={Position.Top} />
      <div className="nodeHeader">
        {isFolder ? <Folder size={18} /> : <FileCode size={18} />}
        <strong title={repoData.label}>{repoData.label}</strong>
      </div>
      <span className="nodePath" title={repoData.relativePath}>
        {repoData.relativePath}
      </span>
      {!isFolder && (
        <div className="nodeMetrics">
          <span>{repoData.metrics.loc} LoC</span>
          <span>
            <Workflow size={12} /> {repoData.metrics.complexity}
          </span>
        </div>
      )}
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

export default RepoNode;
