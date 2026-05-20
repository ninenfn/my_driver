import { useState, useEffect, FormEvent } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ordersAPI, messagesAPI, paymentsAPI, driversAPI, reviewsAPI } from '../api/client';
import { useAuth } from '../store/auth';
import { Order, Message } from '../types';




const toLocalDatetime = (isoString: string | null) => {
  if (!isoString) return '';
  const d = new Date(isoString);
  const local = new Date(d.getTime() - d.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 16);
};


export default function OrderDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user, isClient, isDriver } = useAuth();
  const [order, setOrder] = useState<Order | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [newMsg, setNewMsg] = useState('');
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [driverName, setDriverName] = useState<string | null>(null);
  const [clientName, setClientName] = useState<string | null>(null);
  const [isPaid, setIsPaid] = useState(false);
  
  
const [clientHasReview, setClientHasReview] = useState(false);
const [driverHasReview, setDriverHasReview] = useState(false);
  
  const [rating, setRating] = useState(5);
const [reviewText, setReviewText] = useState('');

const [responses, setResponses] = useState<{ id: string; driver_id: string; driver_name: string; rating: number; experience: number; profile_id: string; is_available: boolean }[]>([]);

const [editing, setEditing] = useState(false);
const [editPickupTime, setEditPickupTime] = useState('');
const [editPricePerKm, setEditPricePerKm] = useState(50);

const load = async () => {
  if (!id) return;
  
  

  try {
    const { data: o } = await ordersAPI.getOrder(id);
	console.log('ORDER LOADED:', o.id, o.status);
    setOrder(o);

    const { data: m } = await messagesAPI.getMessages(id, 1, o.driver_id);
    setMessages(m.items || []);

    // Проверяем оплату
    try {
      const res = await paymentsAPI.getMyPayments(1);
      const found = res.data.items?.find((p: { order_id: string; status: string }) => p.order_id === id && p.status === 'paid');
      setIsPaid(!!found);
    } catch {
      setIsPaid(false);
    }

if (o.driver_id) {
  try {
    const driverRes = await driversAPI.getDriverByUserId(o.driver_id);
    setDriverName(driverRes.data.full_name);
  } catch (err) {
    console.error('DRIVER ERROR:', err);
    setDriverName(null);
  }
}

    // Проверяем есть ли уже отзыв
    //setHasReview(false);
    /*if (o && o.status === 'completed') {
      try {
        const reviewRes = await reviewsAPI.getByOrder(id);
        
        if (reviewRes.data && reviewRes.data.id) {
      
          setHasReview(true);
        }
      } catch(e) {
     
      }
    }*/
	
if (o.status === 'completed') {
  try {
    const reviewRes = await reviewsAPI.getByOrder(id);
    if (reviewRes.data && reviewRes.data.id) {
      if (isClient) setClientHasReview(true);
      if (isDriver) setDriverHasReview(true);
    }
  } catch {}
}

    // Загружаем отклики
    if (isClient && o.status === 'searching') {
      ordersAPI.getResponses(id).then(res => setResponses(res.data)).catch(() => {});
    }
  } catch {} finally { setLoading(false); }
};

  useEffect(() => { load(); }, [id]);

  const handleAction = async (action: () => Promise<unknown>) => {
    setActionLoading(true);
    try {
      await action();
      await load();
    } catch {
      // ignore
    } finally {
      setActionLoading(false);
    }
  };

  const handleSendMessage = async (e: FormEvent) => {
    e.preventDefault();
    if (!newMsg.trim() || !id) return;
    await messagesAPI.sendMessage(id, newMsg.trim());
    setNewMsg('');
    const { data } = await messagesAPI.getMessages(id);
    setMessages(data.items || []);
  };

const handlePay = async () => {
  if (!id) return;
  try {
    const res = await paymentsAPI.getMyPayments(1);
    const existing = res.data.items?.find((p: { order_id: string; status: string }) => p.order_id === id);
    
    if (existing && existing.status === 'paid') {
      alert('Уже оплачено');
      await load();
      return;
    }
    
    if (existing && existing.status === 'pending') {
      await paymentsAPI.pay(existing.id);
      console.log('Paid existing payment');
      await load();
      return;
    }
    
    const { data: payment } = await paymentsAPI.createPayment(id);
    console.log('Created payment:', payment.id);
    await paymentsAPI.pay(payment.id);
    console.log('Payment paid');
    await load();
  } catch (err) {
    console.error('PAY ERROR:', err);
  }
};
  const statusLabel: Record<string, string> = {
    searching: '🔍 Ищет водителя',
    accepted: '✅ Принят',
    in_progress: '🚗 В пути',
    completed: '🏁 Завершён',
    cancelled: '❌ Отменён',
  };

  if (loading) return <div className="loader"><div className="spinner" /></div>;
  if (!order) return <p>Заказ не найден</p>;

  return (
    <div>
      <button className="btn btn-ghost mb-2" onClick={() => navigate(-1)}>← Назад</button>

      <div className="card mb-2">
        <div className="flex items-center justify-between mb-2">
          <h1 className="page-title" style={{ margin: 0 }}>Заказ</h1>
          <span className={`status-badge status-${order.status}`}>{statusLabel[order.status]}</span>
        </div>

        <div className="grid grid-2">
          <div><strong>Откуда:</strong> {order.pickup_address}</div>
          <div><strong>Куда:</strong> {order.destination_address}</div>
          <div><strong>Время подачи:</strong> {new Date(order.pickup_time).toLocaleString('ru')}</div>
          <div><strong>Цена:</strong> {order.price ? `${order.price.toLocaleString('ru')} ₽` : 'Не рассчитана'}</div>
          {order.estimated_distance_km && <div><strong>Расстояние:</strong> {order.estimated_distance_km} км</div>}
          {order.estimated_duration_min && <div><strong>Время в пути:</strong> ~{order.estimated_duration_min} мин</div>}
          {driverName && <div><strong>🚗 Водитель:</strong> {driverName}</div>}
          {clientName && <div><strong>🧑 Клиент:</strong> {clientName}</div>}
        </div>
        {order.comment && <p style={{ marginTop: 8, color: '#6b7280' }}>Комментарий: {order.comment}</p>}
      </div>
	  
	  
	  
	  
      {/* Отклики водителей */}
      {isClient && order.status === 'searching' && responses.length > 0 && (
        <div className="card mb-2">
          <h3>📋 Отклики водителей ({responses.length})</h3>
          {responses.map(r => (
            <div key={r.id} className="flex items-center justify-between" style={{ padding: '8px 0', borderBottom: '1px solid #eee' }}>
              <div>
                <strong>{r.driver_name}</strong>
<button 
  className="btn btn-ghost btn-sm"
  onClick={() => navigate(`/drivers/${r.profile_id}`)}
>
  👤 Профиль
</button>

                <div style={{ fontSize: 13, color: '#6b7280' }}>⭐ {r.rating} · Стаж: {r.experience} лет</div>
              </div>
			  
			  

{r.is_available ? (
  <button className="btn btn-primary btn-sm"
    onClick={() => {
      ordersAPI.choose(order.id, r.driver_id)
        .then(() => load())
        .catch(() => load());
    }}>
    ✅ Выбрать
  </button>
) : (
  <span style={{ color: '#ef4444', fontSize: 13 }}>🔴 Занят</span>
)}
  

            </div>
          ))}
        </div>
      )}


{/* Кнопки действий */}
<div className="flex gap-1 mb-2" style={{ flexWrap: 'wrap' }}>
  {isDriver && order.status === 'searching' && (
    <button className="btn btn-primary" disabled={actionLoading} onClick={() => handleAction(() => ordersAPI.respond(order.id))}>💬 Откликнуться</button>
  )}
  {isClient && order.status === 'negotiating' && (
    <>
      <button className="btn btn-primary" disabled={actionLoading} onClick={() => handleAction(() => ordersAPI.hire(order.id))}>✅ Нанять водителя</button>
      <button className="btn btn-danger" disabled={actionLoading} onClick={() => handleAction(() => ordersAPI.rejectDriver(order.id))}>❌ Отказаться</button>
    </>
  )}
  {isDriver && order.status === 'negotiating' && (
    <button className="btn btn-danger" disabled={actionLoading} onClick={() => {
  ordersAPI.rejectDriver(order.id)
    .then(() => navigate('/dashboard'))
    .catch(() => {});
}}>❌ Отказаться от заказа</button>
  )}

  
  {isDriver && order.status === 'accepted' && (
  <>
    <button className="btn btn-primary" disabled={actionLoading} onClick={() => handleAction(() => ordersAPI.start(order.id))}>🚗 Начать поездку</button>
    <button className="btn btn-danger" disabled={actionLoading} onClick={() => {
  ordersAPI.rejectDriver(order.id)
    .then(() => navigate('/dashboard'))
    .catch(() => {});
}}>❌ Отменить заказ</button>
  </>
)}
  
  {isClient && order.status === 'in_progress' && (
    <button className="btn btn-success" disabled={actionLoading} onClick={() => handleAction(() => ordersAPI.complete(order.id))}>🏁 Завершить поездку</button>
  )}
{isClient && order.status === 'completed' && !isPaid && (
  <button className="btn btn-primary" disabled={actionLoading} onClick={handlePay}>💳 Оплатить {order.price?.toLocaleString('ru')} ₽</button>
)}
{isPaid && <div className="alert alert-success">✅ Оплачено</div>}
  {isClient && ['searching'].includes(order.status) && (
    <button className="btn btn-danger" disabled={actionLoading} onClick={() => handleAction(() => ordersAPI.cancel(order.id, 'Отменено клиентом'))}>Отменить заказ</button>
  )}
  
  

  
{isClient && order.status === 'searching' && (
  <>
    <button className="btn btn-secondary btn-sm" onClick={() => {
  setEditing(true);
  setEditPickupTime(toLocalDatetime(order.pickup_time));
  // Вычисляем цену за км из текущей цены и расстояния
  const pricePerKm = order.estimated_distance_km && order.estimated_distance_km > 0 
    ? Math.round((order.price || 500) / order.estimated_distance_km) 
    : 50;
  setEditPricePerKm(pricePerKm);
}}>✏️ Изменить</button>
   
  </>
)}

</div>

{editing && (
  <div className="card mb-2">
    <h3>✏️ Изменить заказ</h3>
    <div className="grid grid-2">
      <div>
        <label className="label">🕐 Время подачи</label>
        <input className="input" type="datetime-local" value={editPickupTime} onChange={e => setEditPickupTime(e.target.value)} />
      </div>
      <div>
        <label className="label">💰 Цена за 1 км (₽)</label>
        <input className="input" type="number" min="0" max="500" value={editPricePerKm} onChange={e => setEditPricePerKm(Number(e.target.value))} />
      </div>
    </div>
    <div className="flex gap-1 mt-2">
      <button className="btn btn-primary btn-sm" onClick={async () => {
        await ordersAPI.updateOrder(order.id, {
          pickup_address: order.pickup_address,
          pickup_latitude: order.pickup_latitude,
          pickup_longitude: order.pickup_longitude,
          destination_address: order.destination_address,
          destination_latitude: order.destination_latitude,
          destination_longitude: order.destination_longitude,
          pickup_time: new Date(editPickupTime).toISOString(),
          comment: order.comment,
          price_per_km: editPricePerKm,
        });
        setEditing(false);
        await load();
      }}>💾 Сохранить</button>
      <button className="btn btn-secondary btn-sm" onClick={() => setEditing(false)}>Отмена</button>
    </div>
  </div>
)}



      {/* Чат */}
	  {order.driver_id && order.status !== 'completed' && !isPaid && (
      <div className="card mb-2">
        <h3 className="mb-1">💬 Чат с {isClient ? 'водителем' : 'клиентом'}</h3>
        <div className="chat-container">
          <div className="chat-messages">
            {messages.map(m => (
              <div key={m.id} className={`chat-message ${m.sender_id === user?.id ? 'chat-message-mine' : 'chat-message-other'}`}>
                {m.text}
                <div style={{ fontSize: 10, opacity: 0.7, marginTop: 2 }}>
                  {new Date(m.sent_at).toLocaleTimeString('ru', { hour: '2-digit', minute: '2-digit' })}
                  {m.is_read ? ' ✓✓' : ' ✓'}
                </div>
              </div>
            ))}
          </div>
          <form onSubmit={handleSendMessage} className="chat-input-area">
            <input className="input" value={newMsg} onChange={e => setNewMsg(e.target.value)} placeholder="Сообщение..." />
            <button className="btn btn-primary btn-sm" type="submit">→</button>
          </form>
        </div>
      </div>)
	  }
	  
	
	  
	  
{/* Отзыв для клиента */}
{order?.status === 'completed' && isClient && !clientHasReview && (
  <div className="card mb-2">
    <h3>⭐ Оставить отзыв о водителе</h3>
    <div className="stars mb-1" style={{ fontSize: 28 }}>
      {[1,2,3,4,5].map(s => (
        <span
          key={s}
          onClick={() => setRating(s)}
          style={{ cursor: 'pointer', color: s <= rating ? '#f97316' : '#ddd' }}
        >
          ★
        </span>
      ))}
    </div>
    <textarea
      className="input mb-1"
      value={reviewText}
      onChange={e => setReviewText(e.target.value)}
      placeholder="Ваш отзыв о водителе..."
      rows={3}
    />
    <button
      className="btn btn-primary"
      onClick={async () => {
        await reviewsAPI.createReview(order.id, rating, reviewText);
        setClientHasReview(true);
      }}
    >
      Отправить отзыв
    </button>
  </div>
)}
{clientHasReview && <div className="alert alert-success">✅ Отзыв о водителе оставлен</div>}

{/* Отзыв для водителя */}
{order?.status === 'completed' && isDriver && !driverHasReview && (
  <div className="card mb-2">
    <h3>⭐ Оставить отзыв о клиенте</h3>
    <div className="stars mb-1" style={{ fontSize: 28 }}>
      {[1,2,3,4,5].map(s => (
        <span
          key={s}
          onClick={() => setRating(s)}
          style={{ cursor: 'pointer', color: s <= rating ? '#f97316' : '#ddd' }}
        >
          ★
        </span>
      ))}
    </div>
    <textarea
      className="input mb-1"
      value={reviewText}
      onChange={e => setReviewText(e.target.value)}
      placeholder="Ваш отзыв о клиенте..."
      rows={3}
    />
    <button
      className="btn btn-primary"
      onClick={async () => {
        await reviewsAPI.createReview(order.id, rating, reviewText);
        setDriverHasReview(true);
      }}
    >
      Отправить отзыв
    </button>
  </div>
)}
{driverHasReview && <div className="alert alert-success">✅ Отзыв о клиенте оставлен</div>}	  
	  
	  
	  
	  
    </div>
	
  );
}