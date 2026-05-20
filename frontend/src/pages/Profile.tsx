import { useState, useEffect, FormEvent } from 'react';
import { useAuth } from '../store/auth';
import { profileAPI, authAPI } from '../api/client';
import { ClientProfile, DriverProfile, Document } from '../types';
import apiClient from '../api/client';

export default function Profile() {
  const { user, isClient, isDriver } = useAuth();
  const isAdmin = user?.role === 'admin';
  const [clientProfile, setClientProfile] = useState<ClientProfile | null>(null);
  const [driverProfile, setDriverProfile] = useState<DriverProfile | null>(null);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState<Record<string, string>>({});
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Смена пароля
  const [oldPw, setOldPw] = useState('');
  const [newPw, setNewPw] = useState('');
  const [pwError, setPwError] = useState('');
  const [pwSuccess, setPwSuccess] = useState('');

useEffect(() => {
  const load = async () => {
  if (isClient) {
    try {
      const { data } = await profileAPI.getClientProfile();
      setClientProfile(data);
      setForm({ full_name: data.full_name || "", phone: data.phone || "", car_brand: data.car_brand || "", car_model: data.car_model || "", car_number: data.car_number || "" });
    } catch {
      setClientProfile(null);
      setEditing(true);
    }
  }
  if (isDriver) {
    try {
      const { data } = await profileAPI.getDriverProfile();
      setDriverProfile(data);
      setForm({ full_name: data.full_name || "", phone: data.phone || "", experience_years: String(data.experience_years || 0), about_me: data.about_me || "" });
    } catch {
      setDriverProfile(null);
      setEditing(true);
    }
    try {
      const { data: docs } = await profileAPI.getDocuments();
      setDocuments(docs || []);
    } catch {
      // ignore
    }
  }
  setLoading(false);
};
  load();
}, [isClient, isDriver]);

const handleSave = async (e: FormEvent) => {
  e.preventDefault();
  setError('');
  setSuccess('');
  try {
    const payload: Record<string, string> = {};
    payload.full_name = form.full_name;
    payload.phone = form.phone || "";
    if (isClient) {
      payload.car_brand = form.car_brand || "";
      payload.car_model = form.car_model || "";
      payload.car_number = form.car_number || "";
    }

    console.log("PAYLOAD:", JSON.stringify(payload));

    if (isClient) {
      if (clientProfile) {
        const res = await profileAPI.updateClientProfile(payload);
        console.log("UPDATE RESPONSE:", res.data);
      } else {
        const res = await profileAPI.createClientProfile(payload);
        console.log("CREATE RESPONSE:", res.data);
      }
      const { data } = await profileAPI.getClientProfile();
      console.log("GET AFTER SAVE:", data);
      setClientProfile(data);
      setForm({
        full_name: data.full_name || "",
        phone: data.phone || "",
        car_brand: data.car_brand || "",
        car_model: data.car_model || "",
        car_number: data.car_number || "",
      });
    }
	if (isDriver) {
  if (driverProfile) {
    const res = await profileAPI.updateDriverProfile(payload);
    console.log("UPDATE DRIVER:", res.data);
  } else {
    const res = await profileAPI.createDriverProfile(payload);
    console.log("CREATE DRIVER:", res.data);
  }
  const { data } = await profileAPI.getDriverProfile();
  console.log("GET DRIVER AFTER SAVE:", data);
  setDriverProfile(data);
  setForm({
    full_name: data.full_name || "",
    phone: data.phone || "",
    experience_years: String(data.experience_years || 0),
    about_me: data.about_me || "",
  });
}
    
    setSuccess('Профиль сохранён');
    setEditing(false);
  } catch (err) {
    console.error("SAVE ERROR:", err);
    setError('Ошибка сохранения');
  }
};

  const handleChangePassword = async (e: FormEvent) => {
    e.preventDefault();
    setPwError('');
    setPwSuccess('');
    try {
      await authAPI.changePassword(oldPw, newPw);
      setPwSuccess('Пароль изменён');
      setOldPw('');
      setNewPw('');
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || 'Ошибка';
      setPwError(msg);
    }
  };

const handleUploadDocument = async (e: React.ChangeEvent<HTMLInputElement>, docType: string) => {
  const file = e.target.files?.[0];
  if (!file) return;
  const fd = new FormData();
  fd.append('file', file);
  try {
    await apiClient.post(`/api/profile/driver/documents?document_type=${docType}`, fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    const { data } = await profileAPI.getDocuments();
    setDocuments(data || []);
  } catch {
    // ignore
  }
};

  if (loading) return <div className="loader"><div className="spinner" /></div>;

  return (
    <div>
      <h1 className="page-title">Профиль</h1>
      <p style={{ color: '#6b7280', marginBottom: 16 }}>{user?.email} ({user?.role})</p>

      {error && <div className="alert alert-error">{error}</div>}
      {success && <div className="alert alert-success">{success}</div>}

      <div className="grid grid-2">
        <div className="card">
          <div className="flex items-center justify-between mb-2">
            <h2>
  {isAdmin && 'Панель администратора'}
  {isClient && 'Профиль клиента'}
  {isDriver && 'Профиль водителя'}
</h2>
            <button className="btn btn-secondary btn-sm" onClick={() => setEditing(!editing)}>
              {editing ? 'Отмена' : '✏️'}
            </button>
          </div>

          {editing ? (
            <form onSubmit={handleSave} className="flex flex-col gap-1">
              <div>
                <label className="label">Имя</label>
                <input className="input" value={form.full_name || ''} onChange={e => setForm({ ...form, full_name: e.target.value })} required />
              </div>
              <div>
                <label className="label">Телефон</label>
                <input className="input" value={form.phone || ''} onChange={e => setForm({ ...form, phone: e.target.value })} />
              </div>
              {isClient && (
                <>
                  <div><label className="label">Марка авто</label><input className="input" value={form.car_brand || ''} onChange={e => setForm({ ...form, car_brand: e.target.value })} /></div>
                  <div><label className="label">Модель</label><input className="input" value={form.car_model || ''} onChange={e => setForm({ ...form, car_model: e.target.value })} /></div>
                  <div><label className="label">Госномер</label><input className="input" value={form.car_number || ''} onChange={e => setForm({ ...form, car_number: e.target.value })} /></div>
                </>
              )}
              {isDriver && (
                <>
                  <div><label className="label">Стаж (лет)</label><input className="input" type="number" value={form.experience_years || ''} onChange={e => setForm({ ...form, experience_years: e.target.value })} /></div>
                  <div><label className="label">О себе</label><textarea className="input" value={form.about_me || ''} onChange={e => setForm({ ...form, about_me: e.target.value })} /></div>
                </>
              )}
              <button className="btn btn-primary mt-1" type="submit">Сохранить</button>
            </form>
          ) : (
            <div className="flex flex-col gap-1">
              {isClient && clientProfile && (
                <>
                  <p><strong>Имя:</strong> {clientProfile.full_name}</p>
                  <p><strong>Телефон:</strong> {clientProfile.phone || '-'}</p>
                  <p><strong>Авто:</strong> {[clientProfile.car_brand, clientProfile.car_model].filter(Boolean).join(' ') || '-'}</p>
                  <p><strong>Госномер:</strong> {clientProfile.car_number || '-'}</p>
                </>
              )}
              {isClient && !clientProfile && <p style={{ color: '#6b7280' }}>Профиль не заполнен. Нажмите ✏️ чтобы создать.</p>}
              {isDriver && driverProfile && (
                <>
                  <p><strong>Имя:</strong> {driverProfile.full_name}</p>
                  <p><strong>Телефон:</strong> {driverProfile.phone || '-'}</p>
                  <p><strong>Стаж:</strong> {driverProfile.experience_years} лет</p>
                  <p><strong>Рейтинг:</strong> {driverProfile.rating} / 5</p>
                  <p><strong>Поездок:</strong> {driverProfile.total_rides}</p>
                  <p><strong>Статус:</strong> {driverProfile.verification_status === 'verified' ? '✅ Верифицирован' : driverProfile.verification_status === 'pending' ? '⏳ На проверке' : '❌ Отклонён'}</p>
                  {driverProfile.about_me && <p>{driverProfile.about_me}</p>}
                </>
              )}
            </div>
          )}
        </div>

        <div className="flex flex-col gap-2">
       {isDriver && (
  <div className="card">
    <h2 className="mb-1">📄 Документы</h2>
    {documents.length === 0 ? (
      <p style={{ color: '#6b7280', fontSize: 14 }}>Нет загруженных документов</p>
    ) : (
documents.map(d => (
  <div key={d.id} className="flex items-center justify-between" style={{ fontSize: 14, padding: '4px 0' }}>
    <span>{d.document_type === 'driver_license' ? '📔 Права' : '🛂 Паспорт'} — {d.file_name}</span>
    <div className="flex items-center gap-1">
      <span style={{ color: '#9ca3af', fontSize: 12 }}>{new Date(d.uploaded_at).toLocaleDateString('ru')}</span>
      <button
        className="btn btn-ghost btn-sm"
        style={{ color: '#ef4444', fontSize: 12, padding: '2px 6px' }}
        onClick={async () => {
          await profileAPI.deleteDocument(d.id);
          const { data } = await profileAPI.getDocuments();
          setDocuments(data || []);
        }}
      >
        ✕
      </button>
    </div>
  </div>
))
    )}
		
	
    <div className="flex gap-1 mt-1">
      <label className="btn btn-secondary btn-sm" style={{ cursor: 'pointer' }}>
        Загрузить права
        <input type="file" hidden accept=".pdf,.jpg,.jpeg,.png" onChange={(e) => handleUploadDocument(e, 'driver_license')} />
      </label>
      <label className="btn btn-secondary btn-sm" style={{ cursor: 'pointer' }}>
        Загрузить паспорт
        <input type="file" hidden accept=".pdf,.jpg,.jpeg,.png" onChange={(e) => handleUploadDocument(e, 'passport')} />
      </label>
    </div>
  </div>
)}






          <div className="card">
            <h2 className="mb-1">🔒 Сменить пароль</h2>
            {pwError && <div className="alert alert-error">{pwError}</div>}
            {pwSuccess && <div className="alert alert-success">{pwSuccess}</div>}
            <form onSubmit={handleChangePassword} className="flex flex-col gap-1">
              <input className="input" type="password" value={oldPw} onChange={e => setOldPw(e.target.value)} placeholder="Старый пароль" required />
              <input className="input" type="password" value={newPw} onChange={e => setNewPw(e.target.value)} placeholder="Новый пароль (мин. 6)" required minLength={6} />
              <button className="btn btn-primary btn-sm" type="submit">Сменить</button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}