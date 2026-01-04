"""Application DB Models"""
# coding: utf-8
from sqlalchemy import (
    CHAR,CheckConstraint, Column, Integer, Text, text
)

from models.common import Base

class Users(Base):    # pylint:disable=too-few-public-methods
    """User model"""
    __tablename__ = 'users'
    __table_args__ = (
        CheckConstraint("active in ('Y', 'N')"),
        CheckConstraint("admin in ('Y', 'N')"),
    )

    id = Column(Integer, primary_key=True)
    userid = Column(Text, nullable=False, unique=True)
    passwd = Column(Text, nullable=False, server_default=text("''"))
    surname = Column(Text, nullable=False)
    forename = Column(Text, nullable=False)
    telno = Column(Text, nullable=False)
    addr1 = Column(Text)
    addr2 = Column(Text)
    city = Column(Text)
    state = Column(Text)
    postcode = Column(Text)
    active = Column(CHAR(1), nullable=False, server_default=text("'Y'"))
    admin = Column(CHAR(1), nullable=False, server_default=text("'N'"))
