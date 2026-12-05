// A stub OpenAI-compatible provider for e2e/llm-providers.spec.ts: it plays a model so the Settings
// and chat flow can be tested with no network and no real key. It is NOT an AI: it answers every
// request with a scripted DesignAction (a wheel whose diameter is the first "<n> mm" in the
// request). Start it, then start the backend with
//   FORGE_LLM_BASE_URL=http://127.0.0.1:8399/v1 FORGE_LLM_MODEL=stub-model
// Keys: "stub-good-key-0001" is accepted, anything else is answered with 401.
import http from "node:http";

const PORT = Number(process.env.STUB_PORT || 8399);
const GOOD = "Bearer stub-good-key-0001";

function send(res, status, body) {
  res.writeHead(status, { "Content-Type": "application/json" });
  res.end(JSON.stringify(body));
}

http.createServer((req, res) => {
  let raw = "";
  req.on("data", (c) => { raw += c; });
  req.on("end", () => {
    const auth = req.headers.authorization;
    if (auth && auth !== GOOD) return send(res, 401, { error: { message: "invalid key", code: "invalid_api_key" } });
    if (req.method === "GET" && req.url === "/v1/models") return send(res, 200, { object: "list", data: [{ id: "stub-model" }] });
    if (req.method === "POST" && req.url === "/v1/chat/completions") {
      const body = JSON.parse(raw || "{}");
      const last = String(body.messages?.at(-1)?.content || "");
      const ask = last.split("New request:").at(-1) || last;
      const d = Number((ask.match(/(\d+(?:\.\d+)?)\s*mm/) || [])[1] || 65);
      const action = { action: "create", template: "wheel", name: "Stub wheel", material: "",
        param_updates: [{ name: "diameter", value: d }], features_json: "",
        explanation: `Stub provider: a ${d} mm wheel (scripted reply, not a model).`,
        assumptions: [], warnings: [], load_n: 0, target_sf: 0, max_deflection_mm: 0 };
      return send(res, 200, { model: "stub-model", choices: [{ index: 0, finish_reason: "stop",
        message: { role: "assistant", content: JSON.stringify(action) } }],
        usage: { prompt_tokens: 1, completion_tokens: 1 } });
    }
    send(res, 404, { error: { message: "not found" } });
  });
}).listen(PORT, "127.0.0.1", () => console.log(`stub OpenAI-compatible provider on ${PORT}`));
