const dateTimeFormat = new Intl.DateTimeFormat('pl-PL', { dateStyle: 'short', timeStyle: 'medium' });
const dateTimeShortFormat = new Intl.DateTimeFormat('pl-PL', { dateStyle: 'short', timeStyle: 'short' });
const timeFormat = new Intl.DateTimeFormat('pl-PL', { timeStyle: 'medium' });

const HOUR = 3600 * 1000;

// Full date and time with seconds: live measurements may be seconds apart.
export function formatTime(milliseconds) {
  return dateTimeFormat.format(new Date(milliseconds));
}

// Chart axis label: seconds only matter when the axis spans at most an hour.
export function formatAxisTime(milliseconds, spanMilliseconds) {
  const format = spanMilliseconds <= HOUR ? timeFormat : dateTimeShortFormat;
  return format.format(new Date(milliseconds));
}

export function formatValue(value, unit) {
  const number = value.toLocaleString('pl-PL', { maximumFractionDigits: 2 });
  return unit ? `${number} ${unit}` : number;
}

export function seriesLabel(series) {
  return series.unit ? `${series.name} (${series.unit})` : series.name;
}

// Point shapes available in Chart.js; series must not differ only by color.
export const ICONS = [
  { value: 'circle', label: 'Kółko' },
  { value: 'rect', label: 'Kwadrat' },
  { value: 'triangle', label: 'Trójkąt' },
  { value: 'rectRot', label: 'Romb' },
  { value: 'star', label: 'Gwiazdka' },
];

export function pointStyle(icon) {
  if (icon === 'square') return 'rect';
  return ICONS.some((option) => option.value === icon) ? icon : 'circle';
}
