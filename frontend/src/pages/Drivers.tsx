import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { driversAPI } from '../api/client';
import { DriverPublic } from '../types';

export default function Drivers() {
  const navigate = useNavigate();
  const [drivers, setDrivers] = useState<DriverPublic[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    rating_min: '',
    experience_min: '',
    is_available: 'true',
    search: '',
    sort_by: 'rating',
  });

  const load = async (p: number) => {
    setLoading(true);
    try {
      const params: Record<string, string | number | boolean> = { page: p, per_page: 12 };
      if (filters.rating_min) params.rating_min = Number(filters.rating_min);
      if (filters.experience_min) params.experience_min = Number(filters.experience_min);
      if (filters.is_available) params.is_available = filters.is_available === 'true';
      if (filters.search) params.search = filters.search;
      params.sort_by = filters.sort_by;
      params.verified_only = true;

      const { data } = await driversAPI.getDrivers(params);
      setDrivers(data.items);
      setTotal(data.total);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(page); }, [page]);

  const handleFilter = () => {
    setPage(1);
    load(1);
  };

  return (
    <div>
      <h1 className="page-title">Водители</h1>
      <p className="page-subtitle">Найдено: {total} водителей</p>

      <div className="card mb-2">
        <div className="grid grid-4" style={{ alignItems: 'end' }}>
          <div>
            <label className="label">Мин. рейтинг</label>
            <input className="input" type="number" min="0" max="5" step="0.1" value={filters.rating_min} onChange={e => setFilters({ ...filters, rating_min: e.target.value })} placeholder="4.0" />
          </div>
          <div>
            <label className="label">Мин. стаж (лет)</label>
            <input className="input" type="number" min="0" value={filters.experience_min} onChange={e => setFilters({ ...filters, experience_min: e.target.value })} placeholder="2" />
          </div>
          <div>
            <label className="label">Доступность</label>
            <select className="input" value={filters.is_available} onChange={e => setFilters({ ...filters, is_available: e.target.value })}>
              <option value="true">Только доступные</option>
              <option value="false">Все</option>
            </select>
          </div>
      
    
          <select className="input" style={{ width: 200 }} value={filters.sort_by} onChange={e => setFilters({ ...filters, sort_by: e.target.value })}>
            <option value="rating">По рейтингу</option>
            <option value="experience_years">По стажу</option>
            <option value="total_rides">По числу поездок</option>
          </select>
          <button className="btn btn-primary" onClick={handleFilter}>Применить</button>
        </div>
      </div>

      {loading ? (
        <div className="loader"><div className="spinner" /></div>
      ) : drivers.length === 0 ? (
        <p style={{ color: '#6b7280', textAlign: 'center', padding: 40 }}>Водители не найдены</p>
      ) : (
        <div className="grid grid-3">
          {drivers.map(d => (
            <div key={d.id} className="card" style={{ cursor: 'pointer' }} onClick={() => navigate(`/drivers/${d.id}`)}>
              <div className="flex items-center justify-between mb-1">
                <h3>{d.full_name}</h3>
                <span style={{ fontSize: 12, color: d.is_available ? '#10b981' : '#ef4444' }}>
                  {d.is_available ? '🟢 Доступен' : '🔴 Занят'}
                </span>
              </div>
              <div className="stars mb-1">{'★'.repeat(Math.round(d.rating))}{'☆'.repeat(5 - Math.round(d.rating))} <span style={{ fontSize: 14 }}>{d.rating}</span></div>
              <p style={{ fontSize: 14, color: '#6b7280' }}>Стаж: {d.experience_years} лет · Поездок: {d.total_rides} · Отзывов: {d.total_reviews}</p>
              {d.about_me && <p style={{ fontSize: 14, marginTop: 4 }}>{d.about_me.slice(0, 100)}{d.about_me.length > 100 ? '...' : ''}</p>}
            </div>
          ))}
        </div>
      )}

      {total > 12 && (
        <div className="flex items-center justify-center gap-1 mt-2">
          <button className="btn btn-secondary btn-sm" disabled={page === 1} onClick={() => setPage(page - 1)}>← Назад</button>
          <span style={{ fontSize: 14 }}>Стр. {page} из {Math.ceil(total / 12)}</span>
          <button className="btn btn-secondary btn-sm" disabled={page >= Math.ceil(total / 12)} onClick={() => setPage(page + 1)}>Вперёд →</button>
        </div>
      )}
    </div>
  );
}