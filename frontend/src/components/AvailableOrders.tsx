import { useState, useEffect } from 'react';
import { ordersAPI } from '../api/client';
import { Order } from '../types';

interface Props {
  onRespond: () => void;
}

export default function AvailableOrders({ onRespond }: Props) {
  const [orders, setOrders] = useState<Order[]>([]);
  const [respondedIds, setRespondedIds] = useState<Set<string>>(new Set());

const load = async () => {
  try {
    const { data } = await ordersAPI.getAvailable();
    setOrders(data.items || []);

    const responded = new Set<string>();
    for (const order of data.items || []) {
      try {
        const res = await ordersAPI.hasResponded(order.id);
        if (res.data.responded) responded.add(order.id);
      } catch {}
    }
    setRespondedIds(responded);
  } catch {}
};

  useEffect(() => { load(); }, []);

  const handleRespond = async (id: string) => {
    try {
      await ordersAPI.respond(id);
      setRespondedIds(prev => new Set(prev).add(id));
      onRespond();
    } catch {}
  };

  if (orders.length === 0) return <p style={{ color: '#6b7280' }}>Нет доступных заказов</p>;

  return (
    <div className="flex flex-col gap-1">
      {orders.map(o => (
        <div key={o.id} className="card">
          <div>
            <strong>{o.pickup_address}</strong> → {o.destination_address}
          </div>
          <div style={{ fontSize: 14, color: '#6b7280' }}>
            {new Date(o.pickup_time).toLocaleString('ru')} · {o.price?.toLocaleString('ru')} ₽
          </div>
          {o.comment && <p style={{ fontSize: 13, color: '#6b7280', marginTop: 4 }}>{o.comment}</p>}
          
          {respondedIds.has(o.id) ? (
            <div className="alert alert-success mt-1" style={{ fontSize: 13 }}>
              ✅ Заявка отправлена. Ожидайте решения клиента.
            </div>
          ) : (
            <div className="flex gap-1 mt-1">
              <button className="btn btn-primary btn-sm" onClick={() => handleRespond(o.id)}>
                💬 Откликнуться
              </button>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}