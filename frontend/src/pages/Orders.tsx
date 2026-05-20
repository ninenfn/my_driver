import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ordersAPI, driversAPI } from '../api/client';
import { Order } from '../types';

export default function Orders() {
  const navigate = useNavigate();
  const [orders, setOrders] = useState<Order[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [driverNames, setDriverNames] = useState<Record<string, string>>({});

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const params: Record<string, string | number> = { page, per_page: 10 };
        if (statusFilter) params.status_filter = statusFilter;
        const { data } = await ordersAPI.getOrders(params);
        setOrders(data.items);
        setTotal(data.total);
      } catch {} finally { setLoading(false); }
    };
    load();
  }, [page, statusFilter]);

  useEffect(() => {
    orders.forEach(async (o) => {
      if (o.driver_id && !driverNames[o.driver_id]) {
        try {
          const res = await driversAPI.getDriverByUserId(o.driver_id);
          setDriverNames(prev => ({ ...prev, [o.driver_id]: res.data.full_name }));
        } catch {}
      }
    });
  }, [orders]);

  const statusLabel: Record<string, string> = {
    searching: '🔍 Ищет', accepted: '✅ Принят', in_progress: '🚗 В пути', completed: '🏁 Завершён', cancelled: '❌ Отменён',
  };

  return (
    <div>
      <h1 className="page-title">Заказы</h1>
      <p className="page-subtitle">Всего: {total}</p>
      <div className="flex gap-1 mb-2" style={{ flexWrap: 'wrap' }}>
        {['', 'searching', 'accepted', 'in_progress', 'completed', 'cancelled'].map(s => (
          <button key={s} className={`btn btn-sm ${statusFilter === s ? 'btn-primary' : 'btn-secondary'}`} onClick={() => { setStatusFilter(s); setPage(1); }}>
            {s === '' ? 'Все' : statusLabel[s] || s}
          </button>
        ))}
      </div>
      {loading ? <div className="loader"><div className="spinner" /></div> : orders.length === 0 ? (
        <p style={{ textAlign: 'center', color: '#6b7280', padding: 40 }}>Заказов нет</p>
      ) : (
        <div className="table-wrapper">
          <table>
            <thead>
              <tr><th>Дата</th><th>Откуда</th><th>Куда</th><th>Водитель</th><th>Статус</th><th>Цена</th><th></th></tr>
            </thead>
            <tbody>
              {orders.map(o => (
                <tr key={o.id} style={{ cursor: 'pointer' }} onClick={() => navigate(`/orders/${o.id}`)}>
                  <td>{new Date(o.created_at).toLocaleString('ru')}</td>
                  <td>{o.pickup_address?.slice(0, 25)}</td>
                  <td>{o.destination_address?.slice(0, 25)}</td>
                  <td>{o.driver_id ? `🚗 ${driverNames[o.driver_id] || 'Водитель'}` : '—'}</td>
                  <td><span className={`status-badge status-${o.status}`}>{statusLabel[o.status]}</span></td>
                  <td>{o.price ? `${o.price.toLocaleString('ru')} ₽` : '-'}</td>
                  <td><button className="btn btn-ghost btn-sm">→</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {total > 10 && (
        <div className="flex items-center justify-center gap-1 mt-2">
          <button className="btn btn-secondary btn-sm" disabled={page === 1} onClick={() => setPage(p => p - 1)}>←</button>
          <span>Стр. {page} из {Math.ceil(total / 10)}</span>
          <button className="btn btn-secondary btn-sm" disabled={page >= Math.ceil(total / 10)} onClick={() => setPage(p => p + 1)}>→</button>
        </div>
      )}
    </div>
  );
}