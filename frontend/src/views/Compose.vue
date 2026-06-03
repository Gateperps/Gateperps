<template>
  <div class="compose">
    <h1>Compose a Gated Order</h1>
    <p class="sub">Describe the order in plain language. The composer compiles it into gates you can review before arming.</p>

    <div class="composer">
      <textarea v-model="intent" class="intent" rows="3"
        placeholder='e.g. "long 2000 of SOL-PERP at 5x when price drops below 140 and funding is negative and volatility isn&apos;t extreme"'></textarea>
      <button class="btn-compose" @click="compose" :disabled="composing">{{ composing ? "Compiling..." : "Compile" }}</button>
    </div>

    <div v-if="composed" class="result">
      <div class="r-summary">{{ composed.summary }}</div>
      <div class="r-spec">
        <span class="r-sym">{{ composed.symbol }}</span>
        <span class="r-side" :class="composed.side.toLowerCase()">{{ composed.side }}</span>
        <span class="r-meta">${{ composed.size_usd }} · {{ composed.leverage }}x · {{ composed.logic }}</span>
        <span class="r-conf">conf {{ (composed.confidence * 100).toFixed(0) }}%</span>
      </div>
      <div class="r-gates">
        <div v-for="(g, i) in composed.gates" :key="i" class="r-gate">
          <span class="rg-type">{{ g.gate_type }}</span>
          <span class="rg-cmp">{{ g.comparator }}</span>
          <span class="rg-thr">{{ g.threshold }}</span>
          <span v-if="g.note" class="rg-note">— {{ g.note }}</span>
        </div>
      </div>
      <button class="btn-arm" @click="arm" :disabled="arming">{{ arming ? "Arming..." : "Arm this order" }}</button>
      <span v-if="armErr" class="err">{{ armErr }}</span>
      <span v-if="armed" class="ok">✓ Order armed. See it in the Console.</span>
    </div>

    <div class="examples">
      <h3>Try these</h3>
      <button v-for="ex in examples" :key="ex" class="ex" @click="intent = ex">{{ ex }}</button>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { composeStrategy, armOrder } from "@/api/index.js";

const intent = ref(""), composing = ref(false), arming = ref(false);
const composed = ref(null), armErr = ref(null), armed = ref(false);

const examples = [
  "long SOL-PERP $2000 5x when price is below 140 and funding is negative",
  "short BTC-PERP $5000 3x when funding goes above 0.05% and volatility is not extreme",
  "long WIF-PERP $1000 4x only between 13:00 and 17:00 UTC when shorts are crowded",
];

async function compose() {
  if (!intent.value.trim()) return;
  composing.value = true; composed.value = null; armed.value = false; armErr.value = null;
  try { composed.value = (await composeStrategy(intent.value)).data; }
  catch (e) { composed.value = { summary: e.message, symbol: "", side: "LONG", size_usd: 0, leverage: 1, logic: "ALL", gates: [], confidence: 0 }; }
  finally { composing.value = false; }
}

async function arm() {
  if (!composed.value || composed.value.gates.length === 0) { armErr.value = "Nothing to arm"; return; }
  arming.value = true; armErr.value = null;
  try {
    await armOrder({
      symbol: composed.value.symbol, side: composed.value.side,
      size_usd: composed.value.size_usd, leverage: composed.value.leverage,
      logic: composed.value.logic, gates: composed.value.gates,
      note: composed.value.summary,
    });
    armed.value = true;
  } catch (e) { armErr.value = e.response?.data?.error || e.message; }
  finally { arming.value = false; }
}
</script>

<style scoped>
.compose { max-width: 640px; margin: 0 auto; display: flex; flex-direction: column; gap: 14px; }
h1 { font-size: 20px; color: var(--accent); }
.sub { font-size: 12px; color: var(--muted); }
.composer { display: flex; flex-direction: column; gap: 8px; }
.intent { background: var(--surface); border: 1px solid var(--border); color: var(--text); font-family: var(--font); font-size: 12px; padding: 12px; border-radius: 8px; resize: vertical; }
.btn-compose { align-self: flex-start; background: var(--accent); border: none; color: #000; font-weight: 700; padding: 8px 18px; border-radius: 6px; cursor: pointer; font-family: var(--font); font-size: 12px; }
.btn-compose:disabled { opacity: 0.4; cursor: not-allowed; }
.result { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 16px; display: flex; flex-direction: column; gap: 10px; }
.r-summary { font-size: 13px; line-height: 1.6; }
.r-spec { display: flex; gap: 10px; align-items: center; font-size: 12px; border-top: 1px solid var(--border); padding-top: 8px; }
.r-sym { font-weight: 700; }
.r-side { font-size: 10px; padding: 1px 6px; border-radius: 3px; }
.r-side.long { background: rgba(52,211,153,0.1); color: var(--pass); }
.r-side.short { background: rgba(244,63,94,0.1); color: var(--danger); }
.r-meta { color: var(--muted); }
.r-conf { margin-left: auto; color: var(--accent); }
.r-gates { display: flex; flex-direction: column; gap: 4px; }
.r-gate { font-size: 12px; display: flex; gap: 8px; align-items: center; }
.rg-type { color: var(--accent); }
.rg-cmp { color: var(--muted); }
.rg-note { color: var(--muted); font-size: 11px; }
.btn-arm { background: var(--pass); border: none; color: #000; font-weight: 700; padding: 9px; border-radius: 6px; cursor: pointer; font-family: var(--font); font-size: 12px; margin-top: 4px; }
.btn-arm:disabled { opacity: 0.4; cursor: not-allowed; }
.err { color: var(--danger); font-size: 11px; }
.ok { color: var(--pass); font-size: 12px; }
.examples { display: flex; flex-direction: column; gap: 6px; margin-top: 8px; }
.examples h3 { font-size: 12px; color: var(--muted); }
.ex { text-align: left; background: var(--surface); border: 1px solid var(--border); color: var(--muted); padding: 8px 12px; border-radius: 6px; cursor: pointer; font-family: var(--font); font-size: 11px; }
.ex:hover { border-color: var(--accent); color: var(--text); }
</style>
