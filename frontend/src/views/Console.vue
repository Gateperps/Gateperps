<template>
  <div class="console">
    <div class="page-header">
      <div>
        <h1>Execution Console</h1>
        <p class="sub">Armed orders waiting on their gates. Nothing fires until every condition is met.</p>
      </div>
      <div class="actions">
        <button class="btn" @click="evaluate" :disabled="evaluating">{{ evaluating ? "Evaluating..." : "Evaluate now" }}</button>
        <button class="btn" @click="load">Refresh</button>
      </div>
    </div>

    <div class="tabs">
      <button v-for="t in ['armed','released','cancelled']" :key="t" :class="{ active: tab === t }" @click="tab = t; load()">
        {{ t }}
      </button>
    </div>

    <div v-if="orders.length === 0" class="empty">
      No {{ tab }} orders. <router-link to="/compose" class="link">Compose one →</router-link>
    </div>

    <div class="orders">
      <div v-for="o in orders" :key="o.id" class="order-card" :class="o.side.toLowerCase()">
        <div class="oc-head">
          <span class="oc-sym">{{ o.symbol }}</span>
          <span class="oc-side" :class="o.side.toLowerCase()">{{ o.side }}</span>
          <span class="oc-meta">${{ fmt(o.size_usd) }} · {{ o.leverage }}x</span>
          <span class="oc-logic">{{ o.gate_set.logic }}</span>
          <span class="oc-status" :class="o.status">{{ o.status }}</span>
        </div>
        <div class="oc-gates">
          <GateChip v-for="g in o.gate_set.gates" :key="g.id" :gate="g" />
        </div>
        <div v-if="o.note" class="oc-note">{{ o.note }}</div>
        <div class="oc-foot">
          <span v-if="o.status === 'released'" class="oc-release">🚪 released @ ${{ fmt(o.release_price) }} on {{ o.venue }}</span>
          <button v-if="o.status === 'armed'" class="btn-cancel" @click="cancel(o.id)">Cancel</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { listOrders, cancelOrder, evaluateOrders } from "@/api/index.js";
import GateChip from "@/components/GateChip.vue";

const orders = ref([]), tab = ref("armed"), evaluating = ref(false);
const fmt = (v) => (v ?? 0).toLocaleString("en", { maximumFractionDigits: 2 });

async function load() {
  try { orders.value = (await listOrders(tab.value)).data.orders; } catch {}
}
async function cancel(id) { try { await cancelOrder(id); await load(); } catch {} }
async function evaluate() {
  evaluating.value = true;
  try { await evaluateOrders(); await load(); } catch {} finally { evaluating.value = false; }
}
onMounted(load);
</script>

<style scoped>
.console { display: flex; flex-direction: column; gap: 20px; }
.page-header { display: flex; justify-content: space-between; align-items: flex-start; }
.page-header h1 { font-size: 18px; color: var(--accent); }
.sub { font-size: 11px; color: var(--muted); margin-top: 2px; max-width: 520px; }
.actions { display: flex; gap: 8px; }
.btn { background: var(--surface); border: 1px solid var(--border); color: var(--muted); padding: 6px 14px; border-radius: 6px; cursor: pointer; font-family: var(--font); font-size: 12px; }
.btn:hover { border-color: var(--accent); color: var(--accent); }
.btn:disabled { opacity: 0.4; cursor: not-allowed; }
.tabs { display: flex; gap: 8px; }
.tabs button { background: transparent; border: 1px solid var(--border); color: var(--muted); padding: 5px 14px; border-radius: 6px; cursor: pointer; font-family: var(--font); font-size: 11px; text-transform: capitalize; }
.tabs button.active { border-color: var(--accent); color: var(--accent); }
.empty { color: var(--muted); text-align: center; padding: 60px 0; }
.link { color: var(--accent); }
.orders { display: flex; flex-direction: column; gap: 12px; }
.order-card { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 14px; display: flex; flex-direction: column; gap: 10px; }
.order-card.long { border-left: 3px solid var(--pass); }
.order-card.short { border-left: 3px solid var(--danger); }
.oc-head { display: flex; align-items: center; gap: 10px; font-size: 12px; }
.oc-sym { font-weight: 700; }
.oc-side { font-size: 10px; padding: 1px 6px; border-radius: 3px; }
.oc-side.long { background: rgba(52,211,153,0.1); color: var(--pass); }
.oc-side.short { background: rgba(244,63,94,0.1); color: var(--danger); }
.oc-meta { color: var(--muted); }
.oc-logic { font-size: 10px; padding: 1px 6px; border-radius: 3px; background: rgba(129,140,248,0.1); color: var(--accent2); }
.oc-status { margin-left: auto; font-size: 10px; padding: 1px 6px; border-radius: 3px; text-transform: uppercase; }
.oc-status.armed { background: rgba(56,189,248,0.1); color: var(--accent); }
.oc-status.released { background: rgba(52,211,153,0.1); color: var(--pass); }
.oc-status.cancelled { background: var(--border); color: var(--muted); }
.oc-gates { display: flex; flex-wrap: wrap; gap: 6px; }
.oc-note { font-size: 11px; color: var(--muted); font-style: italic; }
.oc-foot { display: flex; align-items: center; justify-content: space-between; }
.oc-release { font-size: 11px; color: var(--pass); }
.btn-cancel { background: transparent; border: 1px solid var(--border); color: var(--muted); padding: 4px 12px; border-radius: 4px; cursor: pointer; font-family: var(--font); font-size: 11px; }
.btn-cancel:hover { border-color: var(--danger); color: var(--danger); }
</style>
