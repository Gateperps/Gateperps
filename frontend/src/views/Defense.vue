<template>
  <div class="defense-view">
    <div class="page-header">
      <div>
        <h1>Liquidation Defense</h1>
        <p class="sub">Standing guards that force-reduce or exit a position when its liquidation distance crosses your floor.</p>
      </div>
      <div class="actions">
        <button class="btn" @click="evaluate" :disabled="evaluating">{{ evaluating ? "Checking..." : "Check guards" }}</button>
        <button class="btn btn-accent" @click="show = !show">+ Guard</button>
      </div>
    </div>

    <div v-if="show" class="form-panel">
      <select v-model="form.symbol" class="inp">
        <option v-for="s in markets" :key="s" :value="s">{{ s }}</option>
      </select>
      <select v-model="form.side" class="inp"><option value="LONG">LONG</option><option value="SHORT">SHORT</option></select>
      <input v-model="form.entry_price" class="inp" placeholder="Entry price" />
      <input v-model="form.leverage" class="inp" placeholder="Leverage" />
      <input v-model="form.floor_pct" class="inp" placeholder="Floor % (default 12)" />
      <select v-model="form.action" class="inp">
        <option value="alert">Alert</option><option value="reduce">Reduce</option><option value="exit">Exit</option>
      </select>
      <button class="btn btn-accent" @click="create" :disabled="creating">{{ creating ? "..." : "Create Guard" }}</button>
      <span v-if="err" class="err">{{ err }}</span>
    </div>

    <div v-if="guards.length === 0 && !show" class="empty">No defense guards.</div>
    <div class="guards">
      <div v-for="g in guards" :key="g.id" class="guard-card" :class="{ armed: g.armed_zone, triggered: g.status === 'triggered' }">
        <div class="gc-head">
          <span class="gc-sym">{{ g.symbol }}</span>
          <span class="gc-side" :class="g.side.toLowerCase()">{{ g.side }}</span>
          <span class="gc-action">{{ g.action }}</span>
          <span class="gc-status" :class="g.status">{{ g.status }}</span>
        </div>
        <div class="gc-stats">
          <div class="gs"><span class="gl">Entry</span><span class="gv">${{ fmt(g.entry_price) }}</span></div>
          <div class="gs"><span class="gl">Liq</span><span class="gv danger">${{ fmt(g.liq_price) }}</span></div>
          <div class="gs"><span class="gl">Floor</span><span class="gv">{{ g.floor_pct }}%</span></div>
          <div class="gs" v-if="g.current_liq_distance_pct !== undefined">
            <span class="gl">Now</span>
            <span class="gv" :class="g.armed_zone ? 'danger' : 'pass'">{{ g.current_liq_distance_pct }}%</span>
          </div>
        </div>
        <button v-if="g.status === 'watching'" class="btn-cancel" @click="cancel(g.id)">Cancel</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { listGuards, createGuard, cancelGuard, evaluateGuards } from "@/api/index.js";

const guards = ref([]), show = ref(false), creating = ref(false), evaluating = ref(false), err = ref(null);
const markets = ["SOL-PERP", "BTC-PERP", "ETH-PERP", "WIF-PERP", "BONK-PERP", "JUP-PERP", "JTO-PERP"];
const form = ref({ symbol: "SOL-PERP", side: "LONG", entry_price: "", leverage: "", floor_pct: "", action: "reduce" });
const fmt = (v) => (v ?? 0).toLocaleString("en", { maximumFractionDigits: 2 });

async function load() { try { guards.value = (await listGuards()).data.guards; } catch {} }
async function create() {
  if (!form.value.entry_price || !form.value.leverage) { err.value = "Entry and leverage required"; return; }
  creating.value = true; err.value = null;
  try {
    await createGuard({
      symbol: form.value.symbol, side: form.value.side,
      entry_price: parseFloat(form.value.entry_price), leverage: parseFloat(form.value.leverage),
      action: form.value.action,
      floor_pct: form.value.floor_pct ? parseFloat(form.value.floor_pct) : null,
    });
    show.value = false; await load();
  } catch (e) { err.value = e.response?.data?.error || e.message; }
  finally { creating.value = false; }
}
async function cancel(id) { try { await cancelGuard(id); await load(); } catch {} }
async function evaluate() { evaluating.value = true; try { await evaluateGuards(); await load(); } catch {} finally { evaluating.value = false; } }
onMounted(load);
</script>

<style scoped>
.defense-view { display: flex; flex-direction: column; gap: 18px; }
.page-header { display: flex; justify-content: space-between; align-items: flex-start; }
.page-header h1 { font-size: 18px; color: var(--accent); }
.sub { font-size: 11px; color: var(--muted); margin-top: 2px; max-width: 520px; }
.actions { display: flex; gap: 8px; }
.btn { background: var(--surface); border: 1px solid var(--border); color: var(--muted); padding: 6px 14px; border-radius: 6px; cursor: pointer; font-family: var(--font); font-size: 12px; }
.btn-accent { background: var(--accent); border-color: var(--accent); color: #000; font-weight: 700; }
.btn:disabled { opacity: 0.4; cursor: not-allowed; }
.form-panel { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 14px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.inp { background: var(--bg); border: 1px solid var(--border); color: var(--text); font-family: var(--font); font-size: 12px; padding: 7px 10px; border-radius: 6px; }
.err { color: var(--danger); font-size: 11px; }
.empty { color: var(--muted); text-align: center; padding: 60px 0; }
.guards { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; }
.guard-card { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 14px; display: flex; flex-direction: column; gap: 10px; }
.guard-card.armed { border-color: var(--warn); }
.guard-card.triggered { border-color: var(--danger); }
.gc-head { display: flex; align-items: center; gap: 8px; font-size: 12px; }
.gc-sym { font-weight: 700; }
.gc-side { font-size: 10px; padding: 1px 6px; border-radius: 3px; }
.gc-side.long { background: rgba(52,211,153,0.1); color: var(--pass); }
.gc-side.short { background: rgba(244,63,94,0.1); color: var(--danger); }
.gc-action { font-size: 10px; color: var(--muted); text-transform: uppercase; }
.gc-status { margin-left: auto; font-size: 10px; padding: 1px 6px; border-radius: 3px; text-transform: uppercase; }
.gc-status.watching { background: rgba(56,189,248,0.1); color: var(--accent); }
.gc-status.triggered { background: rgba(244,63,94,0.1); color: var(--danger); }
.gc-status.cancelled { background: var(--border); color: var(--muted); }
.gc-stats { display: flex; gap: 14px; }
.gs { display: flex; flex-direction: column; gap: 2px; }
.gl { font-size: 10px; color: var(--muted); text-transform: uppercase; }
.gv { font-size: 12px; }
.danger { color: var(--danger); }
.pass { color: var(--pass); }
.btn-cancel { align-self: flex-start; background: transparent; border: 1px solid var(--border); color: var(--muted); padding: 4px 12px; border-radius: 4px; cursor: pointer; font-family: var(--font); font-size: 11px; }
.btn-cancel:hover { border-color: var(--danger); color: var(--danger); }
</style>
