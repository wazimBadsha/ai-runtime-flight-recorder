import { contentHash } from "../aibpe-hash.mjs";

export default function handler(req, res) {
  const run = String(req.query.run ?? "");
  console.log(JSON.stringify({ event: "cloud_demo.run.detail", run }));

  if (!["baseline", "candidate"].includes(run)) {
    return res.status(404).json({ detail: "run not found" });
  }

  const retrieval = run === "candidate" ? "docs-v3" : "docs-v2";
  const finalOutput = `answer[answer-v1|${retrieval}]`;
  const created = run === "baseline" ? 1779590400000000000 : 1779590401000000000;
  const manifest = {
    run_id: run,
    created_at_ns: created,
    schema_version: "aibpe.manifest.v1",
    runtime: { name: "aibpe-public-demo", version: "0.2.0" },
    model: { name: "demo-llm", temperature: 0.2 },
    prompt: { template: "answer-v1" },
    retrieval: { corpus: retrieval },
    memory: { snapshot: "mem-01" },
    tools: { schema: "tools-v1" },
    policy: { profile: "safe-default" },
    environment: { mode: "synthetic-demo" },
    artifacts: [],
  };
  const states = {
    model: manifest.model,
    prompt: manifest.prompt,
    retrieval: manifest.retrieval,
    memory: manifest.memory,
    tools: manifest.tools,
    policy: manifest.policy,
  };
  const payloads = [
    ["run.started", { state: states }],
    ["prompt.resolved", manifest.prompt],
    ["context.retrieved", manifest.retrieval],
    ["model.requested", { model: manifest.model, input: { prompt: manifest.prompt, retrieval: manifest.retrieval } }],
    ["model.response", { output: finalOutput }],
    ["model.final", { output: finalOutput, trajectory: ["start", "context-loaded", "model-called", "final"] }],
    ["run.completed", { status: "ok" }],
  ];

  let previousHash = null;
  const events = payloads.map(([event_type, payload], index) => {
    const event = {
      run_id: run,
      sequence: index + 1,
      event_type,
      payload,
      producer: "aibpe",
      event_id: `${run}-event-${String(index + 1).padStart(2, "0")}`,
      timestamp_ns: created + (index + 1) * 1000000,
      schema_version: "aibpe.event.v1",
      previous_hash: previousHash,
    };
    event.content_hash = contentHash(event);
    previousHash = event.content_hash;
    return event;
  });

  return res.status(200).json({
    mode: "public-demo",
    synthetic: true,
    manifest,
    events,
    evidence: {
      observed_change: run === "candidate",
      changed_dependencies: run === "candidate"
        ? [{ path: "retrieval.corpus", baseline: "docs-v2", candidate: "docs-v3" }]
        : [],
      final_output: finalOutput,
      trajectory: ["start", "context-loaded", "model-called", "final"],
      interpretation_boundary: run === "candidate"
        ? "intervention-ready; not a standalone causal claim"
        : "baseline reference",
    },
  });
}
