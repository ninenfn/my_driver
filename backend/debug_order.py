import asyncio, json
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.database import get_db, Base
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from datetime import datetime, timezone, timedelta

async def main():
    engine = create_async_engine('sqlite+aiosqlite:///./t.db')
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    TS = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async def ov(): 
        async with TS() as s:
            try: yield s; await s.commit()
            except: await s.rollback()
    app.dependency_overrides[get_db] = ov
    t = ASGITransport(app=app)
    async with AsyncClient(transport=t, base_url='http://x') as c:
        r = await c.post('/api/auth/register', json={'email':'x@x.com','password':'123456','role':'client'})
        h = {'Authorization': f'Bearer {r.json()[\"access_token\"]}'}
        pt = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        r = await c.post('/api/orders', headers=h, json={'pickup_address':'Test','pickup_latitude':55.75,'pickup_longitude':37.62,'destination_address':'Test2','destination_latitude':55.76,'destination_longitude':37.63,'pickup_time':pt})
        print(json.dumps(r.json(), indent=2))
    app.dependency_overrides.clear()
    await engine.dispose()
asyncio.run(main())