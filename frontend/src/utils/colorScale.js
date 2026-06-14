/**
 * Map pressure value to color (green=low -> yellow=medium -> red=high)
 */
export function pressureToColor(pressure, minP = 0, maxP = 80) {
  const t = Math.max(0, Math.min(1, (pressure - minP) / (maxP - minP)))
  if (t < 0.5) {
    const r = Math.round(255 * (t * 2))
    return `rgb(${r}, 200, 50)`
  } else {
    const g = Math.round(200 * (1 - (t - 0.5) * 2))
    return `rgb(255, ${g}, 50)`
  }
}

export function probabilityToColor(prob) {
  const r = Math.round(255 * prob)
  const b = Math.round(255 * (1 - prob))
  return `rgba(${r}, 30, ${b}, ${Math.max(0.2, prob)})`
}

export function probabilityToRadius(prob) {
  return 8 + prob * 30
}
