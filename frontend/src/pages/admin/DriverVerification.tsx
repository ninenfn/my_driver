import { useState, useEffect } from 'react';
import { adminAPI } from '../../api/client';
import { DriverProfile, Document } from '../../types';
import apiClient from '../../api/client';

export default function DriverVerification() {
  const [pending, setPending] = useState<DriverProfile[]>([]);
  const [documents, setDocuments] = useState<Record<string, Document[]>>({});
  const [comment, setComment] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const load = async () => {
    try {
      const { data } = await adminAPI.getPendingDrivers();
      setPending(data || []);
    } catch { /* ignore */ } finally { setLoading(false); }
  };

  useEffect(() => { load(); }, []);

  const loadDocuments = async (driverId: string) => {
    try {
      const { data } = await adminAPI.getDriverDocuments(driverId);
      setDocuments(prev => ({ ...prev, [driverId]: data || [] }));
    } catch { /* ignore */ }
  };

const handleDownload = async (documentId: string, fileName: string) => {
  try {
    const token = localStorage.getItem('access_token');
    const response = await fetch(`http://localhost:8000/api/admin/documents/${documentId}/download`, {
      headers: { 'Authorization': `Bearer ${token}` },
    });
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = fileName;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  } catch {
    // ignore
  }
};

  const handleVerify = async (driverId: string) => {
    setError(''); setSuccess('');
    try {
      await adminAPI.verifyDriver(driverId);
      setSuccess('Водитель верифицирован');
      await load();
    } catch (err: unknown) {
      setError('Ошибка');
    }
  };

  const handleReject = async (driverId: string) => {
    if (!comment.trim()) { setError('Укажите причину'); return; }
    setError(''); setSuccess('');
    try {
      await adminAPI.rejectDriver(driverId, comment.trim());
      setSuccess('Водитель отклонён');
      setComment('');
      await load();
    } catch { setError('Ошибка'); }
  };

  if (loading) return <div className="loader"><div className="spinner" /></div>;

  return (
    <div>
      <h1 className="page-title">Верификация водителей</h1>
      <p className="page-subtitle">На проверке: {pending.length}</p>

      {error && <div className="alert alert-error">{error}</div>}
      {success && <div className="alert alert-success">{success}</div>}

      {pending.length === 0 ? (
        <p style={{ textAlign: 'center', color: '#6b7280', padding: 40 }}>Нет водителей на проверке</p>
      ) : (
        pending.map(driver => (
          <div key={driver.id} className="card mb-2">
            <div className="flex items-center justify-between mb-1">
              <div>
                <h3>{driver.full_name}</h3>
                <p style={{ fontSize: 14, color: '#6b7280' }}>Стаж: {driver.experience_years} лет · Телефон: {driver.phone || '-'}</p>
              </div>
            </div>

            <button className="btn btn-ghost btn-sm mb-1" onClick={() => loadDocuments(driver.id)}>
              📄 Документы {documents[driver.id] ? `(${documents[driver.id].length})` : '(загрузить)'}
            </button>

            {documents[driver.id] && documents[driver.id].length > 0 && (
              <div className="flex gap-1 mb-2" style={{ flexWrap: 'wrap' }}>
                {documents[driver.id].map(doc => (
                  <div key={doc.id} style={{ padding: '8px 12px', background: 'var(--color-bg)', borderRadius: 'var(--radius-sm)', fontSize: 13, display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span>{doc.document_type === 'driver_license' ? '📔 Права' : '🛂 Паспорт'}: {doc.file_name}</span>
                   <button className="btn btn-ghost btn-sm" style={{ fontSize: 11, padding: '2px 6px' }}
  onClick={() => handleDownload(doc.id, doc.file_name)}>⬇ Скачать</button>
                  </div>
                ))}
              </div>
            )}

            <div className="flex gap-1 items-end">
              <input className="input" style={{ flex: 1 }} value={comment} onChange={e => setComment(e.target.value)} placeholder="Причина отклонения" />
              <button className="btn btn-danger btn-sm" onClick={() => handleReject(driver.id)}>Отклонить</button>
              <button className="btn btn-primary btn-sm" onClick={() => handleVerify(driver.id)}>✅ Верифицировать</button>
            </div>
          </div>
        ))
      )}
    </div>
  );
}
