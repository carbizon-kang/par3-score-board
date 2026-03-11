"""
logic.py - 평균 타수 및 등수 계산 로직
"""

from sqlalchemy import func
from database import get_session, Member, Round


# ---------------------------------------------------------------------------
# 회원 관련
# ---------------------------------------------------------------------------

def get_all_members():
    """모든 회원 목록 반환 (id, name)"""
    session = get_session()
    try:
        return session.query(Member).order_by(Member.name).all()
    finally:
        session.close()


def add_member(name: str, nickname: str = "") -> tuple[bool, str]:
    """
    회원 추가
    반환: (성공여부, 메시지)
    """
    name = name.strip()
    nickname = nickname.strip() or None
    if not name:
        return False, "이름을 입력해주세요."

    session = get_session()
    try:
        exists = session.query(Member).filter(Member.name == name).first()
        if exists:
            return False, f"'{name}' 회원이 이미 존재합니다."
        session.add(Member(name=name, nickname=nickname))
        session.commit()
        return True, f"'{name}' 회원이 등록되었습니다."
    except Exception as e:
        session.rollback()
        return False, f"오류 발생: {e}"
    finally:
        session.close()


def update_member(member_id: int, name: str, nickname: str) -> tuple[bool, str]:
    """회원 이름/닉네임 수정"""
    name = name.strip()
    nickname = nickname.strip() or None
    if not name:
        return False, "이름을 입력해주세요."

    session = get_session()
    try:
        member = session.query(Member).filter(Member.id == member_id).first()
        if not member:
            return False, "회원을 찾을 수 없습니다."
        # 다른 회원과 이름 중복 체크
        dup = session.query(Member).filter(Member.name == name, Member.id != member_id).first()
        if dup:
            return False, f"'{name}' 이름은 이미 사용 중입니다."
        member.name = name
        member.nickname = nickname
        session.commit()
        return True, f"'{name}' 회원 정보가 수정되었습니다."
    except Exception as e:
        session.rollback()
        return False, f"오류 발생: {e}"
    finally:
        session.close()


def delete_member(member_id: int) -> tuple[bool, str]:
    """회원 삭제 (관련 라운딩 기록도 함께 삭제)"""
    session = get_session()
    try:
        member = session.query(Member).filter(Member.id == member_id).first()
        if not member:
            return False, "회원을 찾을 수 없습니다."
        # 관련 라운딩 삭제
        session.query(Round).filter(Round.member_id == member_id).delete()
        session.delete(member)
        session.commit()
        return True, f"'{member.name}' 회원과 관련 기록이 삭제되었습니다."
    except Exception as e:
        session.rollback()
        return False, f"오류 발생: {e}"
    finally:
        session.close()


# ---------------------------------------------------------------------------
# 라운딩 관련
# ---------------------------------------------------------------------------

def add_round(member_id: int, date, strokes: int, course_name: str = "") -> tuple[bool, str]:
    """
    라운딩 결과 추가
    반환: (성공여부, 메시지)
    """
    if strokes <= 0:
        return False, "타수는 1 이상이어야 합니다."

    session = get_session()
    try:
        session.add(Round(
            member_id=member_id,
            date=date,
            strokes=strokes,
            course_name=course_name.strip() or None,
        ))
        session.commit()
        return True, "라운딩 기록이 저장되었습니다."
    except Exception as e:
        session.rollback()
        return False, f"오류 발생: {e}"
    finally:
        session.close()


def get_rounds_by_member(member_id: int):
    """특정 회원의 라운딩 기록 반환 (최신순)"""
    session = get_session()
    try:
        return (
            session.query(Round)
            .filter(Round.member_id == member_id)
            .order_by(Round.date.desc())
            .all()
        )
    finally:
        session.close()


def delete_round(round_id: int) -> tuple[bool, str]:
    """라운딩 기록 삭제"""
    session = get_session()
    try:
        r = session.query(Round).filter(Round.id == round_id).first()
        if not r:
            return False, "기록을 찾을 수 없습니다."
        session.delete(r)
        session.commit()
        return True, "기록이 삭제되었습니다."
    except Exception as e:
        session.rollback()
        return False, f"오류 발생: {e}"
    finally:
        session.close()


# ---------------------------------------------------------------------------
# 리더보드
# ---------------------------------------------------------------------------

def get_leaderboard(min_rounds: int = 2) -> list[dict]:
    """
    평균 타수 기준 리더보드 반환
    - min_rounds 이상 라운딩한 회원만 포함
    - 평균 타수 오름차순 정렬
    반환: [{"rank": 1, "name": "...", "avg": 36.5, "rounds": 4, "total": 146}, ...]
    """
    session = get_session()
    try:
        rows = (
            session.query(
                Member.name,
                Member.nickname,
                func.count(Round.id).label("rounds"),
                func.sum(Round.strokes).label("total"),
            )
            .join(Round, Member.id == Round.member_id)
            .group_by(Member.id, Member.name, Member.nickname)
            .having(func.count(Round.id) >= min_rounds)
            .order_by(func.avg(Round.strokes))
            .all()
        )

        leaderboard = []
        for rank, row in enumerate(rows, start=1):
            avg = row.total / row.rounds
            leaderboard.append(
                {
                    "rank": rank,
                    "name": row.name,
                    "nickname": row.nickname or "",
                    "avg": round(avg, 2),
                    "rounds": row.rounds,
                    "total": row.total,
                }
            )
        return leaderboard
    finally:
        session.close()
