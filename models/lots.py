from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey
from database.connection import Base
import datetime

class Lot(Base):
    __tablename__ = "lots"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    price = Column(Float, nullable=False)
    category = Column(String(50))
    seller_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    
    # НОВЫЕ ПОЛЯ для отслеживания продаж
    is_sold = Column(Integer, default=0)  # 0 - не продан, 1 - продан
    buyer_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Кто купил
    sold_at = Column(DateTime, nullable=True)  # Когда продали

class Order(Base):
    """Модель заказа (покупки)"""
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    lot_id = Column(Integer, ForeignKey("lots.id"), nullable=False)
    buyer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    seller_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    price = Column(Float, nullable=False)  # Цена на момент покупки
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    status = Column(String(20), default="completed")  # completed, cancelled