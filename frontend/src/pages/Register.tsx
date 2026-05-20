import { useState, FormEvent, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../store/auth';

export default function Register() {
  const { register, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('client');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

	useEffect(() => {
	  if (isAuthenticated) {
		navigate('/dashboard', { replace: true });
	  }
	}, [isAuthenticated, navigate]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await register(email, password, role);
      navigate('/dashboard');
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || 'Ошибка регистрации';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 440, margin: '40px auto' }}>
      <h1 className="page-title" style={{ textAlign: 'center' }}>Регистрация</h1>
      <p className="page-subtitle" style={{ textAlign: 'center' }}>Создайте аккаунт в MyDriver</p>

      {error && <div className="alert alert-error">{error}</div>}

      <form onSubmit={handleSubmit} className="flex flex-col gap-2">
        <div>
          <label className="label">Я хочу</label>
			<div style={{ display: 'flex', justifyContent: 'center', gap: 16, marginBottom: 16 }}>
			  <button type="button" className={`btn btn-lg ${role === 'client' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setRole('client')} style={{ flex: 1 }}>
				🧑 Нанять водителя
			  </button>
			  <button type="button" className={`btn btn-lg ${role === 'driver' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setRole('driver')} style={{ flex: 1 }}>
				🚗 Работать водителем
			  </button>
			</div>
        </div>
        <div>
          <label className="label">Email</label>
          <input className="input" type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="email@example.com" required />
        </div>
        <div>
          <label className="label">Пароль (мин. 6 символов)</label>
          <input className="input" type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="••••••" required minLength={6} />
        </div>
        <button className="btn btn-primary w-full" type="submit" disabled={loading}>
          {loading ? 'Регистрация...' : 'Зарегистрироваться'}
        </button>
      </form>

      <p className="text-center mt-2" style={{ fontSize: 14 }}>
        Уже есть аккаунт? <Link to="/login">Войти</Link>
      </p>
    </div>
  );
}