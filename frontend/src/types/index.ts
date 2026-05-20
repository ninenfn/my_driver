export interface User {
  id: string;
  email: string;
  role: 'client' | 'driver' | 'admin';
  is_active: boolean;
  is_blocked: boolean;
  last_login_at: string | null;
  created_at: string;
}

export interface ClientProfile {
  id: string;
  user_id: string;
  full_name: string;
  phone: string | null;
  car_brand: string | null;
  car_model: string | null;
  car_year: number | null;
  car_number: string | null;
  car_color: string | null;
}

export interface DriverProfile {
  id: string;
  user_id: string;
  full_name: string;
  phone: string | null;
  experience_years: number;
  about_me: string | null;
  rating: number;
  total_rides: number;
  total_reviews: number;
  is_available: boolean;
  verification_status: 'pending' | 'verified' | 'rejected';
  verification_comment: string | null;
  verified_at: string | null;
  current_latitude: number | null;
  current_longitude: number | null;
}

export interface DriverPublic {
  id: string;
  full_name: string;
  experience_years: number;
  about_me: string | null;
  rating: number;
  total_rides: number;
  total_reviews: number;
  is_available: boolean;
}

export type OrderStatus = 'pending' | 'searching' | 'accepted' | 'in_progress' | 'completed' | 'cancelled';

export interface Order {
  id: string;
  client_id: string;
  driver_id: string | null;
  status: OrderStatus;
  pickup_address: string;
  pickup_latitude: number;
  pickup_longitude: number;
  destination_address: string;
  destination_latitude: number;
  destination_longitude: number;
  pickup_time: string;
  estimated_distance_km: number | null;
  estimated_duration_min: number | null;
  price: number | null;
  comment: string | null;
  cancellation_reason: string | null;
  accepted_at: string | null;
  started_at: string | null;
  completed_at: string | null;
  cancelled_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface OrderCreate {
  pickup_address: string;
  pickup_latitude: number;
  pickup_longitude: number;
  destination_address: string;
  destination_latitude: number;
  destination_longitude: number;
  pickup_time: string;
  comment?: string;
  driver_id?: string;
}

export interface Review {
  id: string;
  order_id: string;
  reviewer_id: string;
  target_user_id: string;
  rating: number;
  comment: string | null;
  created_at: string;
  updated_at: string;
}

export interface RatingStats {
  average_rating: number;
  total_reviews: number;
  rating_distribution: Record<string, number>;
}

export interface Message {
  id: string;
  order_id: string;
  sender_id: string;
  text: string;
  is_read: boolean;
  read_at: string | null;
  sent_at: string;
}

export interface Notification {
  id: string;
  user_id: string;
  type: string;
  title: string;
  body: string;
  is_read: boolean;
  read_at: string | null;
  related_order_id: string | null;
  created_at: string;
}

export interface Payment {
  id: string;
  order_id: string;
  amount: number;
  status: 'pending' | 'paid' | 'refunded' | 'failed';
  payment_method: 'card' | 'cash';
  transaction_id: string | null;
  paid_at: string | null;
  created_at: string;
}

export interface Document {
  id: string;
  driver_id: string;
  document_type: 'driver_license' | 'passport';
  file_name: string;
  file_size: number;
  is_valid: boolean;
  uploaded_at: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
  pages: number;
}

export interface Stats {
  total_users: number;
  total_clients: number;
  total_drivers: number;
  total_orders: number;
  completed_orders: number;
  total_revenue: number;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface Stats {
  total_users: number;
  total_clients: number;
  total_drivers: number;
  verified_drivers: number;
  total_orders: number;
  completed_orders: number;
  total_revenue: number;
}