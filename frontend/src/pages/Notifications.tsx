import { useState, useEffect } from 'react';
import { notificationsAPI } from '../api/client';
import { Notification } from '../types';

export default function Notifications() {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);

  const load = async (p: number) => {
    setLoading(true);
    try {
      const { data } = await notificationsAPI.getNotifications(false, p);
      setNotifications(data.items || []);
      setTotal(data.total || 0);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(page); }, [page]);

  const handleMarkAllRead = async () => {
    await notificationsAPI.markAllRead();
    await load(page);
  };

  const typeIcon: Record<string, string> = {
    new_order: '🆕',
    order_accepted: '✅',
    order_rejected: '❌',
    order_started: '🚗',
    order_completed: '🏁',
    order_cancelled: '🚫',
    new_message: '💬',
    verification_approved: '🎉',
    verification_rejected: '⚠️',
    payment_received: '💰',
    review_received: '⭐',
  };

  if (loading) return <div className="loader"><div className="spinner" /></div>;

  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <h1 className="page-title" style={{ margin: 0 }}>Уведомления</h1>
        <button className="btn btn-secondary btn-sm" onClick={handleMarkAllRead}>Прочитать все</button>
      </div>

      {notifications.length === 0 ? (
        <p style={{ textAlign: 'center', color: '#6b7280', padding: 40 }}>Уведомлений нет</p>
      ) : (
        notifications.map(n => (
          <div key={n.id} className={`card mb-1 ${n.is_read ? '' : ''}`} style={{ borderLeft: n.is_read ? 'none' : '4px solid var(--color-secondary)' }}>
            <div className="flex items-start gap-1">
              <span style={{ fontSize: 20 }}>{typeIcon[n.type] || '📌'}</span>
              <div style={{ flex: 1 }}>
                <strong>{n.title}</strong>
                <p style={{ fontSize: 14, color: '#6b7280' }}>{n.body}</p>
                <span style={{ fontSize: 11, color: '#9ca3af' }}>{new Date(n.created_at).toLocaleString('ru')}</span>
              </div>
              {!n.is_read && <span style={{ width: 8, height: 8, borderRadius: '50%', background: 'var(--color-secondary)', flexShrink: 0, marginTop: 4 }} />}
            </div>
          </div>
        ))
      )}

      {total > 20 && (
        <div className="flex items-center justify-center gap-1 mt-2">
          <button className="btn btn-secondary btn-sm" disabled={page === 1} onClick={() => setPage(page - 1)}>←</button>
          <span>Стр. {page} из {Math.ceil(total / 20)}</span>
          <button className="btn btn-secondary btn-sm" disabled={page >= Math.ceil(total / 20)} onClick={() => setPage(page + 1)}>→</button>
        </div>
      )}
    </div>
  );
}