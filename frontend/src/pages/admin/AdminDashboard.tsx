import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { adminAPI } from '../../api/client';
import { Stats } from '../../types';

export default function AdminDashboard() {
  const navigate = useNavigate();  
  const [stats, setStats] = useState<Stats | null>(null);

  const [logs, setLogs] = useState<string[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [userPage, setUserPage] = useState(1);
  const [totalUsers, setTotalUsers] = useState(0);
  const [tab, setTab] = useState<'stats' | 'users' | 'logs'>('stats');
  const [loading, setLoading] = useState(true);


const handleOpenProfile = (u: { role: string; id: string; profile_id?: string }) => {
  if (u.role === 'driver' && u.profile_id) {
    navigate(`/drivers/${u.profile_id}`);
  }
};


  const loadStats = async () => {
    try {
      const { data } = await adminAPI.getStatistics();
      setStats(data);
    } catch { /* ignore */ }
  };

  const loadUsers = async (page: number) => {
    try {
      const { data } = await adminAPI.getUsers({ page, per_page: 20 });
      setUsers(data.items);
      setTotalUsers(data.total);
    } catch { /* ignore */ }
  };

  const loadLogs = async () => {
    try {
      const { data } = await adminAPI.getLogs('INFO', 30);
      setLogs(data.logs || []);
    } catch { /* ignore */ }
  };

  useEffect(() => {
    loadStats();
    setLoading(false);
  }, []);

  useEffect(() => {
    if (tab === 'users') loadUsers(userPage);
    if (tab === 'logs') loadLogs();
  }, [tab, userPage]);

  const handleDownload = async (url: string, filename: string) => {
    try {
      const response = await fetch(url);
      const blob = await response.blob();
      const link = document.createElement('a');
      link.href = URL.createObjectURL(blob);
      link.download = filename;
      link.click();
    } catch { /* ignore */ }
  };

  if (loading) return <div className="loader"><div className="spinner" /></div>;

  return (
    <div>
      <h1 className="page-title">Админ-панель</h1>
      <p className="page-subtitle">Управление платформой MyDriver</p>

      <div className="flex gap-1 mb-2">
        <button className={`btn btn-sm ${tab === 'stats' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setTab('stats')}>📊 Статистика</button>
        <button className={`btn btn-sm ${tab === 'users' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setTab('users')}>👥 Пользователи</button>
        <button className={`btn btn-sm ${tab === 'logs' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setTab('logs')}>📋 Логи</button>
      </div>

      {tab === 'stats' && stats && (
        <div className="grid grid-3 mb-3">
          <div className="card text-center">
            <div style={{ fontSize: 36, fontWeight: 800, color: '#9ca3af' }}>{stats.total_users}</div>
            <div style={{ color: '#6b7280', fontSize: 14 }}>Всего пользователей</div>
            <div style={{ fontSize: 12, color: '#9ca3af' }}>Клиентов: {stats.total_clients} · Водителей: {stats.total_drivers}</div>
          </div>
          <div className="card text-center">
            <div style={{ fontSize: 36, fontWeight: 800, color: '#10b981' }}>{stats.verified_drivers}</div>
            <div style={{ color: '#6b7280', fontSize: 14 }}>Верифицировано водителей</div>
            <div style={{ fontSize: 12, color: '#9ca3af' }}>Всего: {stats.total_drivers}</div>
          </div>
          <div className="card text-center">
            <div style={{ fontSize: 36, fontWeight: 800, color: '#3b82f6' }}>{stats.total_orders}</div>
            <div style={{ color: '#6b7280', fontSize: 14 }}>Заказов</div>
            <div style={{ fontSize: 12, color: '#9ca3af' }}>Завершено: {stats.completed_orders}</div>
          </div>
        </div>
      )}

      {tab === 'users' && (
        <div>
          <div className="table-wrapper">
            <table>
  <thead>
    <tr>
      <th>Email</th>
      <th>Роль</th>
      <th>Статус</th>
      <th>Верификация</th>
      <th>Дата</th>
      <th>Действия</th>
    </tr>
  </thead>
  <tbody>
    {users.map(u => (
      <tr key={u.id}>
<td>

  
<td>
  {u.role === 'driver' && u.profile_id ? (
    <span style={{ cursor: 'pointer', color: '#f97316', textDecoration: 'underline' }} onClick={() => navigate(`/drivers/${u.profile_id}`)}>
      {u.email}
    </span>
  ) : (
    <span style={{ cursor: 'pointer', color: '#3b82f6', textDecoration: 'underline' }} onClick={() => navigate(`/user-profile/${u.id}`)}>
      {u.email}
    </span>
  )}
</td>  
  
  
</td>
        <td>
          <span className={`status-badge ${u.role === 'admin' ? 'status-cancelled' : u.role === 'driver' ? 'status-accepted' : 'status-in_progress'}`}>
            {u.role === 'client' ? '🧑 Клиент' : u.role === 'driver' ? '🚗 Водитель' : '👑 Админ'}
          </span>
        </td>
        <td>{u.is_blocked ? '🚫 Заблокирован' : '✅ Активен'}</td>
        <td>
          {u.role === 'driver' ? (
            (u as { verification_status?: string }).verification_status === 'verified' ? '✅ Верифицирован' :
            (u as { verification_status?: string }).verification_status === 'pending' ? '⏳ На проверке' :
            (u as { verification_status?: string }).verification_status === 'rejected' ? '❌ Отклонён' : '—'
          ) : '—'}
        </td>
        <td style={{ fontSize: 12 }}>{new Date(u.created_at).toLocaleDateString('ru')}</td>
        <td>
          {u.role !== 'admin' && (
            <button
              className={`btn btn-sm ${u.is_blocked ? 'btn-primary' : 'btn-danger'}`}
              onClick={async () => {
                if (u.is_blocked) {
                  await adminAPI.unblockUser(u.id);
                } else {
                  await adminAPI.blockUser(u.id);
                }
                loadUsers(userPage);
              }}
            >
              {u.is_blocked ? 'Разблокировать' : 'Заблокировать'}
            </button>
          )}
        </td>
      </tr>
    ))}
  </tbody>
</table>
          </div>
          {totalUsers > 20 && (
            <div className="flex items-center justify-center gap-1 mt-2">
              <button className="btn btn-secondary btn-sm" disabled={userPage === 1} onClick={() => setUserPage(p => p - 1)}>←</button>
              <span>Стр. {userPage} из {Math.ceil(totalUsers / 20)}</span>
              <button className="btn btn-secondary btn-sm" disabled={userPage >= Math.ceil(totalUsers / 20)} onClick={() => setUserPage(p => p + 1)}>→</button>
            </div>
          )}
        </div>
      )}

      {tab === 'logs' && (
        <div className="card">
          <div style={{ background: '#1a1a2e', color: '#e5e7eb', borderRadius: 'var(--radius-md)', padding: 16, fontFamily: 'monospace', fontSize: 12, maxHeight: 400, overflowY: 'auto', whiteSpace: 'pre-wrap' }}>
            {logs.length === 0 ? 'Нет логов' : logs.map((line, i) => <div key={i}>{line}</div>)}
          </div>
        </div>
      )}
    </div>
  );
}