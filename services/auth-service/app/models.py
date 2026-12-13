from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Organisation(Base):
    __tablename__ = "organisations"

    id = Column(Integer, primary_key=True, index=True)
    organisation_name = Column(String(100), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Lets us easily access all profiles and users inside an org
    profiles = relationship("Profile", back_populates="organisation")
    users = relationship("User", back_populates="organisation")


class Profile(Base):
    __tablename__ = "profile"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    organisation_id = Column(Integer, ForeignKey("organisations.id"), nullable=False)

    organisation = relationship("Organisation", back_populates="profiles")
    users = relationship("User", back_populates="profile")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Multi-tenancy & profile links
    organisation_id = Column(Integer, ForeignKey("organisations.id"), nullable=False)
    profile_id = Column(Integer, ForeignKey("profile.id"), nullable=False)

    organisation = relationship("Organisation", back_populates="users")
    profile = relationship("Profile", back_populates="users")