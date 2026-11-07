import PasswordForm from './PasswordForm.jsx';
import SensorAdmin from './SensorAdmin.jsx';
import SeriesAdmin from './SeriesAdmin.jsx';

export default function AdminView({ series, onSeriesChanged }) {
  return (
    <div className="admin-view">
      <SeriesAdmin series={series} onChanged={onSeriesChanged} />
      <SensorAdmin series={series} />
      <PasswordForm />
    </div>
  );
}
