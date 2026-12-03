<template>
  <section class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-teal-100 text-teal-800 border border-teal-200">
          🧭 Panel de Supervisión · Gerente
        </span>
        <h1 class="text-2xl sm:text-3xl font-black text-slate-900 mt-1">Dashboard Gerencial</h1>
        <p class="text-sm text-slate-500">Asigna alertas a tu equipo, inspecciona gráficas por finca y parcela, y supervisa las mediciones recientes.</p>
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
          Gestionar Fincas
        </NuxtLink>
      </div>
    </div>

    <div v-if="error" class="rounded-2xl bg-red-50 border border-red-200 p-4 text-sm text-red-700">
      {{ error }}
    </div>

    <!-- Módulos 1 y 3: Asignación de Alertas + Equipo de Trabajadores -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- 1. Asignación de Alertas -->
      <div class="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-4">
        <div class="flex items-center justify-between">
          <h2 class="text-base font-black text-slate-900 flex items-center gap-2">
            <span>🚨</span>
            <span>Asignación de Alertas</span>
          </h2>
          <span class="px-2.5 py-0.5 rounded-full text-xs font-bold" :class="activeAlerts.length ? 'bg-red-100 text-red-700' : 'bg-emerald-100 text-emerald-700'">
            {{ activeAlerts.length }} activas
          </span>
        </div>

        <div v-if="loading && !loaded" class="py-8 text-center text-sm text-slate-400">Cargando alertas...</div>
        <div v-else-if="activeAlerts.length === 0" class="rounded-xl bg-emerald-50/70 border border-emerald-200 p-4 text-sm text-emerald-800">
          ✅ No hay alertas activas pendientes de atención en tus fincas.
        </div>
        <div v-else class="space-y-3 max-h-96 overflow-y-auto pr-1">
          <div
            v-for="alert in activeAlerts"
            :key="alert.id"
            class="rounded-xl border border-slate-200 bg-slate-50/60 p-4 space-y-3"
          >
            <div class="flex items-start justify-between gap-2">
              <div>
                <div class="text-xs font-semibold text-slate-500">{{ alert.farmName }}</div>
                <div class="text-sm font-black text-slate-900">{{ alert.plotName }}</div>
              </div>
              <span class="px-2 py-0.5 rounded-md text-[11px] font-bold" :class="badgeClass(alert.tipo)">
                {{ alert.nivel }}
              </span>
            </div>
            <p class="text-xs text-slate-700">{{ alert.accion }}</p>

            <div class="flex flex-col sm:flex-row sm:items-center gap-2 pt-1">
              <select
                v-model="selectedWorkers[alert.id]"
                class="flex-1 px-3 py-1.5 rounded-xl border border-slate-200 bg-white text-xs font-semibold text-slate-800"
              >
                <option value="">Selecciona un trabajador...</option>
                <option
                  v-for="w in workersForFarm(alert.farmId)"
                  :key="w.uid"
                  :value="w.uid"
                >
                  {{ w.displayName }} ({{ w.pendingTasksCount }} pend.)
                </option>
              </select>
              <button
                @click="handleAssign(alert)"
                :disabled="!selectedWorkers[alert.id] || assigningId === alert.id"
                class="px-3.5 py-1.5 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white disabled:opacity-50 transition-all cursor-pointer"
              >
                {{ assigningId === alert.id ? 'Asignando...' : (alert.assignedWorkerId ? 'Reasignar' : 'Asignar Tarea') }}
              </button>
            </div>
            <div v-if="alert.assignedWorkerName" class="text-[11px] font-semibold text-emerald-700">
              👤 Asignada actualmente a: {{ alert.assignedWorkerName }}
            </div>
          </div>
        </div>
      </div>

      <!-- 3. Equipo de Trabajadores -->
      <div class="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-base font-black text-slate-900 flex items-center gap-2">
            <span>👥</span>
            <span>Equipo de Trabajadores</span>
          </h2>
          <span class="text-xs font-semibold text-slate-500">{{ workers.length }} asociados</span>
        </div>

        <div v-if="workers.length === 0" class="rounded-xl bg-slate-50 border border-dashed border-slate-200 p-6 text-center text-sm text-slate-400">
          Aún no hay trabajadores asociados a tus fincas.
        </div>
        <template v-else>
          <div class="space-y-2.5 max-h-52 overflow-y-auto pr-1">
            <div
              v-for="w in workers"
              :key="w.uid"
              @click="selectedTeamWorkerId = selectedTeamWorkerId === w.uid ? '' : w.uid"
              class="rounded-xl border p-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2.5 cursor-pointer transition-colors"
              :class="selectedTeamWorkerId === w.uid ? 'border-emerald-400 bg-emerald-50/50' : 'border-slate-200 hover:bg-slate-50'"
            >
              <div class="space-y-1">
                <div class="text-sm font-bold text-slate-900">{{ w.displayName }}</div>
                <div class="text-xs text-slate-500">{{ w.email }}</div>
                <div class="flex flex-wrap gap-1 pt-0.5">
                  <span
                    v-for="plotName in workerPlotNames(w)"
                    :key="plotName"
                    class="px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 text-[11px] font-medium"
                  >
                    {{ plotName }}
                  </span>
                  <span v-if="workerPlotNames(w).length === 0" class="text-[11px] text-slate-400 italic">
                    Sin parcelas asignadas
                  </span>
                </div>
              </div>
              <div class="flex items-center gap-2 shrink-0 text-xs font-bold">
                <span class="px-2.5 py-1 rounded-lg bg-amber-100 text-amber-800">
                  {{ w.pendingTasksCount }} pend.
                </span>
                <span class="px-2.5 py-1 rounded-lg bg-emerald-100 text-emerald-800">
                  {{ w.resolvedTasksCount }} comp.
                </span>
              </div>
            </div>
          </div>

          <!-- Tareas del equipo con filtros por estado y trabajador -->
          <div class="border-t border-slate-100 pt-4 space-y-3">
            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div class="inline-flex rounded-xl bg-slate-100 p-1 text-xs font-bold">
                <button
                  @click="teamTaskStatus = 'pending'"
                  class="px-2.5 py-1 rounded-lg transition-all cursor-pointer"
                  :class="teamTaskStatus === 'pending' ? 'bg-white text-amber-700 shadow-sm' : 'text-slate-500'"
                >
                  Pendientes ({{ teamTaskCounts.pending }})
                </button>
                <button
                  @click="teamTaskStatus = 'resolved'"
                  class="px-2.5 py-1 rounded-lg transition-all cursor-pointer"
                  :class="teamTaskStatus === 'resolved' ? 'bg-white text-emerald-700 shadow-sm' : 'text-slate-500'"
                >
                  Completadas ({{ teamTaskCounts.resolved }})
                </button>
                <button
                  @click="teamTaskStatus = 'all'"
                  class="px-2.5 py-1 rounded-lg transition-all cursor-pointer"
                  :class="teamTaskStatus === 'all' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500'"
                >
                  Todas ({{ teamTaskCounts.all }})
                </button>
              </div>

              <select
                v-model="selectedTeamWorkerId"
                class="px-3 py-1.5 rounded-xl border border-slate-200 bg-slate-50 text-xs font-semibold text-slate-800"
              >
                <option value="">Todos los trabajadores</option>
                <option v-for="w in workers" :key="w.uid" :value="w.uid">
                  {{ w.displayName }}
                </option>
              </select>
            </div>

            <div v-if="filteredTeamTasks.length === 0" class="rounded-xl bg-slate-50 border border-dashed border-slate-200 p-4 text-center text-xs text-slate-400">
              No hay tareas para los filtros seleccionados.
            </div>
            <div v-else class="space-y-2 max-h-56 overflow-y-auto pr-1">
              <div
                v-for="task in filteredTeamTasks"
                :key="task.id"
                class="rounded-xl border p-3 flex items-start justify-between gap-3"
                :class="task.status === 'resolved' ? 'border-emerald-200 bg-emerald-50/40' : 'border-amber-200 bg-amber-50/40'"
              >
                <div class="space-y-0.5 min-w-0">
                  <div class="text-xs font-bold text-slate-900 truncate">{{ task.title }}</div>
                  <div class="text-[11px] text-slate-600">
                    👤 {{ task.workerName }} · {{ task.farmName }} · {{ task.plotName }}
                  </div>
                  <div class="text-[11px] text-slate-500">
                    {{ task.status === 'resolved' && task.resolvedAt ? `Completada: ${formatDate(task.resolvedAt)}` : `Asignada: ${formatDate(task.createdAt)}` }}
                  </div>
                </div>
                <span
                  class="px-2 py-0.5 rounded-full text-[10px] font-black uppercase shrink-0"
                  :class="task.status === 'resolved' ? 'bg-emerald-600 text-white' : 'bg-amber-500 text-slate-950'"
                >
                  {{ task.status === 'resolved' ? 'Completada' : 'Pendiente' }}
                </span>
              </div>
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- Módulo 2: Gráficas por Finca y Parcela -->
    <div class="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-4">
      <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h2 class="text-base font-black text-slate-900 flex items-center gap-2">
            <span>📊</span>
            <span>Gráficas por Finca y Parcela</span>
          </h2>
          <p class="text-xs text-slate-500">Selecciona una finca y una parcela para inspeccionar humedad y temperatura.</p>
        </div>
        <div class="flex flex-col sm:flex-row gap-2">
          <select
            v-model="selectedFarmId"
            class="px-3 py-2 rounded-xl border border-slate-200 bg-slate-50 text-sm font-semibold text-slate-800"
          >
            <option v-for="farm in farms" :key="farm.id" :value="farm.id">
              🏡 {{ farm.name }}
            </option>
          </select>
          <select
            v-model="selectedPlotId"
            :disabled="selectedFarmPlots.length === 0"
            class="px-3 py-2 rounded-xl border border-slate-200 bg-slate-50 text-sm font-semibold text-slate-800"
          >
            <option v-for="plot in selectedFarmPlots" :key="plot.id" :value="plot.id">
              {{ plot.cropIcon }} {{ plot.name }}
            </option>
          </select>
        </div>
      </div>

      <div v-if="!selectedPlot" class="rounded-xl bg-slate-50 border border-dashed border-slate-200 p-8 text-center text-sm text-slate-400">
        Selecciona o crea una parcela para visualizar sus gráficas.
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

    <!-- Módulo 4: Últimas Mediciones -->
    <div class="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-4">
      <div class="flex items-center justify-between">
        <h2 class="text-base font-black text-slate-900 flex items-center gap-2">
          <span>🕒</span>
          <span>Últimas Mediciones del Equipo</span>
        </h2>
        <span class="text-xs font-semibold text-slate-500">{{ recentMeasurements.length }} recientes</span>
      </div>

      <div v-if="recentMeasurements.length === 0" class="rounded-xl bg-slate-50 border border-dashed border-slate-200 p-6 text-center text-sm text-slate-400">
        No hay mediciones registradas en tus fincas todavía.
      </div>
      <div v-else class="overflow-x-auto">
        <table class="w-full text-left text-xs sm:text-sm">
          <thead class="text-[11px] uppercase text-slate-400 border-b border-slate-100">
            <tr>
              <th class="py-2 pr-4">Fecha</th>
              <th class="py-2 pr-4">Autor</th>
              <th class="py-2 pr-4">Finca / Parcela</th>
              <th class="py-2 pr-4">Lectura</th>
              <th class="py-2">Estado Resultante</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr v-for="m in recentMeasurements" :key="m.id" class="hover:bg-slate-50/70">
              <td class="py-2.5 pr-4 whitespace-nowrap text-slate-600 font-mono text-xs">{{ formatDate(m.date) }}</td>
              <td class="py-2.5 pr-4 font-semibold text-slate-800">{{ m.createdByName || 'Usuario' }}</td>
              <td class="py-2.5 pr-4 text-slate-700">{{ (m as any).farmName }} · {{ (m as any).plotName }}</td>
              <td class="py-2.5 pr-4 font-mono text-xs">
                <span class="text-emerald-700 font-bold">{{ m.humidity }}%</span> /
                <span class="text-amber-700 font-bold">{{ m.temperature }}°C</span>
              </td>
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
import { computed, onMounted, ref, watch } from 'vue'
import {
  useRecommendation,
  type AlertItem,
  type Farm,
  type ManagerWorkerSummary,
  type Measurement,
  type TaskItem
} from '~/composables/useRecommendation'
import { buildPlotCharts, CHART_H, CHART_PAD_X, CHART_PAD_Y, CHART_W } from '~/utils/plotChart'

const { getManagerDashboard, assignAlertToWorker } = useRecommendation()

const farms = ref<Farm[]>([])
const activeAlerts = ref<AlertItem[]>([])
const workers = ref<ManagerWorkerSummary[]>([])
const tasks = ref<TaskItem[]>([])
const selectedTeamWorkerId = ref('')
const teamTaskStatus = ref<'pending' | 'resolved' | 'all'>('pending')
const measurementsByPlot = ref<Record<string, Measurement[]>>({})
const recentMeasurements = ref<Measurement[]>([])
const selectedWorkers = ref<Record<string, string>>({})
const assigningId = ref<string | null>(null)
const selectedFarmId = ref('')
const selectedPlotId = ref('')
const loading = ref(false)
const loaded = ref(false)
const error = ref('')

const selectedFarm = computed(() =>
  farms.value.find(f => f.id === selectedFarmId.value) || farms.value[0] || null
)

const selectedFarmPlots = computed(() => selectedFarm.value?.plots || [])

const selectedPlot = computed(() =>
  selectedFarmPlots.value.find(p => p.id === selectedPlotId.value) || selectedFarmPlots.value[0] || null
)

const selectedPlotCharts = computed(() => {
  const plot = selectedPlot.value
  if (!plot) return []
  return buildPlotCharts(measurementsByPlot.value[plot.id] || [], plot.thresholds)
})

watch(selectedFarmId, () => {
  selectedPlotId.value = selectedFarmPlots.value[0]?.id || ''
})

const workersForFarm = (farmId: string) =>
  workers.value.filter(w => w.farmIds.includes(farmId))

const workerPlotNames = (worker: ManagerWorkerSummary) => {
  const names: string[] = []
  for (const farm of farms.value) {
    const ids = worker.plotAssignments[farm.id] || []
    for (const plot of farm.plots || []) {
      if (ids.includes(plot.id)) names.push(`${farm.name}: ${plot.name}`)
    }
  }
  return names
}

const workerTasks = computed(() =>
  selectedTeamWorkerId.value
    ? tasks.value.filter(t => t.workerId === selectedTeamWorkerId.value)
    : tasks.value
)

const teamTaskCounts = computed(() => ({
  pending: workerTasks.value.filter(t => t.status === 'pending').length,
  resolved: workerTasks.value.filter(t => t.status === 'resolved').length,
  all: workerTasks.value.length
}))

const filteredTeamTasks = computed(() =>
  teamTaskStatus.value === 'all'
    ? workerTasks.value
    : workerTasks.value.filter(t => t.status === teamTaskStatus.value)
)

const loadDashboard = async () => {
  loading.value = true
  error.value = ''
  try {
    const data = await getManagerDashboard()
    farms.value = data.farms
    activeAlerts.value = data.activeAlerts
    workers.value = data.workers
    tasks.value = data.tasks || []
    measurementsByPlot.value = data.measurementsByPlot
    recentMeasurements.value = data.recentMeasurements

    for (const alert of data.activeAlerts) {
      if (!selectedWorkers.value[alert.id] && alert.assignedWorkerId) {
        selectedWorkers.value[alert.id] = alert.assignedWorkerId
      }
    }
    if (!selectedFarmId.value && data.farms.length > 0) {
      selectedFarmId.value = data.farms[0]!.id
      selectedPlotId.value = data.farms[0]!.plots[0]?.id || ''
    }
    loaded.value = true
  } catch (err) {
    console.error('Error cargando dashboard gerencial:', err)
    error.value = 'No se pudo cargar el dashboard gerencial. Verifica que el backend esté activo.'
  } finally {
    loading.value = false
  }
}

const handleAssign = async (alert: AlertItem) => {
  const workerId = selectedWorkers.value[alert.id]
  if (!workerId) return
  assigningId.value = alert.id
  error.value = ''
  try {
    await assignAlertToWorker(alert.id, workerId)
    await loadDashboard()
  } catch (err) {
    console.error('Error asignando alerta:', err)
    error.value = 'No se pudo asignar la alerta al trabajador.'
  } finally {
    assigningId.value = null
  }
}

const formatDate = (iso: string) => {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleString('es-MX', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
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
