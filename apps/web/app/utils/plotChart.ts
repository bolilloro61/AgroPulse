import type { CropThresholds, Measurement } from '~/composables/useRecommendation'

export const CHART_W = 520
export const CHART_H = 160
export const CHART_PAD_X = 38
export const CHART_PAD_Y = 14

export interface PlotChartData {
  id: string
  title: string
  icon: string
  unit: string
  stroke: string
  areaFill: string
  bandFill: string
  textClass: string
  optMin: number
  optMax: number
  optTopY: number
  optBottomY: number
  yMin: number
  yMax: number
  points: { x: number; y: number; value: number; label: string }[]
  linePath: string
  areaPath: string
  latest: number | null
  delta: number | null
  firstDate: string
  lastDate: string
}

const formatShortDate = (iso: string) => {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleDateString('es-MX', { day: '2-digit', month: 'short' })
}

const formatShortTime = (iso: string) => {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  return d.toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' })
}

export const buildMetricChart = (
  measurements: Measurement[],
  id: string,
  title: string,
  icon: string,
  unit: string,
  stroke: string,
  areaFill: string,
  bandFill: string,
  textClass: string,
  optRange: { min: number; max: number },
  getValue: (m: Measurement) => number
): PlotChartData => {
  const ordered = [...measurements].sort(
    (a, b) => new Date(a.date).getTime() - new Date(b.date).getTime()
  )
  const values = ordered.map(getValue).filter(Number.isFinite)
  const rawMin = Math.min(...values, optRange.min)
  const rawMax = Math.max(...values, optRange.max)
  const pad = rawMax === rawMin ? 2 : Math.ceil((rawMax - rawMin) * 0.1)
  const yMin = Math.floor(rawMin - pad)
  const yMax = Math.ceil(rawMax + pad)
  const spanY = Math.max(1, yMax - yMin)
  const innerW = CHART_W - CHART_PAD_X * 2
  const innerH = CHART_H - CHART_PAD_Y * 2

  const toY = (v: number) => CHART_PAD_Y + innerH - ((v - yMin) / spanY) * innerH
  const points = ordered.map((m, idx) => {
    const x = ordered.length === 1
      ? CHART_PAD_X + innerW / 2
      : CHART_PAD_X + (idx / (ordered.length - 1)) * innerW
    const value = getValue(m)
    return {
      x: Number(x.toFixed(1)),
      y: Number(toY(value).toFixed(1)),
      value,
      label: `${formatShortDate(m.date)} ${formatShortTime(m.date)}`.trim()
    }
  })

  const linePath = points.length > 1
    ? points.map((p, i) => `${i === 0 ? 'M' : 'L'}${p.x},${p.y}`).join(' ')
    : ''
  const baselineY = CHART_H - CHART_PAD_Y
  const areaPath = points.length > 1
    ? `${linePath} L${points[points.length - 1]!.x},${baselineY} L${points[0]!.x},${baselineY} Z`
    : ''

  const latest = points.length > 0 ? points[points.length - 1]!.value : null
  const prev = points.length > 1 ? points[points.length - 2]!.value : null
  const delta = latest !== null && prev !== null ? Number((latest - prev).toFixed(1)) : null

  return {
    id,
    title,
    icon,
    unit,
    stroke,
    areaFill,
    bandFill,
    textClass,
    optMin: optRange.min,
    optMax: optRange.max,
    optTopY: Number(toY(optRange.max).toFixed(1)),
    optBottomY: Number(toY(optRange.min).toFixed(1)),
    yMin,
    yMax,
    points,
    linePath,
    areaPath,
    latest,
    delta,
    firstDate: ordered[0] ? formatShortDate(ordered[0].date) : '',
    lastDate: ordered[ordered.length - 1] ? formatShortDate(ordered[ordered.length - 1]!.date) : ''
  }
}

export const buildPlotCharts = (measurements: Measurement[], thresholds: CropThresholds): PlotChartData[] => [
  buildMetricChart(
    measurements,
    'humidity',
    'Humedad del Suelo',
    '💧',
    '%',
    '#059669',
    'rgba(16, 185, 129, 0.12)',
    'rgba(16, 185, 129, 0.08)',
    'text-emerald-700',
    thresholds.humidity,
    m => Number(m.humidity)
  ),
  buildMetricChart(
    measurements,
    'temperature',
    'Temperatura',
    '🌡️',
    '°C',
    '#d97706',
    'rgba(245, 158, 11, 0.12)',
    'rgba(245, 158, 11, 0.08)',
    'text-amber-700',
    thresholds.temperature,
    m => Number(m.temperature)
  )
]
