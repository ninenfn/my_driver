import math
from typing import Optional


def calculate_distance_km(
    lat1: float, lon1: float, lat2: float, lon2: float
) -> float:
    """Вычисление расстояния между двумя точками по формуле Хаверсинуса."""
    R = 6371  # Радиус Земли в км
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


def estimate_duration_min(distance_km: float, avg_speed_kmh: float = 40.0) -> int:
    """Оценка времени поездки на основе расстояния и средней скорости."""
    return max(1, int((distance_km / avg_speed_kmh) * 60))


def calculate_price(distance_km: float) -> float:
    """Расчёт стоимости поездки."""
    from app.config import settings
    return max(settings.MIN_ORDER_PRICE, round(distance_km * settings.PRICE_PER_KM, 2))