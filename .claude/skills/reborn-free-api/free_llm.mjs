#!/usr/bin/env node
/**
 * 무료 추론 라우터 — NVIDIA NIM · OpenRouter · Bytez (OpenAI 호환 chat/completions)
 *
 *   node free_llm.mjs probe        키 유무 + **실제 왕복 1회씩** (한도까지 눈으로 본다)
 *   node free_llm.mjs models       OpenRouter 의 지금 무료(:free) 모델 목록
 *   node free_llm.mjs ask "질문"   무료 사슬로 한 번 물어본다
 *
 * ★★키가 있다고 되는 게 아니다 — **한도를 코드가 알아야 한다.**
 *   셋의 무료가 서로 다른 종류다(크레딧 갱신 / 분당 요청수 / 하루 횟수).
 *   그래서 공급자마다 `minGapMs` 를 두고 **요청 간격을 벌린다.** 몰아 부르면 429다.
 *
 * ★★무료 티어는 한도 초과를 **200 + 빈 본문**으로 주기도 한다.
 *   빈 응답을 성공으로 넘기면 그 위 파이프라인이 조용히 빈 결과를 쓴다 → 실패로 던진다.
 *
 * ★★쓰면 안 되는 자리 — 발행되는 문안·나레이션·제목.
 *   무료 오픈모델은 한국어 문장력이 확연히 떨어지고, 그 저하는 발행 게이트가 못 잡는다
 *   (게이트는 사실·형식만 본다). 기계가 검사할 수 있는 일에만 쓴다.
 */
import { readFileSync, existsSync } from "node:fs";
import { dirname, resolve, join } from "node:path";
import { fileURLToPath } from "node:url";

const 여기 = dirname(fileURLToPath(import.meta.url));

/** `.env` 에서 무료 백엔드 키만 읽는다(이미 환경에 있으면 건드리지 않는다). */
export function loadFreeEnv(cwd = process.cwd()) {
  const want = /^\s*(NVIDIA_NIM_API_KEY|OPENROUTER_API_KEY|BYTEZ_API_KEY|NVIDIA_NIM_MODEL|OPENROUTER_MODEL|BYTEZ_MODEL)\s*=\s*(.+)$/;
  for (const p of [join(cwd, ".env"), join(여기, ".env")]) {
    if (!existsSync(p)) continue;
    for (const line of readFileSync(p, "utf8").split(/\r?\n/)) {
      const m = line.match(want);
      if (m && !process.env[m[1]]) process.env[m[1]] = m[2].trim().replace(/^["']|["']$/g, "");
    }
  }
}

export const PROVIDERS = [
  {
    id: "nim",
    label: "NVIDIA NIM",
    envKey: "NVIDIA_NIM_API_KEY",
    url: "https://integrate.api.nvidia.com/v1/chat/completions",
    envModel: "NVIDIA_NIM_MODEL",
    // 셋 중 한국어가 가장 덜 깨진다. 무료 한도 분당 40회 → 1.6초 간격이면 안전.
    defaultModel: "meta/llama-3.3-70b-instruct",
    minGapMs: 1600,
    발급: "https://build.nvidia.com",
  },
  {
    id: "openrouter",
    label: "OpenRouter",
    envKey: "OPENROUTER_API_KEY",
    url: "https://openrouter.ai/api/v1/chat/completions",
    envModel: "OPENROUTER_MODEL",
    // ★`:free` 접미사가 붙은 것만 무료다. **목록이 자주 바뀐다** → `models` 로 확인하고 고정해라.
    defaultModel: "z-ai/glm-5.2:free",
    minGapMs: 1200,   // 분당 20회
    발급: "https://openrouter.ai/keys",
    extraHeaders: { "HTTP-Referer": "https://rebornlabs.kr", "X-Title": "REBORN free-api" },
  },
  {
    id: "bytez",
    label: "Bytez",
    envKey: "BYTEZ_API_KEY",
    url: "https://api.bytez.com/models/v2/openai/v1/chat/completions",
    envModel: "BYTEZ_MODEL",
    defaultModel: "Qwen/Qwen2.5-7B-Instruct",
    minGapMs: 800,    // 무료 칸은 동시 요청 1
    발급: "https://bytez.com",
  },
];

const _last = new Map();
async function _space(p) {
  const wait = (_last.get(p.id) || 0) + (p.minGapMs || 0) - Date.now();
  if (wait > 0) await new Promise((r) => setTimeout(r, wait));
  _last.set(p.id, Date.now());
}

const pickModel = (p) => process.env[p.envModel] || p.defaultModel;

/** 키가 있는 공급자만, 정해진 순서대로. */
export function activeProviders() {
  loadFreeEnv();
  const order = (process.env.LLM_FREE_ORDER || "nim,openrouter,bytez").split(",").map((s) => s.trim());
  const byId = new Map(PROVIDERS.map((p) => [p.id, p]));
  return order.map((id) => byId.get(id)).filter((p) => p && process.env[p.envKey]);
}

export async function callProvider(p, system, user, { json = false, maxTokens = 2000, timeoutMs } = {}) {
  await _space(p);
  const messages = [];
  if (system) messages.push({ role: "system", content: system });
  messages.push({ role: "user", content: user });
  const body = { model: pickModel(p), messages, max_tokens: maxTokens };
  if (json) body.response_format = { type: "json_object" };

  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeoutMs || Number(process.env.LLM_FREE_TIMEOUT_MS || 90000));
  let r;
  try {
    r = await fetch(p.url, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${process.env[p.envKey]}`, ...(p.extraHeaders || {}) },
      body: JSON.stringify(body),
      signal: ctl.signal,
    });
  } finally { clearTimeout(timer); }

  const text = await r.text();
  if (!r.ok) throw new Error(`${p.label} ${r.status}: ${text.slice(0, 240)}`);
  let j;
  try { j = JSON.parse(text); } catch { throw new Error(`${p.label} 응답이 JSON 이 아니다: ${text.slice(0, 200)}`); }
  const out = j?.choices?.[0]?.message?.content;
  // ★한도 초과가 200 + 빈 본문으로 오는 일이 있다. 성공으로 넘기지 않는다.
  if (typeof out !== "string" || !out.trim()) throw new Error(`${p.label} 빈 응답(무료 한도 소진 가능)`);
  if (!json) return out;
  const m = out.match(/\{[\s\S]*\}/);
  if (!m) throw new Error(`${p.label} JSON 을 못 찾았다: ${out.slice(0, 200)}`);
  return JSON.parse(m[0]);
}

/** 무료 사슬 — 키가 있는 곳을 순서대로. 전부 실패하면 던진다(호출측이 유료로 폴백한다). */
export async function freeText(system, user, opts = {}) {
  const ps = activeProviders();
  if (!ps.length) throw new Error("무료 백엔드 키가 하나도 없다 — npx --yes reborn-free-api --check");
  const errs = [];
  for (const p of ps) {
    try { return { text: await callProvider(p, system, user, opts), provider: p.id, model: pickModel(p) }; }
    catch (e) { errs.push(`${p.label}: ${e.message}`); }
  }
  throw new Error("무료 사슬 전부 실패\n  " + errs.join("\n  "));
}

export async function openRouterFreeModels() {
  const r = await fetch("https://openrouter.ai/api/v1/models");
  if (!r.ok) throw new Error(`OpenRouter models ${r.status}`);
  const j = await r.json();
  return (j.data || []).filter((m) => String(m.id).endsWith(":free"))
    .map((m) => ({ id: m.id, ctx: m.context_length })).sort((a, b) => (b.ctx || 0) - (a.ctx || 0));
}

// ── CLI ──────────────────────────────────────────────────────────────
if (process.argv[1] && resolve(process.argv[1]) === resolve(fileURLToPath(import.meta.url))) {
  const c = { g: "\x1b[32m", r: "\x1b[31m", d: "\x1b[90m", b: "\x1b[1m", 0: "\x1b[0m" };
  const cmd = process.argv[2] || "probe";
  const run = async () => {
    if (cmd === "models") {
      const ms = await openRouterFreeModels();
      console.log(`OpenRouter 무료 모델 ${ms.length}종 (상위 20)`);
      for (const m of ms.slice(0, 20)) console.log(`  ${m.id}  ctx=${m.ctx}`);
      return;
    }
    if (cmd === "ask") {
      const q = process.argv.slice(3).join(" ");
      if (!q) { console.error('쓰기: node free_llm.mjs ask "질문"'); process.exit(1); }
      const { text, provider, model } = await freeText("한국어로 간결하게 답한다.", q);
      console.log(`${c.d}[${provider} · ${model}]${c[0]}\n${text}`);
      return;
    }
    loadFreeEnv();
    console.log(`\n${c.b}무료 백엔드 실측${c[0]}${c.d} — 키만 보는 게 아니라 실제로 한 번 부른다${c[0]}\n`);
    let ok = 0;
    for (const p of PROVIDERS) {
      if (!process.env[p.envKey]) { console.log(`  ${c.d}[ ] ${p.label.padEnd(13)} 키 없음 — ${p.envKey}  →  ${p.발급}${c[0]}`); continue; }
      process.stdout.write(`  [?] ${p.label.padEnd(13)} ${pickModel(p)} … `);
      try {
        const t0 = Date.now();
        const out = await callProvider(p, "한국어로 한 단어만 답한다.", "대한민국의 수도는?", { maxTokens: 24 });
        console.log(`${c.g}OK${c[0]} ${Date.now() - t0}ms → ${JSON.stringify(out.trim().slice(0, 30))}`);
        ok++;
      } catch (e) { console.log(`${c.r}실패${c[0]} — ${e.message.slice(0, 150)}`); }
    }
    console.log(`\n  사용 가능 ${c.b}${ok} / ${PROVIDERS.length}${c[0]}\n`);
    process.exit(ok > 0 ? 0 : 1);
  };
  run().catch((e) => { console.error(e.message); process.exit(1); });
}
