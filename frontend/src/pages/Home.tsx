import { Link } from 'react-router-dom';
import { useAuth } from '../store/auth';

export default function Home() {
  const { isAuthenticated } = useAuth();

  return (
    <div style={{ textAlign: 'center', paddingTop: 60 }}>
      <h1 style={{ fontSize: 48, fontWeight: 900, marginBottom: 16 }}>
        <span style={{ background: 'linear-gradient(135deg, #f97316, #fb923c)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
          MyDriver
        </span>
      </h1>
      <p style={{ fontSize: 20, color: '#6b7280', maxWidth: 500, margin: '0 auto 32px' }}>
        Найдите личного водителя для своего автомобиля. Быстро, надёжно, безопасно.
      </p>

      <div style={{ display: 'flex', justifyContent: 'center', gap: 16, marginBottom: 64 }}>
        {!isAuthenticated ? (
          <>
            <Link to="/register" className="btn btn-primary btn-lg">Начать</Link>
            <Link to="/login" className="btn btn-secondary btn-lg">Войти</Link>
          </>
        ) : (
          <Link to="/dashboard" className="btn btn-primary btn-lg">В личный кабинет</Link>
        )}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 24, maxWidth: 900, margin: '0 auto' }}>
        <div className="card" style={{ textAlign: 'center' }}>
          <div style={{ fontSize: 48, marginBottom: 12 }}>🚗</div>
          <h3>Ваш автомобиль</h3>
          <p style={{ color: '#6b7280', fontSize: 14 }}>Водитель приедет к вам и сядет за руль вашей машины</p>
        </div>
        <div className="card" style={{ textAlign: 'center' }}>
          <div style={{ fontSize: 48, marginBottom: 12 }}>✅</div>
          <h3>Проверенные водители</h3>
          <p style={{ color: '#6b7280', fontSize: 14 }}>Все водители проходят верификацию документов</p>
        </div>
        <div className="card" style={{ textAlign: 'center' }}>
          <div style={{ fontSize: 48, marginBottom: 12 }}>⭐</div>
          <h3>Рейтинг и отзывы</h3>
          <p style={{ color: '#6b7280', fontSize: 14 }}>Выбирайте лучших по рейтингу и отзывам</p>
        </div>
      </div>
    </div>
  );
}