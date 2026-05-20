import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import async_session, engine
from app.models.user import User, UserRole
from app.models.profile import ClientProfile, DriverProfile, VerificationStatus
from app.models.order import Order, OrderStatus
from app.models.review import Review
from app.utils.security import get_password_hash
from datetime import datetime, timezone, timedelta
import uuid
import random


CLIENTS = [
    {"email": "ivan@test.com", "password": "client123", "name": "Иван Петров", "phone": "+79161234567", "car": "Toyota Camry", "number": "А123БВ777"},
    {"email": "olga@test.com", "password": "client123", "name": "Ольга Смирнова", "phone": "+79161234568", "car": "BMW X5", "number": "В456ГД777"},
    {"email": "sergey@test.com", "password": "client123", "name": "Сергей Иванов", "phone": "+79161234569", "car": "Audi A6", "number": "Е789ЖЗ777"},
    {"email": "anna@test.com", "password": "client123", "name": "Анна Кузнецова", "phone": "+79161234570", "car": "Kia Rio", "number": "И012КЛ777"},
    {"email": "dmitry@test.com", "password": "client123", "name": "Дмитрий Попов", "phone": "+79161234571", "car": "Honda CR-V", "number": "М345НО777"},
    {"email": "elena@test.com", "password": "client123", "name": "Елена Соколова", "phone": "+79161234572", "car": "Mazda CX-5", "number": "П678РС777"},
    {"email": "alexey@test.com", "password": "client123", "name": "Алексей Волков", "phone": "+79161234573", "car": "Volkswagen Polo", "number": "Т901УФ777"},
    {"email": "maria@test.com", "password": "client123", "name": "Мария Морозова", "phone": "+79161234574", "car": "Nissan Qashqai", "number": "Х234ЦЧ777"},
    {"email": "pavel@test.com", "password": "client123", "name": "Павел Лебедев", "phone": "+79161234575", "car": "Skoda Octavia", "number": "Ш567ЩЭ777"},
    {"email": "tatiana@test.com", "password": "client123", "name": "Татьяна Новикова", "phone": "+79161234576", "car": "Renault Logan", "number": "Ю890ЯА777"},
]

DRIVERS = [
    {"email": "driver1@test.com", "password": "driver123", "name": "Александр Водителев", "phone": "+79261234567", "experience": 5, "about": "Опытный водитель, знаю город отлично", "lat": 55.7558, "lng": 37.6173},
    {"email": "driver2@test.com", "password": "driver123", "name": "Михаил Рулёв", "phone": "+79261234568", "experience": 3, "about": "Аккуратный водитель, без вредных привычек", "lat": 55.7512, "lng": 37.6200},
    {"email": "driver3@test.com", "password": "driver123", "name": "Андрей Быстров", "phone": "+79261234569", "experience": 8, "about": "Профессиональный водитель, работал в такси", "lat": 55.7600, "lng": 37.6100},
    {"email": "driver4@test.com", "password": "driver123", "name": "Виктор Надёжный", "phone": "+79261234570", "experience": 12, "about": "Водитель с большим стажем, бывший дальнобойщик", "lat": 55.7450, "lng": 37.6300},
    {"email": "driver5@test.com", "password": "driver123", "name": "Николай Спокойный", "phone": "+79261234571", "experience": 2, "about": "Молодой но ответственный водитель", "lat": 55.7580, "lng": 37.6250},
    {"email": "driver6@test.com", "password": "driver123", "name": "Артём Комфортный", "phone": "+79261234572", "experience": 6, "about": "Комфортабельная езда, помощь с багажом", "lat": 55.7530, "lng": 37.6150},
    {"email": "driver7@test.com", "password": "driver123", "name": "Денис Пунктуальный", "phone": "+79261234573", "experience": 4, "about": "Всегда приезжаю вовремя", "lat": 55.7610, "lng": 37.6220},
    {"email": "driver8@test.com", "password": "driver123", "name": "Роман Вежливый", "phone": "+79261234574", "experience": 7, "about": "Вежливый и общительный водитель", "lat": 55.7490, "lng": 37.6180},
    {"email": "driver9@test.com", "password": "driver123", "name": "Егор Шустрый", "phone": "+79261234575", "experience": 3, "about": "Знаю короткие пути объезда пробок", "lat": 55.7560, "lng": 37.6120},
    {"email": "driver10@test.com", "password": "driver123", "name": "Игорь Опытный", "phone": "+79261234576", "experience": 15, "about": "Водитель-инструктор, идеальное вождение", "lat": 55.7540, "lng": 37.6190},
]


async def seed():
    async with async_session() as db:
        # ===== Админ =====
        admin = User(
            email="admin@mydriver.com",
            password_hash=get_password_hash("admin123"),
            role=UserRole.ADMIN,
        )
        db.add(admin)
        print("Админ создан: admin@mydriver.com / admin123")

        # ===== Клиенты =====
        client_users = []
        for c in CLIENTS:
            user = User(
                email=c["email"],
                password_hash=get_password_hash(c["password"]),
                role=UserRole.CLIENT,
            )
            db.add(user)
            await db.flush()
            
            profile = ClientProfile(
                user_id=user.id,
                full_name=c["name"],
                phone=c["phone"],
                car_brand=c["car"],
                car_number=c["number"],
            )
            db.add(profile)
            client_users.append(user)
            print(f"Клиент: {c['email']} / {c['password']} — {c['name']}")

        # ===== Водители =====
        driver_users = []
        for d in DRIVERS:
            user = User(
                email=d["email"],
                password_hash=get_password_hash(d["password"]),
                role=UserRole.DRIVER,
            )
            db.add(user)
            await db.flush()
            
            profile = DriverProfile(
                user_id=user.id,
                full_name=d["name"],
                phone=d["phone"],
                experience_years=d["experience"],
                about_me=d["about"],
                verification_status=VerificationStatus.VERIFIED,
                is_available=True,
                rating=round(random.uniform(4.0, 5.0), 1),
                total_rides=random.randint(10, 200),
                total_reviews=random.randint(5, 150),
                current_latitude=d["lat"],
                current_longitude=d["lng"],
            )
            db.add(profile)
            driver_users.append(user)
            print(f"Водитель: {d['email']} / {d['password']} — {d['name']}")

        await db.flush()

        # Получаем driver_profiles для назначения на заказы
        from sqlalchemy import select
        result = await db.execute(select(DriverProfile))
        driver_profiles = result.scalars().all()

        # ===== Заказы =====
        orders_data = [
            {
                "client_idx": 0,
                "driver_idx": 0,
                "status": OrderStatus.COMPLETED,
                "pickup": "Москва, Красная площадь, 1",
                "dest": "Москва, Арбат, 25",
                "lat1": 55.7539, "lng1": 37.6208,
                "lat2": 55.7512, "lng2": 37.6000,
                "hours_ago": 48,
            },
            {
                "client_idx": 1,
                "driver_idx": 1,
                "status": OrderStatus.COMPLETED,
                "pickup": "Москва, Тверская, 15",
                "dest": "Москва, Ленинский проспект, 123",
                "lat1": 55.7640, "lng1": 37.6050,
                "lat2": 55.6900, "lng2": 37.5500,
                "hours_ago": 24,
            },
            {
                "client_idx": 2,
                "driver_idx": 2,
                "status": OrderStatus.IN_PROGRESS,
                "pickup": "Москва, Кутузовский проспект, 45",
                "dest": "Москва, Шереметьево, терминал D",
                "lat1": 55.7400, "lng1": 37.5300,
                "lat2": 55.9726, "lng2": 37.4146,
                "hours_ago": 1,
            },
            {
                "client_idx": 3,
                "driver_idx": 3,
                "status": OrderStatus.ACCEPTED,
                "pickup": "Москва, Новый Арбат, 10",
                "dest": "Москва, Рублёвка, 100",
                "lat1": 55.7520, "lng1": 37.5900,
                "lat2": 55.7500, "lng2": 37.3300,
                "hours_ago": 0,
            },
            {
                "client_idx": 4,
                "driver_idx": None,
                "status": OrderStatus.SEARCHING,
                "pickup": "Москва, Павелецкая площадь, 3",
                "dest": "Москва, Домодедово, терминал 1",
                "lat1": 55.7300, "lng1": 37.6400,
                "lat2": 55.4100, "lng2": 37.9000,
                "hours_ago": 0,
            },
        ]

        for od in orders_data:
            pickup_time = datetime.now(timezone.utc) - timedelta(hours=od["hours_ago"])
            
            order = Order(
                client_id=client_users[od["client_idx"]].id,
                driver_id=driver_profiles[od["driver_idx"]].user_id if od["driver_idx"] is not None else None,
                status=od["status"],
                pickup_address=od["pickup"],
                pickup_latitude=od["lat1"],
                pickup_longitude=od["lng1"],
                destination_address=od["dest"],
                destination_latitude=od["lat2"],
                destination_longitude=od["lng2"],
                pickup_time=pickup_time,
                estimated_distance_km=round(random.uniform(5, 50), 1),
                estimated_duration_min=random.randint(15, 90),
                price=round(random.uniform(500, 5000), 0),
                created_at=pickup_time - timedelta(hours=1),
            )
            db.add(order)
            await db.flush()
            
            status_text = {
                OrderStatus.SEARCHING: "🔍 Ищет водителя",
                OrderStatus.ACCEPTED: "✅ Принят",
                OrderStatus.IN_PROGRESS: "🚗 В пути",
                OrderStatus.COMPLETED: "🏁 Завершён",
            }.get(od["status"], "")
            
            print(f"📋 Заказ: {od['pickup']} → {od['dest']} [{status_text}]")

        # ===== Пара отзывов для завершённых заказов =====
        result = await db.execute(
            select(Order).where(Order.status == OrderStatus.COMPLETED)
        )
        completed_orders = result.scalars().all()
        
        for order in completed_orders:
            # Отзыв клиента о водителе
            review = Review(
                order_id=order.id,
                reviewer_id=order.client_id,
                target_user_id=order.driver_id,
                rating=random.randint(4, 5),
                comment=random.choice([
                    "Отличный водитель!", "Всё понравилось", "Рекомендую",
                    "Приехал вовремя, аккуратная езда", "Профессионал своего дела",
                ]),
            )
            db.add(review)
            
            # Отзыв водителя о клиенте
            review2 = Review(
                order_id=order.id,
                reviewer_id=order.driver_id,
                target_user_id=order.client_id,
                rating=random.randint(4, 5),
                comment=random.choice([
                    "Приятный клиент", "Всё отлично", "Хороший пассажир",
                ]),
            )
            db.add(review2)
            print(f"⭐ Отзывы для заказа {order.id}")

        await db.commit()
        print("\nБаза данных успешно заполнена!")
        print("=" * 50)
        print("Админ: admin@mydriver.com / admin123")
        print("Клиенты: client123")
        print("Водители: driver123")
        print("=" * 50)


async def main():
    await seed()


if __name__ == "__main__":
    asyncio.run(main())