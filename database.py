"""
database.py - PostgreSQL 연결 및 테이블 정의
"""

from sqlalchemy import create_engine, Column, Integer, String, Date, text
from sqlalchemy.orm import declarative_base, sessionmaker
import streamlit as st

# ---------------------------------------------------------------------------
# 연결 설정 - secrets 없으면 로컬 SQLite로 대체 (개발/미리보기용)
# ---------------------------------------------------------------------------
try:
    DB_URL = st.secrets["db_url"]
except Exception:
    DB_URL = "sqlite:///par3_golf_local.db"

engine = create_engine(DB_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


# ---------------------------------------------------------------------------
# 테이블 모델
# ---------------------------------------------------------------------------

class Member(Base):
    """회원 테이블"""
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False, unique=True)
    nickname = Column(String(50), nullable=True)  # 닉네임 (선택)


class Round(Base):
    """라운딩 결과 테이블"""
    __tablename__ = "rounds"

    id = Column(Integer, primary_key=True, autoincrement=True)
    member_id = Column(Integer, nullable=False)
    date = Column(Date, nullable=False)
    strokes = Column(Integer, nullable=False)  # 타수
    course_name = Column(String(100), nullable=True)  # 골프장명


# ---------------------------------------------------------------------------
# 유틸리티
# ---------------------------------------------------------------------------

def init_db():
    """테이블이 없으면 생성, 누락된 컬럼은 자동 추가 (SQLite 전용)"""
    Base.metadata.create_all(bind=engine)

    # SQLite 사용 시 누락된 컬럼 자동 추가
    if DB_URL.startswith("sqlite"):
        with engine.connect() as conn:
            # members 테이블 컬럼 확인
            member_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(members)"))}
            if "nickname" not in member_cols:
                conn.execute(text("ALTER TABLE members ADD COLUMN nickname VARCHAR(50)"))
                conn.commit()

            # rounds 테이블 컬럼 확인
            round_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(rounds)"))}
            if "course_name" not in round_cols:
                conn.execute(text("ALTER TABLE rounds ADD COLUMN course_name VARCHAR(100)"))
                conn.commit()


def get_session():
    """DB 세션 반환"""
    return SessionLocal()
