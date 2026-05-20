import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { driversAPI, reviewsAPI } from '../api/client';
import { DriverPublic, Review } from '../types';

export default function DriverDetail() {
  const { id, userId } = useParams<{ id?: string; userId?: string }>();
  const navigate = useNavigate();
  const [driver, setDriver] = useState<DriverPublic | null>(null);
  const [reviews, setReviews] = useState<Review[]>([]);
  const [loading, setLoading] = useState(true);

useEffect(() => {
  const loadDriver = async () => {
    try {
      if (id) {
        const d = await driversAPI.getDriver(id);
        setDriver(d.data);
        const r = await driversAPI.getDriverReviews(id, 1);
        setReviews(r.data.items || []);
      } else if (userId) {
        const d = await driversAPI.getDriverByUserId(userId);
        setDriver(d.data);
        // Отзывы по user_id не достать через getDriverReviews, нужен profile_id
        setReviews([]);
      }
    } catch {} finally { setLoading(false); }
  };
  loadDriver();
}, [id, userId]);

  if (loading) return <div className="loader"><div className="spinner" /></div>;
  if (!driver) return <p>Водитель не найден</p>;

  return (
    <div>
      <button className="btn btn-ghost mb-2" onClick={() => navigate(-1)}>← Назад</button>
      <div className="card mb-2">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="page-title" style={{ marginBottom: 4 }}>{driver.full_name}</h1>
            <span style={{ fontSize: 14, color: driver.is_available ? '#10b981' : '#ef4444' }}>
              {driver.is_available ? '🟢 Доступен для заказов' : '🔴 Сейчас занят'}
            </span>
          </div>
          <div style={{ textAlign: 'right' }}>
            <div className="stars" style={{ fontSize: 28 }}>{'★'.repeat(Math.round(driver.rating))}{'☆'.repeat(5 - Math.round(driver.rating))}</div>
            <div style={{ fontSize: 18, fontWeight: 700 }}>{driver.rating} / 5</div>
          </div>
        </div>
        <div className="grid grid-3 mt-2">
          <div><strong>Стаж:</strong> {driver.experience_years} лет</div>
          <div><strong>Поездок:</strong> {driver.total_rides}</div>
          <div><strong>Отзывов:</strong> {driver.total_reviews}</div>
        </div>
        {driver.about_me && <p style={{ marginTop: 12 }}>{driver.about_me}</p>}
      </div>

      <h2 className="mb-1">Отзывы ({reviews.length})</h2>
      {reviews.length === 0 ? (
        <p style={{ color: '#6b7280' }}>Пока отзывов нет</p>
      ) : (
        reviews.map(r => (
          <div key={r.id} className="card mb-1">
            <div className="flex items-center justify-between">
              <div className="stars">{'★'.repeat(r.rating)}{'☆'.repeat(5 - r.rating)}</div>
              <span style={{ fontSize: 12, color: '#9ca3af' }}>{new Date(r.created_at).toLocaleDateString('ru')}</span>
            </div>
            {r.comment && <p style={{ marginTop: 4 }}>{r.comment}</p>}
          </div>
        ))
      )}
    </div>
  );
}