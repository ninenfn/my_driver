import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { paymentsAPI } from '../api/client';
import apiClient from '../api/client';
import { Payment } from '../types';
import { useAuth } from '../store/auth';

interface AdminPayment extends Payment {
  client_email?: string;
  driver_email?: string;
  client_id?: string;
  driver_id?: string;
}

export default function Payments() {
  const navigate = useNavigate();
  const { isAdmin, isClient, isDriver } = useAuth();
  const [payments, setPayments] = useState<AdminPayment[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);

  useEffect(() => {
    const load = async () => {
      try {
        if (isAdmin) {
          const { data } = await apiClient.get('/api/admin/payments', { params: { page, per_page: 20 } });
          setPayments(data.items || []);
          setTotal(data.total || 0);
        } else if (isClient) {
          const { data } = await paymentsAPI.getMyPayments(page);
          setPayments(data.items || []);
          setTotal(data.total || 0);
        } else if (isDriver) {
          const { data } = await apiClient.get('/api/payments/driver', { params: { page } });
          setPayments(data.items || []);
          setTotal(data.total || 0);
        }
      } catch {} finally { setLoading(false); }
    };
    load();
  }, [page, isAdmin, isClient, isDriver]);

  const statusLabel: Record<string, string> = {
    pending: '⏳ Ожидает', paid: '✅ Оплачен', refunded: '↩️ Возврат', failed: '❌ Ошибка',
  };

  if (loading) return <div className="loader"><div className="spinner" /></div>;

  return (
    <div>
      <h1 className="page-title">{isDriver ? 'История поездок' : 'Платежи'}</h1>
      <p className="page-subtitle">Всего: {total}</p>
      {payments.length === 0 ? (
        <p style={{ textAlign: 'center', color: '#6b7280', padding: 40 }}>Нет данных</p>
      ) : (
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Дата</th>
                <th>Сумма</th>
                <th>Статус</th>
                <th>Метод</th>
                {isAdmin && <th>Клиент</th>}
                {isAdmin && <th>Водитель</th>}
                <th>ID транзакции</th>
              </tr>
            </thead>
            <tbody>
              {payments.map(p => (
                <tr key={p.id}>
                  <td style={{ fontSize: 13 }}>{new Date(p.created_at).toLocaleString('ru')}</td>
                  <td><strong>{p.amount.toLocaleString('ru')} ₽</strong></td>
                  <td><span className={`status-badge status-${p.status === 'paid' ? 'completed' : 'cancelled'}`}>{statusLabel[p.status] || p.status}</span></td>
                  <td>{p.payment_method === 'card' ? '💳 Карта' : '💵 Наличные'}</td>
                  {isAdmin && (
                    <td style={{ fontSize: 12 }}>
                      {p.client_email ? (
                        <span style={{ cursor: 'pointer', color: '#3b82f6', textDecoration: 'underline' }} onClick={() => navigate(`/user-profile/${p.client_id}`)}>
                          {p.client_email}
                        </span>
                      ) : '—'}
                    </td>
                  )}
                  {isAdmin && (
                    <td style={{ fontSize: 12 }}>
                      {p.driver_email ? (
                        <span style={{ cursor: 'pointer', color: '#f97316', textDecoration: 'underline' }} onClick={() => navigate(`/user-profile/${p.driver_id}`)}>
                          {p.driver_email}
                        </span>
                      ) : '—'}
                    </td>
                  )}
                  <td style={{ fontSize: 11, fontFamily: 'monospace' }}>{p.transaction_id || '—'}</td>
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