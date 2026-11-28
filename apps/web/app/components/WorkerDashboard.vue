<template>
  <section class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
          🌱 Panel Operativo · Trabajador
        </span>
        <h1 class="text-2xl sm:text-3xl font-black text-slate-900 mt-1">Mi Dashboard de Campo</h1>
        <p class="text-sm text-slate-500">Alertas activas, tareas asignadas, gráficas de tus parcelas y tus mediciones recientes.</p>
      </div>
      <div class="flex items-center gap-2">
        <button
          @click="loadDashboard"
          :disabled="loading"
          class="px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 transition-all cursor-pointer disabled:opacity-50"
        >
          {{ loading ? 'Actualizando...' : '↻ Actualizar' }}
        </button>
        <NuxtLink
          to="/parcelas"
          class="px-4 py-2 rounded-xl text-xs sm:text-sm font-bold bg-emerald-600 hover:bg-emerald-500 text-white shadow-sm transition-all"
        >
          + Registrar Medición
        </NuxtLink>
      </div>
    </div>

    <div v-if="error" class="rounded-2xl bg-red-50 border border-red-200 p-4 text-sm text-red-700">
      {{ error }}
    </div>

    <!-- Módulos 1 y 2: Alertas Pendientes + Tareas Asignadas -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- 1. Alertas Pendientes -->
      <div class="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-4">
        <div class="flex items-center justify-between">
          <h2 class="text-base font-black text-slate-900 flex items-center gap-2">
            <span>🚨</span>
            <span>Alertas Pendientes</span>
          </h2>
          <span class="px-2.5 py-0.5 rounded-full text-xs font-bold" :class="activeAlerts.length ? 'bg-red-100 text-red-700' : 'bg-emerald-100 text-emerald-700'">
            {{ activeAlerts.length }} activas
          </span>
        </div>

        <div v-if="loading && !loaded" class="py-8 text-center text-sm text-slate-400">Cargando alertas...</div>
        <div v-else-if="activeAlerts.length === 0" class="rounded-xl bg-emerald-50/70 border border-emerald-200 p-4 text-sm text-emerald-800">
          ✅ Todas tus parcelas asignadas se encuentran en estado estable.
        </div>
        <div v-else class="space-y-3 max-h-96 overflow-y-auto pr-1">
          <div
            v-for="alert in activeAlerts"
            :key="alert.id"
            class="rounded-xl border p-4 space-y-2"
            :class="alertCardClass(alert.tipo)"
          >
            <div class="flex items-start justify-between gap-2">
              <div>
                <div class="text-xs font-semibold opacity-75">{{ alert.farmName }}</div>
                <div class="text-sm font-black">{{ alert.plotName }}</div>
              </div>
              <span class="px-2 py-0.5 rounded-md text-[11px] font-bold uppercase">
                {{ alert.nivel }}
              </span>
            </div>
            <p class="text-xs leading-relaxed">{{ alert.accion }}</p>
            <div class="flex items-center justify-between pt-1">
              <span class="text-[11px] opacity-75">Actualizada: {{ formatDate(alert.updatedAt) }}</span>
              <NuxtLink
                :to="`/parcelas/${alert.farmId}/${alert.plotId}`"
                class="text-xs font-bold underline hover:opacity-80"
              >
                Ir a parcela →
              </NuxtLink>
            </div>
          </div>
        </div>
      </div>

      <!-- 2. Tareas Asignadas (Pendientes y Resueltas) -->
      <div class="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-base font-black text-slate-900 flex items-center gap-2">
            <span>📋</span>
            <span>Tareas Asignadas</span>
          </h2>
          <div class="inline-flex rounded-xl bg-slate-100 p-1 text-xs font-bold">
            <button
              @click="taskTab = 'pending'"
              class="px-3 py-1 rounded-lg transition-all cursor-pointer"
              :class="taskTab === 'pending' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500'"
            >
              Pendientes ({{ pendingTasks.length }})
            </button>
            <button
              @click="taskTab = 'resolved'"
              class="px-3 py-1 rounded-lg transition-all cursor-pointer"
              :class="taskTab === 'resolved' ? 'bg-white text-emerald-700 shadow-sm' : 'text-slate-500'"
            >
              Resueltas ({{ resolvedTasks.length }})
            </button>
          </div>
        </div>

        <p class="text-[11px] text-slate-500">
          Las tareas pendientes se resuelven automáticamente cuando registras una medición con estado <strong>estable</strong> en la parcela.
        </p>

        <div v-if="visibleTasks.length === 0" class="rounded-xl bg-slate-50 border border-dashed border-slate-200 p-6 text-center text-sm text-slate-400">
          {{ taskTab === 'pending' ? 'No tienes tareas pendientes.' : 'Aún no tienes tareas resueltas.' }}
        </div>
        <div v-else class="space-y-3 max-h-80 overflow-y-auto pr-1">
          <div
            v-for="task in visibleTasks"
            :key="task.id"
            class="rounded-xl border p-3.5 space-y-1.5"
            :class="task.status === 'resolved' ? 'border-emerald-200 bg-emerald-50/50' : 'border-amber-200 bg-amber-50/40'"
          >
            <div class="flex items-start justify-between gap-2">
              <div class="text-sm font-bold text-slate-900">{{ task.title }}</div>
              <span
                class="px-2 py-0.5 rounded-full text-[10px] font-black uppercase shrink-0"
                :class="task.status === 'resolved' ? 'bg-emerald-600 text-white' : 'bg-amber-500 text-slate-950'"
              >
                {{ task.status === 'resolved' ? 'Resuelta' : 'Pendiente' }}
              </span>
            </div>
            <div class="text-xs text-slate-500">{{ task.farmName }} · {{ task.plotName }}</div>
            <p class="text-xs text-slate-700">{{ task.description }}</p>
            <div class="flex items-center justify-between pt-1 text-[11px] text-slate-500">
              <span v-if="task.status === 'resolved' && task.resolvedAt">Resuelta: {{ formatDate(task.resolvedAt) }}</span>
              <span v-else>Asignada: {{ formatDate(task.createdAt) }}</span>
              <NuxtLink
                :to="`/parcelas/${task.farmId}/${task.plotId}`"
                class="font-bold text-emerald-700 hover:underline"
              >
                Abrir parcela →
              </NuxtLink>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Módulo 3: Gráficas de sus Parcelas -->
    <div class="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-4">
      <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 class="text-base font-black text-slate-900 flex items-center gap-2">
            <span>📈</span>
            <span>Gráficas de tus Parcelas</span>
          </h2>
          <p class="text-xs text-slate-500">Métricas históricas y recientes de las parcelas asignadas a tu cuenta.</p>
        </div>
        <select
          v-if="assignedPlots.length > 0"
          v-model="selectedPlotKey"
          class="px-3 py-2 rounded-xl border border-slate-200 bg-slate-50 text-sm font-semibold text-slate-800 focus:outline-none focus:ring-2 focus:ring-emerald-500"
        >
          <option v-for="item in assignedPlots" :key="item.key" :value="item.key">
            {{ item.plot.cropIcon }} {{ item.farmName }} — {{ item.plot.name }}
          </option>
        </select>
      </div>

      <div v-if="assignedPlots.length === 0" class="rounded-xl bg-slate-50 border border-dashed border-slate-200 p-8 text-center text-sm text-slate-400">
        No tienes parcelas asignadas todavía.
      </div>
      <div v-else class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div
          v-for="chart in selectedPlotCharts"
          :key="chart.id"
          class="rounded-2xl p-4 border border-slate-200 bg-slate-50/50 space-y-3"
        >
          <div class="flex items-center justify-between">
            <div>
              <h3 class="text-sm font-black text-slate-900">{{ chart.icon }} {{ chart.title }}</h3>
              <p class="text-[11px] text-slate-500">Óptimo: {{ chart.optMin }}{{ chart.unit }} - {{ chart.optMax }}{{ chart.unit }}</p>
            </div>
            <div v-if="chart.latest !== null" class="text-right font-mono">
              <div class="text-base font-black" :class="chart.textClass">{{ chart.latest }}{{ chart.unit }}</div>
              <div v-if="chart.delta !== null" class="text-[11px] font-bold" :class="chart.delta >= 0 ? 'text-emerald-600' : 'text-amber-600'">
                {{ chart.delta >= 0 ? '+' : '' }}{{ chart.delta }}{{ chart.unit }} vs anterior
              </div>
            </div>
          </div>

          <div v-if="chart.points.length === 0" class="h-40 flex items-center justify-center rounded-xl bg-white border border-dashed border-slate-200 text-xs text-slate-400">
            Sin mediciones para graficar
          </div>
          <svg v-else :viewBox="`0 0 ${CHART_W} ${CHART_H}`" class="w-full h-40 overflow-visible" role="img" :aria-label="chart.title">
            <rect
              :x="CHART_PAD_X"
              :y="chart.optTopY"
              :width="CHART_W - CHART_PAD_X * 2"
              :height="Math.max(0, chart.optBottomY - chart.optTopY)"
              :fill="chart.bandFill"
              rx="4"
            />
            <line :x1="CHART_PAD_X" :x2="CHART_W - CHART_PAD_X" :y1="chart.optTopY" :y2="chart.optTopY" :stroke="chart.stroke" stroke-opacity="0.35" stroke-dasharray="4 4" stroke-width="1" />
            <line :x1="CHART_PAD_X" :x2="CHART_W - CHART_PAD_X" :y1="chart.optBottomY" :y2="chart.optBottomY" :stroke="chart.stroke" stroke-opacity="0.35" stroke-dasharray="4 4" stroke-width="1" />
            <path v-if="chart.areaPath" :d="chart.areaPath" :fill="chart.areaFill" />
            <path v-if="chart.linePath" :d="chart.linePath" fill="none" :stroke="chart.stroke" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" />
            <circle
              v-for="(pt, idx) in chart.points"
              :key="idx"
              :cx="pt.x"
              :cy="pt.y"
              r="4"
              fill="white"
              :stroke="chart.stroke"
              stroke-width="2.2"
            >
              <title>{{ pt.label }}: {{ pt.value }}{{ chart.unit }}</title>
            </circle>
            <text :x="CHART_PAD_X - 6" :y="CHART_PAD_Y + 4" text-anchor="end" class="fill-slate-400 text-[10px] font-mono">{{ chart.yMax }}{{ chart.unit }}</text>
            <text :x="CHART_PAD_X - 6" :y="CHART_H - CHART_PAD_Y" text-anchor="end" class="fill-slate-400 text-[10px] font-mono">{{ chart.yMin }}{{ chart.unit }}</text>
          </svg>
        </div>
      </div>
    </div>

    <!-- Módulo 4: Últimas Mediciones Propias -->
    <div class="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-4">
      <div class="flex items-center justify-between">
        <h2 class="text-base font-black text-slate-900 flex items-center gap-2">
          <span>📝</span>
          <span>Últimas Mediciones Propias</span>
        </h2>
        <span class="text-xs font-semibold text-slate-500">{{ ownMeasurements.length }} recientes</span>
      </div>

      <div v-if="ownMeasurements.length === 0" class="rounded-xl bg-slate-50 border border-dashed border-slate-200 p-6 text-center text-sm text-slate-400">
        Aún no has registrado mediciones desde tu cuenta.
      </div>
      <div v-else class="overflow-x-auto">
        <table class="w-full text-left text-xs sm:text-sm">
          <thead class="text-[11px] uppercase text-slate-400 border-b border-slate-100">
            <tr>
              <th class="py-2 pr-4">Fecha</th>
              <th class="py-2 pr-4">Parcela</th>
              <th class="py-2 pr-4">Humedad</th>
              <th class="py-2 pr-4">Temperatura</th>
              <th class="py-2">Estado</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr v-for="m in ownMeasurements" :key="m.id" class="hover:bg-slate-50/70">
              <td class="py-2.5 pr-4 whitespace-nowrap text-slate-600 font-mono text-xs">{{ formatDate(m.date) }}</td>
              <td class="py-2.5 pr-4 font-semibold text-slate-900">
                {{ (m as any).farmName || '' }} · {{ (m as any).plotName || '' }}
              </td>
              <td class="py-2.5 pr-4 font-mono font-bold text-emerald-700">{{ m.humidity }}%</td>
              <td class="py-2.5 pr-4 font-mono font-bold text-amber-700">{{ m.temperature }}°C</td>
              <td class="py-2.5">
                <span class="px-2 py-0.5 rounded-full text-[11px] font-bold" :class="badgeClass(m.recommendation?.tipo)">
                  {{ m.recommendation?.nivel || 'Evaluado' }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import {
  useRecommendation,
  type AlertItem,
  type Farm,
  type Measurement,
  type Plot,
  type TaskItem
} from '~/composables/useRecommendation'
import { buildPlotCharts, CHART_H, CHART_PAD_X, CHART_PAD_Y, CHART_W } from '~/utils/plotChart'

const { getWorkerDashboard } = useRecommendation()

const farms = ref<Farm[]>([])
const activeAlerts = ref<AlertItem[]>([])
const tasks = ref<TaskItem[]>([])
const measurementsByPlot = ref<Record<string, Measurement[]>>({})
const ownMeasurements = ref<Measurement[]>([])
const loading = ref(false)
const loaded = ref(false)
const error = ref('')
const taskTab = ref<'pending' | 'resolved'>('pending')
const selectedPlotKey = ref('')

const assignedPlots = computed(() => {
  const list: { key: string; farmId: string; farmName: string; plot: Plot }[] = []
  for (const farm of farms.value) {
    for (const plot of farm.plots || []) {
      list.push({ key: `${farm.id}::${plot.id}`, farmId: farm.id, farmName: farm.name, plot })
    }
  }
  return list
})

const selectedPlotItem = computed(() =>
  assignedPlots.value.find(item => item.key === selectedPlotKey.value) || assignedPlots.value[0] || null
)

const selectedPlotCharts = computed(() => {
  const item = selectedPlotItem.value
  if (!item) return []
  const measurements = measurementsByPlot.value[item.plot.id] || []
  return buildPlotCharts(measurements, item.plot.thresholds)
})

const pendingTasks = computed(() => tasks.value.filter(t => t.status === 'pending'))
const resolvedTasks = computed(() => tasks.value.filter(t => t.status === 'resolved'))
const visibleTasks = computed(() => (taskTab.value === 'pending' ? pendingTasks.value : resolvedTasks.value))

const loadDashboard = async () => {
  loading.value = true
  error.value = ''
  try {
    const data = await getWorkerDashboard()
    farms.value = data.farms
    activeAlerts.value = data.activeAlerts
    tasks.value = data.tasks
    measurementsByPlot.value = data.measurementsByPlot
    ownMeasurements.value = data.ownMeasurements
    if (!selectedPlotKey.value && assignedPlots.value.length > 0) {
      selectedPlotKey.value = assignedPlots.value[0]!.key
    }
    loaded.value = true
  } catch (err) {
    console.error('Error cargando dashboard de trabajador:', err)
    error.value = 'No se pudo cargar tu dashboard. Verifica que el backend esté activo.'
  } finally {
    loading.value = false
  }
}

const formatDate = (iso: string) => {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleString('es-MX', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
}

const alertCardClass = (tipo: string) => {
  const map: Record<string, string> = {
    helada: 'border-indigo-300 bg-indigo-50 text-indigo-900',
    critico: 'border-red-300 bg-red-50 text-red-900',
    advertencia: 'border-amber-300 bg-amber-50 text-amber-900',
    precaucion: 'border-yellow-300 bg-yellow-50 text-yellow-900'
  }
  return map[tipo] || 'border-slate-200 bg-slate-50 text-slate-800'
}

const badgeClass = (tipo?: string) => {
  const map: Record<string, string> = {
    optimo: 'bg-emerald-100 text-emerald-800',
    precaucion: 'bg-yellow-100 text-yellow-800',
    advertencia: 'bg-amber-100 text-amber-800',
    critico: 'bg-red-100 text-red-800',
    helada: 'bg-indigo-100 text-indigo-800'
  }
  return map[tipo || ''] || 'bg-slate-100 text-slate-700'
}

onMounted(() => {
  void loadDashboard()
})
</script>
