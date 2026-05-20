import { Outlet, Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../store/auth';
import { useEffect, useState } from 'react';
import { notificationsAPI } from '../api/client';

export default function Layout() {
  const { user, isAuthenticated, isAdmin, isClient, isDriver, logout } = useAuth();
  const navigate = useNavigate();
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    if (isAuthenticated) {
      notificationsAPI.getUnreadCount().then(({ data }) => setUnreadCount(data.count)).catch(() => {});
      const interval = setInterval(() => {
        notificationsAPI.getUnreadCount().then(({ data }) => setUnreadCount(data.count)).catch(() => {});
      }, 30000);
      return () => clearInterval(interval);
    }
  }, [isAuthenticated]);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <>
      <header className="header">
        <Link to="/" className="header-logo">
          🚗 MyDriver
        </Link>
        <nav className="header-nav">
          {!isAuthenticated ? (
            <>
              <Link to="/login">Войти</Link>
              <Link to="/register" className="btn btn-primary btn-sm">Регистрация</Link>
            </>
          ) : (
            <>
              {isClient && (
                <>
                  <Link to="/dashboard">Главная</Link>
                  <Link to="/drivers">Водители</Link>
                  <Link to="/orders">Заказы</Link>
                </>
              )}
              {isDriver && (
                <>
                  <Link to="/dashboard">Заказы</Link>
                  <Link to="/orders">История</Link>
                </>
              )}
              {isAdmin && (
                <>
                  <Link to="/admin">Админ-панель</Link>
                  <Link to="/admin/verification">Верификация</Link>
				  <Link to="/drivers">Водители</Link>
                </>
              )}
              <Link to="/reviews">Отзывы</Link>
				{!isDriver && <Link to="/payments">Платежи</Link>}
              <Link to="/notifications" style={{ position: 'relative' }}>
                🔔
                {unreadCount > 0 && <span className="badge">{unreadCount}</span>}
              </Link>
              <Link to="/profile">👤 {user?.email?.split('@')[0]}</Link>
              <button onClick={handleLogout}>Выйти</button>
            </>
          )}
        </nav>
      </header>
      <main className="container">
        <Outlet />
      </main>
    </>
  );
}