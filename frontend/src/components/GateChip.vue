<template>
  <span class="gate-chip" :class="gate.last_passed ? 'pass' : 'pending'">
    <span class="g-type">{{ gate.gate_type }}</span>
    <span class="g-cmp">{{ gate.comparator }}</span>
    <span class="g-thr">{{ gate.threshold }}</span>
    <span v-if="gate.last_value !== null" class="g-val">({{ fmtVal(gate.last_value) }})</span>
    <span class="g-mark">{{ gate.last_passed ? "✓" : "·" }}</span>
  </span>
</template>

<script setup>
defineProps({ gate: { type: Object, required: true } });
const fmtVal = (v) => Math.abs(v) < 0.01 && v !== 0 ? v.toExponential(2) : (v ?? 0).toFixed(2);
</script>

<style scoped>
.gate-chip { display: inline-flex; align-items: center; gap: 5px; font-size: 11px; padding: 3px 8px; border-radius: 5px; border: 1px solid var(--border); }
.gate-chip.pass { border-color: var(--pass); background: rgba(52,211,153,0.08); }
.gate-chip.pending { color: var(--muted); }
.g-type { color: var(--accent); }
.g-cmp { color: var(--muted); }
.g-val { color: var(--muted); font-size: 10px; }
.g-mark { font-weight: 700; }
.gate-chip.pass .g-mark { color: var(--pass); }
</style>
