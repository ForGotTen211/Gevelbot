from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.config import config
from app.database.models import Base, BotSetting, Service, User, UserRole

if not config:
    raise RuntimeError("Config not loaded")

engine = create_async_engine(config.database_url, echo=False)
async_session = async_sessionmaker(
    engine, expire_on_commit=False, class_=AsyncSession)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as session:
        # 1. Initialize settings defaults
        defaults = config.defaults.model_dump()
        for key, value in defaults.items():
            result = await session.get(BotSetting, key)
            if not result:
                await session.merge(BotSetting(key=key, value=str(value)))

        # 2. Ensure Superadmin exists in DB
        if config.superadmin_id:
            sa = await session.get(User, config.superadmin_id)
            if not sa:
                session.add(User(
                    tg_id=config.superadmin_id,
                    username="superadmin",
                    role=UserRole.SUPERADMIN
                ))
            else:
                # If user exists but isn't superadmin, upgrade them
                if sa.role != UserRole.SUPERADMIN:
                    sa.role = UserRole.SUPERADMIN

        await session.commit()


async def register_user(tg_id: int, username: str):
    async with async_session() as session:
        if username:
            username = username.lower().replace("@", "")

        user = await session.get(User, tg_id)
        if not user:
            # Important: Don't overwrite role if user is superadmin from config
            role = UserRole.SUPERADMIN if tg_id == config.superadmin_id else UserRole.USER
            session.add(User(tg_id=tg_id, username=username, role=role))
        else:
            user.username = username
            if tg_id == config.superadmin_id:
                user.role = UserRole.SUPERADMIN
        await session.commit()


async def get_user_role(tg_id: int) -> UserRole:
    # Config-based superadmin always has priority
    if tg_id == config.superadmin_id:
        return UserRole.SUPERADMIN

    async with async_session() as session:
        user = await session.get(User, tg_id)
        return user.role if user else UserRole.USER


async def set_user_role_by_username(username: str, role: UserRole) -> bool:
    username = username.lower().replace("@", "")
    async with async_session() as session:
        result = await session.execute(select(User).where(User.username == username))
        user = result.scalar_one_or_none()
        if user:
            user.role = role
            await session.commit()
            return True
        return False


async def get_all_users() -> list[int]:
    async with async_session() as session:
        result = await session.execute(select(User.tg_id))
        return list(result.scalars().all())

# Re-exporting previous functions for compatibility


async def get_setting(key: str) -> str:
    async with async_session() as session:
        setting = await session.get(BotSetting, key)
        return setting.value if setting else ""


async def update_setting(key: str, value: str):
    async with async_session() as session:
        await session.merge(BotSetting(key=key, value=str(value)))
        await session.commit()


async def get_services():
    async with async_session() as session:
        result = await session.execute(select(Service))
        return result.scalars().all()


async def add_service(name: str, price: str, description: str):
    async with async_session() as session:
        session.add(Service(name=name, price=price, description=description))
        await session.commit()


async def delete_service(service_id: int):
    async with async_session() as session:
        service = await session.get(Service, service_id)
        if service:
            await session.delete(service)
            await session.commit()
