import { Chart as ChartJS, Legend, LinearScale, LineElement, PointElement, Tooltip } from 'chart.js';
import { Line } from 'react-chartjs-2';
import { formatAxisTime, formatTime, formatValue, pointStyle, seriesLabel } from '../format.js';

ChartJS.register(LinearScale, LineElement, PointElement, Tooltip, Legend);

// Besides color and point shape, every series gets its own line pattern.
const LINE_DASHES = [[], [8, 4], [2, 3], [12, 4, 2, 4]];

export default function MeasurementChart({ series, measurements, selectedTime }) {
  const isSelected = (context) => context.raw && context.raw.x === selectedTime;

  const datasets = series.map((s, index) => ({
    label: seriesLabel(s),
    data: measurements
      .filter((m) => m.seriesId === s.id)
      .map((m) => ({ x: Date.parse(m.timestamp), y: m.value })),
    borderColor: s.color,
    backgroundColor: s.color,
    borderDash: LINE_DASHES[index % LINE_DASHES.length],
    borderWidth: 2,
    pointStyle: pointStyle(s.icon),
    pointRadius: (context) => (isSelected(context) ? 9 : 4),
    pointBorderWidth: (context) => (isSelected(context) ? 3 : 1),
    pointBorderColor: (context) => (isSelected(context) ? '#000000' : s.color),
    unit: s.unit,
  }));

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: 'nearest', intersect: false },
    scales: {
      x: {
        type: 'linear',
        ticks: {
          // A regular function: Chart.js passes the axis as `this`.
          callback(value) {
            return formatAxisTime(value, this.max - this.min);
          },
          maxRotation: 0,
          autoSkipPadding: 16,
        },
      },
      y: { title: { display: true, text: 'Temperatura' } },
    },
    plugins: {
      legend: { labels: { usePointStyle: true } },
      tooltip: {
        callbacks: {
          title: (items) => formatTime(items[0].parsed.x),
          label: (item) => `${item.dataset.label}: ${formatValue(item.parsed.y, item.dataset.unit)}`,
        },
      },
    },
  };

  return (
    <figure className="chart">
      <div className="chart-canvas">
        <Line data={{ datasets }} options={options} role="img"
          aria-label={`Wykres temperatury w czasie dla serii: ${series.map((s) => s.name).join(', ')}. Wartości są w tabeli poniżej.`} />
      </div>
      <figcaption>Temperatura w funkcji czasu. Kliknij wiersz tabeli, aby wyróżnić punkt na wykresie.</figcaption>
    </figure>
  );
}
