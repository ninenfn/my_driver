import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './store/auth';
import Layout from './components/Layout';
import ProtectedRoute from './components/ProtectedRoute';
import Home from './pages/Home';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import Drivers from './pages/Drivers';
import DriverDetail from './pages/DriverDetail';
import Orders from './pages/Orders';
import OrderDetail from './pages/OrderDetail';
import Reviews from './pages/Reviews';
import Payments from './pages/Payments';
import Notifications from './pages/Notifications';
import Profile from './pages/Profile';
import AdminDashboard from './pages/admin/AdminDashboard';
import DriverVerification from './pages/admin/DriverVerification';
import UserProfile from './pages/UserProfile';

function App() {
  const { loading } = useAuth();

  if (loading) {
    return (
      <div className="loader" style={{ minHeight: '100vh' }}>
        <div className="spinner" />
      </div>
    );
  }

  return (
    <Routes>
      <Route element={<Layout />}>
        {/* Публичные */}
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        {/* Клиент + Водитель */}
        <Route element={<ProtectedRoute roles={['client', 'driver', 'admin']} />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/drivers" element={<Drivers />} />
          <Route path="/drivers/:id" element={<DriverDetail />} />
          <Route path="/orders" element={<Orders />} />
          <Route path="/orders/:id" element={<OrderDetail />} />
          <Route path="/reviews" element={<Reviews />} />
          <Route path="/payments" element={<Payments />} />
          <Route path="/notifications" element={<Notifications />} />
          <Route path="/profile" element={<Profile />} />
		  <Route path="/drivers/by-user/:userId" element={<DriverDetail />} />
		  <Route path="/driver-profile/:userId" element={<DriverDetail />} />
		  <Route path="/user-profile/:userId" element={<UserProfile />} />
        </Route>

        {/* Админ */}
        <Route element={<ProtectedRoute roles={['admin']} />}>
          <Route path="/admin" element={<AdminDashboard />} />
          <Route path="/admin/verification" element={<DriverVerification />} />
		  <Route path="/driver-profile/:userId" element={<DriverDetail />} />
		  <Route path="/drivers" element={<Drivers />} />
          <Route path="/drivers/:id" element={<DriverDetail />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}

export default App;