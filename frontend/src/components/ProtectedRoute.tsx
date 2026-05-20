import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../store/auth';

interface Props {
  roles?: string[];
}

export default function ProtectedRoute({ roles }: Props) {
  const { isAuthenticated, user } = useAuth();

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (roles && user && !roles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }

  return <Outlet />;
}