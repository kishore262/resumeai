// Register the Chart.js pieces used across the app once, at start-up.
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  RadialLinearScale,
  Tooltip,
} from 'chart.js';

ChartJS.register(ArcElement, BarElement, CategoryScale, LinearScale, PointElement, LineElement, RadialLinearScale, Filler, Tooltip, Legend);

ChartJS.defaults.font.family = "'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif";
ChartJS.defaults.color = '#64748b';
ChartJS.defaults.plugins.legend.labels.boxWidth = 12;

export const PALETTE = ['#4f46e5', '#0ea5e9', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#14b8a6', '#ec4899', '#64748b', '#84cc16', '#f97316', '#06b6d4'];
