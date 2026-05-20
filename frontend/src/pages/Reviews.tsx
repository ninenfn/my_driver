import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { reviewsAPI } from '../api/client';
import apiClient from '../api/client';
import { useAuth } from '../store/auth';

interface AdminReview {
  id: string;
  order_id: string;
  reviewer_id: string;
  target_user_id: string;
  rating: number;
  comment: string | null;
  created_at: string;
  reviewer_email?: string;
  target_email?: string;
  target_profile_id?: string | null;
}

export default function Reviews() {
  const navigate = useNavigate();
  const { isAdmin } = useAuth();
  const [aboutMe, setAboutMe] = useState<AdminReview[]>([]);
  const [writtenByMe, setWrittenByMe] = useState<AdminReview[]>([]);
  const [allReviews, setAllReviews] = useState<AdminReview[]>([]);
  const [tab, setTab] = useState<'received' | 'given'>('received');
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');

  useEffect(() => {
    const load = async () => {
      try {
        if (isAdmin) {
          const { data } = await apiClient.get('/api/admin/reviews', { params: { page, per_page: 20 } });
          setAllReviews(data.items || []);
          setTotal(data.total || 0);
        } else {
          const [received, given] = await Promise.all([
            apiClient.get('/api/reviews/about-me', { params: { page: 1 } }),
            apiClient.get('/api/reviews/written-by-me', { params: { page: 1 } }),
          ]);
          setAboutMe(received.data.items || []);
          setWrittenByMe(given.data.items || []);
        }
      } catch {} finally { setLoading(false); }
    };
    load();
  }, [isAdmin, page]);

  const filtered = search
    ? allReviews.filter(r => (r.comment || '').toLowerCase().includes(search.toLowerCase()))
    : allReviews;

  if (loading) return <div className="loader"><div className="spinner" /></div>;

  if (isAdmin) {
    return (
      <div>
        <h1 className="page-title">Отзывы</h1>
        <p className="page-subtitle">Всего: {total}</p>
        <input className="input mb-2" placeholder="🔍 Поиск по комментарию..." value={search} onChange={e => setSearch(e.target.value)} />
        {filtered.length === 0 ? (
          <p style={{ textAlign: 'center', color: '#6b7280', padding: 40 }}>Нет отзывов</p>
        ) : (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Дата</th>
                  <th>Оценка</th>
                  <th>Комментарий</th>
                  <th>Заказ</th>
                  <th>Кто</th>
                  <th>Кому</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(r => (
                  <tr key={r.id}>
                    <td style={{ fontSize: 13 }}>{new Date(r.created_at).toLocaleString('ru')}</td>
                    <td><span className="stars">{'★'.repeat(r.rating)}{'☆'.repeat(5 - r.rating)}</span></td>
                    <td>{r.comment || '—'}</td>
                    <td>
                      <span style={{ cursor: 'pointer', color: '#f97316', textDecoration: 'underline' }} onClick={() => navigate(`/orders/${r.order_id}`)}>
                        {r.order_id.slice(0, 8)}...
                      </span>
                    </td>


<td style={{ fontSize: 12 }}>
  <span style={{ cursor: 'pointer', color: '#3b82f6', textDecoration: 'underline' }} onClick={() => navigate(`/user-profile/${r.reviewer_id}`)}>
    {r.reviewer_email || r.reviewer_id.slice(0, 8)}
  </span>
</td>
<td style={{ fontSize: 12 }}>
  {r.target_profile_id ? (
    <span style={{ cursor: 'pointer', color: '#f97316', textDecoration: 'underline' }} onClick={() => navigate(`/drivers/${r.target_profile_id}`)}>
      {r.target_email || r.target_user_id.slice(0, 8)}
    </span>
  ) : (
    <span style={{ cursor: 'pointer', color: '#3b82f6', textDecoration: 'underline' }} onClick={() => navigate(`/user-profile/${r.target_user_id}`)}>
      {r.target_email || r.target_user_id.slice(0, 8)}
    </span>
  )}
</td>



                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {total > 20 && (
          <div className="flex items-center justify-center gap-1 mt-2">
            <button className="btn btn-secondary btn-sm" disabled={page === 1} onClick={() => setPage(p => p - 1)}>←</button>
            <span>Стр. {page} из {Math.ceil(total / 20)}</span>
            <button className="btn btn-secondary btn-sm" disabled={page >= Math.ceil(total / 20)} onClick={() => setPage(p => p + 1)}>→</button>
          </div>
        )}
      </div>
    );
  }

  const items = tab === 'received' ? aboutMe : writtenByMe;

  return (
    <div>
      <h1 className="page-title">Отзывы</h1>
      <div className="flex gap-1 mb-2">
        <button className={`btn btn-sm ${tab === 'received' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setTab('received')}>Обо мне ({aboutMe.length})</button>
        <button className={`btn btn-sm ${tab === 'given' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setTab('given')}>Мои ({writtenByMe.length})</button>
      </div>
      {items.length === 0 ? (
        <p style={{ color: '#6b7280', textAlign: 'center', padding: 40 }}>Нет отзывов</p>
      ) : (
items.map(r => (
  <div key={r.id} className="card mb-1">
    <div className="flex items-center justify-between">
      <div>
        <div className="stars">{'★'.repeat(r.rating)}{'☆'.repeat(5 - r.rating)}</div>
        {r.comment && <p style={{ marginTop: 4 }}>{r.comment}</p>}
      </div>
      <div style={{ textAlign: 'right' }}>
        <div style={{ fontSize: 12, color: '#9ca3af' }}>{new Date(r.created_at).toLocaleDateString('ru')}</div>
        {tab === 'received' && r.reviewer_email && (
          <span style={{ cursor: 'pointer', color: '#f97316', fontSize: 12, textDecoration: 'underline' }} onClick={() => navigate(`/user-profile/${r.reviewer_id}`)}>
            👤 {r.reviewer_email}
          </span>
        )}
        {tab === 'given' && r.target_email && (
          <span style={{ cursor: 'pointer', color: '#f97316', fontSize: 12, textDecoration: 'underline' }} onClick={() => navigate(`/user-profile/${r.target_user_id}`)}>
            👤 {r.target_email}
          </span>
        )}
      </div>
    </div>
  </div>
))
      )}
    </div>
  );
}