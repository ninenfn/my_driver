import { useState, useEffect, FormEvent, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../store/auth';
import { ordersAPI, driversAPI, geoAPI } from '../api/client';
import { Order, DriverPublic } from '../types';
import { MapContainer, TileLayer, Marker, Popup, Polyline } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import AvailableOrders from '../components/AvailableOrders';




delete (L.Icon.Default.prototype as { _getIconUrl?: unknown })._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

interface Suggestion {
  lat: number;
  lon: number;
  display_name: string;
}

export default function Dashboard() {
  const { user, isClient, isDriver, isAdmin } = useAuth();

useEffect(() => {
  if (isAdmin) {
    navigate('/admin', { replace: true });
  }
}, [isAdmin]);


  const navigate = useNavigate();
  const [orders, setOrders] = useState<Order[]>([]);
  const [drivers, setDrivers] = useState<DriverPublic[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);

  const [pickup, setPickup] = useState('');
  const [dest, setDest] = useState('');




const getDefaultTime = () => {
  const n = new Date();
  return new Date(n.getTime() - n.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
};
const [pickupTime, setPickupTime] = useState(getDefaultTime());



  const [comment, setComment] = useState('');
  const [pricePerKm, setPricePerKm] = useState(50);
  const [error, setError] = useState('');

  const [pickupCoords, setPickupCoords] = useState<[number, number] | null>(null);
  const [destCoords, setDestCoords] = useState<[number, number] | null>(null);
  const [routeGeometry, setRouteGeometry] = useState<[number, number][] | null>(null);
  const [distance, setDistance] = useState<number | null>(null);
  const [duration, setDuration] = useState<number | null>(null);

  const [pickupSuggestions, setPickupSuggestions] = useState<Suggestion[]>([]);
  const [destSuggestions, setDestSuggestions] = useState<Suggestion[]>([]);
  const [showPickupSuggestions, setShowPickupSuggestions] = useState(false);
  const [showDestSuggestions, setShowDestSuggestions] = useState(false);
  const [isSearchingPickup, setIsSearchingPickup] = useState(false);
  const [isSearchingDest, setIsSearchingDest] = useState(false);

  const [driverNames, setDriverNames] = useState<Record<string, string>>({});

  const pickupRef = useRef<HTMLDivElement>(null);
  const destRef = useRef<HTMLDivElement>(null);
  const pickupTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const destTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  



const loadOrders = useCallback(async () => {
  try {
    const { data } = await ordersAPI.getOrders({ per_page: 5 });
    setOrders(data.items);
  } catch {}
}, []);

  useEffect(() => {
    const load = async () => {
      try {
        const { data: ordersData } = await ordersAPI.getOrders({ per_page: 5 });
        setOrders(ordersData.items);
        if (isClient) {
          const { data: driversData } = await driversAPI.getTopRated(5);
          setDrivers(driversData);
        }
      } catch {
        // ignore
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [isClient]);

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

  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (pickupRef.current && !pickupRef.current.contains(e.target as Node)) setShowPickupSuggestions(false);
      if (destRef.current && !destRef.current.contains(e.target as Node)) setShowDestSuggestions(false);
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  const handleSuggest = useCallback(async (
    value: string, setter: (s: Suggestion[]) => void, show: (b: boolean) => void, setSearching: (b: boolean) => void,
  ) => {
    if (value.length < 2) { setter([]); show(false); return; }
    setSearching(true);
    try {
      const { data } = await geoAPI.suggest(value);
      setter(data);
      show(data.length > 0);
    } catch { setter([]); } finally { setSearching(false); }
  }, []);

  const onPickupChange = (value: string) => {
    setPickup(value); setPickupCoords(null);
    if (value.includes(' ')) {
      if (pickupTimerRef.current) clearTimeout(pickupTimerRef.current);
      handleSuggest(value, setPickupSuggestions, setShowPickupSuggestions, setIsSearchingPickup);
    } else {
      if (pickupTimerRef.current) clearTimeout(pickupTimerRef.current);
      pickupTimerRef.current = setTimeout(() => {
        handleSuggest(value, setPickupSuggestions, setShowPickupSuggestions, setIsSearchingPickup);
      }, 11);
    }
  };

  const onDestChange = (value: string) => {
    setDest(value); setDestCoords(null);
    if (value.includes(' ')) {
      if (destTimerRef.current) clearTimeout(destTimerRef.current);
      handleSuggest(value, setDestSuggestions, setShowDestSuggestions, setIsSearchingDest);
    } else {
      if (destTimerRef.current) clearTimeout(destTimerRef.current);
      destTimerRef.current = setTimeout(() => {
        handleSuggest(value, setDestSuggestions, setShowDestSuggestions, setIsSearchingDest);
      }, 11);
    }
  };

  const selectSuggestion = (s: Suggestion, setAddress: (v: string) => void, setCoords: (c: [number, number]) => void, setSuggestions: (s: Suggestion[]) => void, show: (b: boolean) => void) => {
    setAddress(s.display_name); setCoords([s.lat, s.lon]); setSuggestions([]); show(false);
  };

  const buildRoute = async () => {
    if (!pickupCoords || !destCoords) return;
    try {
      const { data } = await geoAPI.route(pickupCoords[0], pickupCoords[1], destCoords[0], destCoords[1]);
      if (data.found && data.geometry) {
        setRouteGeometry(data.geometry.coordinates.map((c: number[]) => [c[1], c[0]] as [number, number]));
        setDistance(data.distance_km);
        setDuration(data.duration_min);
      }
    } catch {}
  };

  const handleCreateOrder = async (e: FormEvent) => {
    e.preventDefault(); setError('');
    if (!pickupCoords || !destCoords) { setError('Выберите адреса из подсказок'); return; }
    if (!pickupTime) { setError('Укажите время подачи'); return; }
    try {
      await ordersAPI.createOrder({
        pickup_address: pickup, pickup_latitude: pickupCoords[0], pickup_longitude: pickupCoords[1],
        destination_address: dest, destination_latitude: destCoords[0], destination_longitude: destCoords[1],
        pickup_time: new Date(pickupTime).toISOString(), comment: comment || undefined, price_per_km: pricePerKm,
      });
      setShowCreate(false); setPickup(''); setDest(''); setPickupTime(''); setComment(''); setPricePerKm(50);
      setPickupCoords(null); setDestCoords(null); setRouteGeometry(null); setDistance(null); setDuration(null);
      const { data } = await ordersAPI.getOrders({ per_page: 5 });
      setOrders(data.items);
    } catch { setError('Ошибка создания заказа'); }
  };

  const statusLabel: Record<string, string> = {
    searching: '🔍 Ищет', accepted: '✅ Принят', in_progress: '🚗 В пути', completed: '🏁 Завершён', cancelled: '❌ Отменён',
  };

  if (loading) return <div className="loader"><div className="spinner" /></div>;





  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        
		{/*<div><h1 className="page-title">Дашборд</h1>
		<p className="page-subtitle">Добро пожаловать, {user?.email}</p></div>*/}
		<div>
		<h1 className="page-title">
  {isClient ? 'Мои поездки' : isDriver ? 'Заказы' : 'Панель управления'}
</h1>
<p className="page-subtitle">
  {isClient ? `Здравствуйте, ${user?.email?.split('@')[0]}! Готовы заказать водителя?` :
   isDriver ? `Здравствуйте, ${user?.email?.split('@')[0]}! Доступные заказы ждут вас.` :
   `Администратор: ${user?.email}`}
</p>
</div>


        {isClient && <button className="btn btn-primary" onClick={() => {
  setShowCreate(!showCreate);
  if (!showCreate) setPickupTime(getDefaultTime());
}}>{showCreate ? 'Отмена' : '+ Новый заказ'}</button>}
      </div>

      {showCreate && (
        <div className="card mb-3">
          <h2 style={{ marginBottom: 16 }}>Новый заказ</h2>
          {error && <div className="alert alert-error">{error}</div>}
          <form onSubmit={handleCreateOrder} className="flex flex-col gap-2">
            <div className="grid grid-2">
              <div ref={pickupRef} style={{ position: 'relative' }}>
                <label className="label">🏠 Адрес подачи (где ваша машина)</label>
                <input className="input" value={pickup} onChange={e => onPickupChange(e.target.value)} placeholder="Москва, Тверская, 1" />
                {isSearchingPickup && <span style={{ fontSize: 12, color: '#9ca3af' }}>Поиск...</span>}
                {showPickupSuggestions && pickupSuggestions.length > 0 && (
                  <div style={{ position: 'absolute', zIndex: 1000, background: 'white', border: '1px solid #ddd', borderRadius: 8, width: '100%', maxHeight: 200, overflowY: 'auto' }}>
                    {pickupSuggestions.map((s, i) => (
                      <div key={i} style={{ padding: '8px 12px', cursor: 'pointer', fontSize: 13, borderBottom: '1px solid #eee' }}
                        onClick={() => selectSuggestion(s, setPickup, setPickupCoords, setPickupSuggestions, setShowPickupSuggestions)}>{s.display_name}</div>
                    ))}
                  </div>
                )}
              </div>
              <div ref={destRef} style={{ position: 'relative' }}>
                <label className="label">📍 Куда едем</label>
                <input className="input" value={dest} onChange={e => onDestChange(e.target.value)} placeholder="Москва, Арбат, 25" />
                {isSearchingDest && <span style={{ fontSize: 12, color: '#9ca3af' }}>Поиск...</span>}
                {showDestSuggestions && destSuggestions.length > 0 && (
                  <div style={{ position: 'absolute', zIndex: 1000, background: 'white', border: '1px solid #ddd', borderRadius: 8, width: '100%', maxHeight: 200, overflowY: 'auto' }}>
                    {destSuggestions.map((s, i) => (
                      <div key={i} style={{ padding: '8px 12px', cursor: 'pointer', fontSize: 13, borderBottom: '1px solid #eee' }}
                        onClick={() => selectSuggestion(s, setDest, setDestCoords, setDestSuggestions, setShowDestSuggestions)}>{s.display_name}</div>
                    ))}
                  </div>
                )}
              </div>
            </div>
            <button type="button" className="btn btn-secondary btn-sm" onClick={buildRoute} disabled={!pickupCoords || !destCoords}>🗺 Построить маршрут</button>
            {pickupCoords && destCoords && (
              <div style={{ height: 300, borderRadius: 12, overflow: 'hidden', marginBottom: 8 }}>
                <MapContainer center={pickupCoords} zoom={12} style={{ height: '100%', width: '100%' }}>
                  <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
                  <Marker position={pickupCoords}><Popup>🏠 Подача</Popup></Marker>
                  <Marker position={destCoords}><Popup>📍 Назначение</Popup></Marker>
                  {routeGeometry && <Polyline positions={routeGeometry} color="#f97316" weight={5} />}
                </MapContainer>
              </div>
            )}
            {distance && duration && (
              <div className="alert alert-info">Расстояние: <strong>{distance} км</strong> · Время в пути: <strong>~{duration} мин</strong> · Стоимость: <strong>{(Math.max(100, distance * pricePerKm)).toLocaleString('ru')} ₽</strong></div>
            )}
            <div className="grid grid-3">
              <div><label className="label">💰 Цена за 1 км (₽)</label><input className="input" type="number" min="0" max="500" value={pricePerKm} onChange={e => setPricePerKm(Number(e.target.value))} /></div>
              <div><label className="label">🕐 Время подачи</label><input className="input" type="datetime-local" value={pickupTime} onChange={e => setPickupTime(e.target.value)} required /></div>
              <div><label className="label">💬 Комментарий</label><input className="input" value={comment} onChange={e => setComment(e.target.value)} placeholder="Необязательно" /></div>
            </div>
            <button 
  className="btn btn-primary" 
  type="submit"
  disabled={!pickupCoords || !destCoords || !routeGeometry}
>
  Создать заказ
</button>
          </form>
        </div>
      )}

      <div className="grid grid-2">
        <div>
          <h2 style={{ marginBottom: 12 }}>📋 Мои заказы</h2>
          {orders.length === 0 ? <p style={{ color: '#6b7280' }}>Пока заказов нет</p> : orders.map(o => (
            <div key={o.id} className="card mb-1" style={{ cursor: 'pointer' }} onClick={() => navigate(`/orders/${o.id}`)}>
              <div className="flex items-center justify-between">
                <div>
                  <strong>{o.pickup_address?.slice(0, 30)}</strong> → {o.destination_address?.slice(0, 30)}
                  {o.driver_id && <div style={{ fontSize: 13, color: '#f97316' }}>🚗 {driverNames[o.driver_id] || 'Водитель'}</div>}
                </div>
                <span className={`status-badge status-${o.status}`}>{statusLabel[o.status]}</span>
              </div>
              {o.price && <div style={{ fontWeight: 700, marginTop: 4 }}>{o.price.toLocaleString('ru')} ₽</div>}
            </div>
          ))}
          <button className="btn btn-ghost mt-1" onClick={() => navigate('/orders')}>Все заказы →</button>
        </div>
        {isClient && (
          <div>
            <h2 style={{ marginBottom: 12 }}>⭐ Топ водителей</h2>
            {drivers.map(d => (
              <div key={d.id} className="card mb-1" style={{ cursor: 'pointer' }} onClick={() => navigate(`/drivers/${d.id}`)}>
                <div className="flex items-center justify-between">
                  <div><strong>{d.full_name}</strong><div style={{ fontSize: 14, color: '#6b7280' }}>Стаж: {d.experience_years} лет</div></div>
                  <div className="stars">{'★'.repeat(Math.round(d.rating))}{'☆'.repeat(5 - Math.round(d.rating))} {d.rating}</div>
                </div>
              </div>
            ))}
            <button className="btn btn-ghost mt-1" onClick={() => navigate('/drivers')}>Все водители →</button>
          </div>
        )}
		
{isDriver && (
  <div>
    <h2 style={{ marginBottom: 12 }}>📋 Доступные заказы</h2>
    <AvailableOrders onRespond={loadOrders} />
  </div>
)}
      </div>
    </div>
  );
}