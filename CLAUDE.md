# 프로젝트 가이드: Par3 골프 동호회 관리 (Streamlit)

## ⛳ 프로젝트 개요
- **목적**: 동호회 라운딩 기록 저장 및 평균 타수 기반 순위 산정
- **사용자**: 승일님 (관리자 겸 사용자)
- **배포**: GitHub → Streamlit Cloud, DB는 Supabase (PostgreSQL)
- **주요 기능**:
  - 회원 등록/수정/삭제 (실명 + 닉네임)
  - 회원 검색 (이름 또는 닉네임)
  - 라운딩 결과 입력 (회원, 날짜, 골프장명, 타수)
  - 라운딩 기록 조회 및 삭제
  - 리더보드: 평균 타수(총 타수 / 라운딩 횟수) 기반 순위

## 📋 업무 규칙
- **UI**: Streamlit 사용, 한국어로 작성
- **DB**: Supabase PostgreSQL (SQLAlchemy 연결)
  - 로컬 개발 시 secrets.toml 없으면 SQLite 자동 대체
  - Streamlit Cloud 배포 시 secrets에 `db_url` 등록
- **언어**: 주석과 UI 텍스트는 모두 한국어로 작성

## 📁 폴더 구조
- `app.py`: 메인 Streamlit 앱 (UI 전체)
- `database.py`: DB 연결, 테이블 모델 (Member, Round), 자동 마이그레이션
- `logic.py`: 회원/라운딩 CRUD 및 리더보드 계산 로직
- `requirements.txt`: 패키지 목록 (streamlit, sqlalchemy, psycopg2-binary, pandas)
- `.streamlit/secrets.toml`: DB URL 저장 (Git 제외)
- `.gitignore`: secrets.toml 등 제외 설정

## 🗄️ DB 테이블
### members
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | INTEGER PK | 자동증가 |
| name | VARCHAR(50) | 실명 (unique) |
| nickname | VARCHAR(50) | 닉네임 (선택) |

### rounds
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | INTEGER PK | 자동증가 |
| member_id | INTEGER | 회원 FK |
| date | DATE | 라운딩 날짜 |
| strokes | INTEGER | 타수 |
| course_name | VARCHAR(100) | 골프장명 (선택) |

## 🔗 Supabase 연결 방법
1. Supabase 대시보드 상단 **Connect** 버튼 클릭
2. **URI** 탭에서 PostgreSQL URL 복사
3. `.streamlit/secrets.toml`에 입력:
   ```toml
   db_url = "postgresql://postgres:비밀번호@db.xxxx.supabase.co:5432/postgres"
   ```
4. Streamlit Cloud 배포 시 **App settings → Secrets**에 동일하게 입력
