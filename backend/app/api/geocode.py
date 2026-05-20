from fastapi import APIRouter, Query

router = APIRouter(prefix="/api", tags=["Геокодинг"])

MOCK_ADDRESSES = [
    {"display_name": "Москва, Красная площадь", "lat": 55.7539, "lon": 37.6208},
    {"display_name": "Москва, Тверская улица, 1", "lat": 55.7640, "lon": 37.6050},
    {"display_name": "Москва, Арбат, 25", "lat": 55.7512, "lon": 37.6000},
    {"display_name": "Москва, Ленинский проспект, 123", "lat": 55.6900, "lon": 37.5500},
    {"display_name": "Москва, Кутузовский проспект, 45", "lat": 55.7400, "lon": 37.5300},
    {"display_name": "Москва, ВДНХ", "lat": 55.8262, "lon": 37.6377},
    {"display_name": "Москва, Шереметьево, терминал B", "lat": 55.9726, "lon": 37.4146},
    {"display_name": "Москва, Домодедово, терминал 1", "lat": 55.4100, "lon": 37.9000},
    {"display_name": "Москва, Внуково, терминал A", "lat": 55.5965, "lon": 37.2676},
    {"display_name": "Москва, Павелецкий вокзал", "lat": 55.7300, "lon": 37.6400},
    {"display_name": "Москва, Киевский вокзал", "lat": 55.7430, "lon": 37.5670},
    {"display_name": "Москва, МГУ", "lat": 55.7039, "lon": 37.5300},
    {"display_name": "Москва, Сити", "lat": 55.7495, "lon": 37.5410},
    {"display_name": "Санкт-Петербург, Невский проспект, 1", "lat": 59.9375, "lon": 30.3086},
    {"display_name": "Санкт-Петербург, Пулково, терминал 1", "lat": 59.8003, "lon": 30.2625},
    {"display_name": "Казань, Кремль", "lat": 55.7961, "lon": 49.1064},
    {"display_name": "Сочи, Центр", "lat": 43.5855, "lon": 39.7231},
    {"display_name": "Екатеринбург, Площадь 1905 года", "lat": 56.8380, "lon": 60.5975},
    {"display_name": "Новосибирск, Красный проспект", "lat": 55.0300, "lon": 82.9200},
    {"display_name": "Владивосток, Центр", "lat": 43.1155, "lon": 131.8855},
    {"display_name": "Калининград, Центр", "lat": 54.7104, "lon": 20.4522},
    {"display_name": "Краснодар, Красная улица", "lat": 45.0355, "lon": 38.9750},
    {"display_name": "Нижний Новгород, Кремль", "lat": 56.3287, "lon": 44.0020},
    {"display_name": "Самара, Набережная", "lat": 53.1959, "lon": 50.1002},
]


@router.get("/geocode/suggest")
async def suggest(address: str = Query(..., min_length=2)):
    q = address.lower()
    results = [a for a in MOCK_ADDRESSES if q in a["display_name"].lower()][:5]
    return results


@router.get("/geocode/search")
async def search(address: str = Query(..., min_length=3)):
    q = address.lower()
    for a in MOCK_ADDRESSES:
        if q in a["display_name"].lower():
            return {"found": True, "lat": a["lat"], "lon": a["lon"], "display_name": a["display_name"]}
    return {"found": False}



@router.get("/geocode/route")
async def route(lat1: float, lon1: float, lat2: float, lon2: float):
    """Маршрут через OSRM (реальные дороги)."""
    import httpx
    url = f"https://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}"
    params = {"overview": "full", "geometries": "geojson", "steps": "false"}
    
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(url, params=params, headers={"User-Agent": "MyDriver/1.0"})
            if response.status_code != 200:
                raise Exception(f"OSRM returned {response.status_code}")
            data = response.json()
    except Exception:
        # Fallback: прямой маршрут
        from math import radians, cos, sin, sqrt, atan2
        R = 6371
        dlat = radians(lat2 - lat1)
        dlon = radians(lon2 - lon1)
        a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))
        dist = round(R * c, 2)
        dur = max(1, int(dist / 60 * 60))
        return {
            "found": True,
            "distance_km": dist,
            "duration_min": dur,
            "geometry": {"type": "LineString", "coordinates": [[lon1, lat1], [lon2, lat2]]},
        }
    
    if data.get("code") != "Ok":
        return {"found": False}
    
    route_data = data["routes"][0]
    return {
        "found": True,
        "distance_km": round(route_data["distance"] / 1000, 2),
        "duration_min": round(route_data["duration"] / 60),
        "geometry": route_data["geometry"],
    }