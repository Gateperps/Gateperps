<template>
  <div class="market-view">
    <div class="page-header">
      <h1>Market State</h1>
      <button class="btn" @click="load">Refresh</button>
    </div>
    <p class="sub">The live values every gate evaluates against.</p>
    <div v-if="markets.length === 0" class="empty">Loading...</div>
    <table class="table" v-if="markets.length > 0">
      <thead>
        <tr><th>Symbol</th><th>Mark</th><th>Funding 8h</th><th>Funding Ann</th><th>Volatility</th><th>Regime</th><th>OI Imb</th></tr>
      </thead>
      <tbody>
        <tr v-for="m in markets" :key="m.symbol">
          <td class="sym">{{ m.symbol }}</td>
          <td>${{ fmt(m.mark_price) }}</td>
          <td :class="m.funding_rate_8h >= 0 ? 'up' : 'down'">{{ (m.funding_rate_8h * 100).toFixed(4) }}%</td>
          <td :class="m.funding_rate_ann >= 0 ? 'up' : 'down'">{{ m.funding_rate_ann.toFixed(1) }}%</td>
          <td>{{ m.volatility_pct.toFixed(1) }}%</td>
          <td><span class="regime" :class="m.vol_regime">{{ m.vol_regime }}</span></td>
          <td :class="m.oi_imbalance >= 0 ? 'up' : 'down'">{{ (m.oi_imbalance * 100).toFixed(1) }}%</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { getMarkets } from "@/api/index.js";

const markets = ref([]);
const fmt = (v) => (v ?? 0).toLocaleString("en", { maximumFractionDigits: v >= 1000 ? 0 : 4 });

async function load() {
  try { markets.value = (await getMarkets()).data.markets; } catch {}
}
onMounted(load);
</script>

<style scoped>
.market-view { display: flex; flex-direction: column; gap: 16px; }
.page-header { display: flex; justify-content: space-between; align-items: center; }
.page-header h1 { font-size: 18px; color: var(--accent); }
.sub { font-size: 11px; color: var(--muted); }
.btn { background: var(--surface); border: 1px solid var(--border); color: var(--muted); padding: 6px 14px; border-radius: 6px; cursor: pointer; font-family: var(--font); font-size: 12px; }
.empty { color: var(--muted); text-align: center; padding: 60px 0; }
.table { width: 100%; border-collapse: collapse; font-size: 12px; }
.table th { text-align: left; color: var(--muted); font-size: 10px; text-transform: uppercase; letter-spacing: 0.5px; padding: 8px 12px; border-bottom: 1px solid var(--border); }
.table td { padding: 8px 12px; border-bottom: 1px solid var(--border); }
.sym { font-weight: 700; color: var(--text); }
.up { color: var(--pass); }
.down { color: var(--danger); }
.regime { font-size: 10px; padding: 1px 6px; border-radius: 3px; text-transform: uppercase; }
.regime.low { background: rgba(52,211,153,0.1); color: var(--pass); }
.regime.medium { background: rgba(56,189,248,0.1); color: var(--accent); }
.regime.high { background: rgba(251,191,36,0.1); color: var(--warn); }
.regime.extreme { background: rgba(244,63,94,0.1); color: var(--danger); }
</style>
