import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import apiClient from '../api/client';

export default function UserProfile() {
  const { userId } = useParams<{ userId: string }>();
  const [profile, setProfile] = useState<{ full_name: string; rating: number; total_reviews: number; phone: string | null; role: string } | null>(null);
  const [reviews, setReviews] = useState<{ id: string; rating: number; comment: string | null; created_at: string; reviewer_email?: string }[]>([]);
  const [loading, setLoading] = useState(true);



useEffect(() => {
  const load = async () => {
    try {
      const { data } = await apiClient.get(`/api/profile/user/${userId}`);
      setProfile({
        full_name: data.full_name || data.email,
        rating: data.rating || 0,
        total_reviews: data.total_reviews || 0,
        total_rides: data.total_rides || 0,
        experience_years: data.experience_years || 0,
        about_me: data.about_me || null,
        phone: data.phone || null,
        car_brand: data.car_brand || null,
        car_model: data.car_model || null,
        car_year: data.car_year || null,
        car_number: data.car_number || null,
        role: data.role,
      });
      
      const { data: reviewsData } = await apiClient.get(`/api/reviews/user/${userId}`);
      setReviews(reviewsData || []);
    } catch {
      setProfile(null);
    } finally {
      setLoading(false);
    }
  };
  load();
}, [userId]);

  if (loading) return <div className="loader"><div className="spinner" /></div>;
  if (!profile) return <p>Пользователь не найден</p>;


return (
  <div>
    <div className="card mb-3" style={{ textAlign: 'center', padding: '32px 24px' }}>
      <div style={{ fontSize: 64, marginBottom: 8 }}>{profile.role === 'driver' ? '🚗' : '🧑'}</div>
      <h1 style={{ fontSize: 28, fontWeight: 800, marginBottom: 4 }}>{profile.full_name || profile.email}</h1>
      <span className={`status-badge ${profile.role === 'driver' ? 'status-accepted' : 'status-in_progress'}`} style={{ fontSize: 13 }}>
        {profile.role === 'driver' ? '🚗 Водитель' : '🧑 Клиент'}
      </span>
      
      <div style={{ display: 'flex', justifyContent: 'center', gap: 32, marginTop: 20, flexWrap: 'wrap' }}>
        {profile.phone && (
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 12, color: '#9ca3af' }}>Телефон</div>
            <div style={{ fontWeight: 600 }}>📞 {profile.phone}</div>
          </div>
        )}
        {profile.role === 'driver' && (
          <>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: 12, color: '#9ca3af' }}>Рейтинг</div>
              <div className="stars">{'★'.repeat(Math.round(profile.rating))}{'☆'.repeat(5 - Math.round(profile.rating))} {profile.rating}</div>
            </div>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: 12, color: '#9ca3af' }}>Поездок</div>
              <div style={{ fontWeight: 600 }}>{profile.total_rides}</div>
            </div>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: 12, color: '#9ca3af' }}>Стаж</div>
              <div style={{ fontWeight: 600 }}>{profile.experience_years} лет</div>
            </div>
          </>
        )}
        {profile.role === 'client' && (
          <>
            {profile.car_brand && (
              <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: 12, color: '#9ca3af' }}>Автомобиль</div>
                <div style={{ fontWeight: 600 }}>🚗 {profile.car_brand} {profile.car_model}</div>
              </div>
            )}
            {profile.car_number && (
              <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: 12, color: '#9ca3af' }}>Госномер</div>
                <div style={{ fontWeight: 600 }}>📋 {profile.car_number}</div>
              </div>
            )}
          </>
        )}
      </div>
      {profile.about_me && (
        <p style={{ marginTop: 16, color: '#6b7280', fontStyle: 'italic', maxWidth: 400, margin: '16px auto 0' }}>
          «{profile.about_me}»
        </p>
      )}
    </div>

    <h2 style={{ marginBottom: 12 }}>⭐ Отзывы ({reviews.length})</h2>
    {reviews.length === 0 ? (
      <p style={{ color: '#6b7280', textAlign: 'center', padding: 40 }}>Нет отзывов</p>
    ) : (
      reviews.map(r => (
        <div key={r.id} className="card mb-1">
          <div className="flex items-center justify-between">
            <div className="stars">{'★'.repeat(r.rating)}{'☆'.repeat(5 - r.rating)}</div>
            <span style={{ fontSize: 12, color: '#9ca3af' }}>{new Date(r.created_at).toLocaleDateString('ru')}</span>
          </div>
          {r.comment && <p style={{ marginTop: 4 }}>{r.comment}</p>}
          {r.reviewer_email && <div style={{ fontSize: 11, color: '#9ca3af', marginTop: 2 }}>от {r.reviewer_email}</div>}
        </div>
      ))
    )}
  </div>
);
	}