from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, Numeric
from sqlalchemy.sql import func
from .database import Base


class Project(Base):
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    redmine_id = Column(Integer, unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    expected_hours = Column(Numeric(10, 2), nullable=True, comment="Требуемое количество часов за месяц")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Project(redmine_id={self.redmine_id}, name={self.name})>"
