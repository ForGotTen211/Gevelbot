import enum
from sqlalchemy import Column, String, Text, BigInteger, Enum as SqlEnum
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class UserRole(enum.Enum):
    USER = "user"
    ADMIN = "admin"
    SUPERADMIN = "superadmin"


class BotSetting(Base):
    __tablename__ = 'bot_settings'

    key = Column(String, primary_key=True)
    value = Column(Text, nullable=True)


class Service(Base):
    __tablename__ = 'services'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    price = Column(String, nullable=False)


class User(Base):
    __tablename__ = 'users'

    tg_id = Column(BigInteger, primary_key=True)
    username = Column(String, unique=True, index=True, nullable=True)
    role = Column(SqlEnum(UserRole), default=UserRole.USER)
