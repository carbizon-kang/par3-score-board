"""
app.py - Par3 골프 동호회 관리 (메인 Streamlit 앱)
"""

import streamlit as st
import pandas as pd
from datetime import date

from database import init_db
from logic import (
    get_all_members,
    add_member,
    update_member,
    delete_member,
    add_round,
    get_rounds_by_member,
    delete_round,
    get_leaderboard,
)

# ---------------------------------------------------------------------------
# 초기화
# ---------------------------------------------------------------------------
init_db()

st.set_page_config(page_title="Par3 골프 동호회", page_icon="⛳", layout="wide")
st.title("⛳ Par3 골프 동호회 관리")

# ---------------------------------------------------------------------------
# 사이드바 – 페이지 선택
# ---------------------------------------------------------------------------
menu = st.sidebar.radio(
    "메뉴",
    ["🏆 리더보드", "👤 회원 관리", "🏌️ 라운딩 기록 입력", "📋 라운딩 기록 조회"],
)

# ===========================================================================
# 1. 리더보드
# ===========================================================================
if menu == "🏆 리더보드":
    st.header("🏆 리더보드")

    min_rounds = st.number_input(
        "최소 라운딩 횟수 (해당 횟수 이상인 회원만 표시)",
        min_value=1,
        value=2,
        step=1,
    )

    data = get_leaderboard(min_rounds=int(min_rounds))

    if not data:
        st.info(f"최소 {min_rounds}회 이상 라운딩한 회원이 없습니다.")
    else:
        df = pd.DataFrame(data)
        df["표시명"] = df.apply(
            lambda row: f"{row['name']}  ({row['nickname']})" if row["nickname"] else row["name"],
            axis=1,
        )
        df_display = df[["rank", "표시명", "avg", "rounds", "total"]].copy()
        df_display.columns = ["순위", "이름 (닉네임)", "평균 타수", "라운딩 횟수", "총 타수"]
        df_display["순위"] = df_display["순위"].apply(lambda r: f"{r}위")
        st.dataframe(df_display, use_container_width=True, hide_index=True)

        # 1위 강조
        best = data[0]
        display_name = f"{best['name']} ({best['nickname']})" if best["nickname"] else best["name"]
        st.success(f"🥇 현재 1위: **{display_name}** (평균 {best['avg']} 타)")

# ===========================================================================
# 2. 회원 관리
# ===========================================================================
elif menu == "👤 회원 관리":
    st.header("👤 회원 관리")

    # 회원 등록
    st.subheader("회원 등록")
    with st.form("add_member_form", clear_on_submit=True):
        new_name = st.text_input("실명")
        new_nickname = st.text_input("닉네임 (선택)")
        submitted = st.form_submit_button("등록")
        if submitted:
            ok, msg = add_member(new_name, new_nickname)
            if ok:
                st.success(msg)
            else:
                st.error(msg)

    st.divider()

    # 회원 목록 및 수정/삭제
    st.subheader("회원 목록")
    search = st.text_input("회원 검색 (이름 또는 닉네임)", placeholder="검색어를 입력하세요")
    members = get_all_members()
    if search:
        keyword = search.strip().lower()
        members = [m for m in members if keyword in m.name.lower() or keyword in (m.nickname or "").lower()]
    if not members:
        st.info("등록된 회원이 없습니다." if not search else f"'{search}' 검색 결과가 없습니다.")
    else:
        for m in members:
            with st.expander(f"**{m.name}**" + (f"  |  닉네임: {m.nickname}" if m.nickname else "  |  닉네임 없음")):
                col1, col2 = st.columns(2)
                with col1:
                    with st.form(f"edit_form_{m.id}", clear_on_submit=False):
                        edit_name = st.text_input("실명", value=m.name, key=f"name_{m.id}")
                        edit_nick = st.text_input("닉네임", value=m.nickname or "", key=f"nick_{m.id}")
                        if st.form_submit_button("수정"):
                            ok, msg = update_member(m.id, edit_name, edit_nick)
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)
                with col2:
                    st.write("")
                    st.write("")
                    confirm_key = f"confirm_del_{m.id}"
                    if st.session_state.get(confirm_key):
                        st.warning(f"**{m.name}** 회원과 모든 라운딩 기록이 삭제됩니다.")
                        c1, c2 = st.columns(2)
                        if c1.button("확인 삭제", key=f"do_del_{m.id}", type="primary"):
                            ok, msg = delete_member(m.id)
                            st.session_state[confirm_key] = False
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)
                        if c2.button("취소", key=f"cancel_del_{m.id}"):
                            st.session_state[confirm_key] = False
                            st.rerun()
                    else:
                        if st.button("🗑️ 회원 삭제", key=f"del_{m.id}", type="secondary"):
                            st.session_state[confirm_key] = True
                            st.rerun()

# ===========================================================================
# 3. 라운딩 기록 입력
# ===========================================================================
elif menu == "🏌️ 라운딩 기록 입력":
    st.header("🏌️ 라운딩 기록 입력")

    members = get_all_members()
    if not members:
        st.warning("먼저 회원을 등록해주세요.")
    else:
        # 회원 검색 필터
        search_round = st.text_input("회원 검색 (이름 또는 닉네임)", placeholder="검색어를 입력하세요", key="round_search")
        if search_round:
            keyword = search_round.strip().lower()
            filtered = [m for m in members if keyword in m.name.lower() or keyword in (m.nickname or "").lower()]
        else:
            filtered = members

        if not filtered:
            st.warning(f"'{search_round}' 검색 결과가 없습니다.")
            st.stop()

        member_options = {
            f"{m.name}" + (f" ({m.nickname})" if m.nickname else ""): m
            for m in filtered
        }

        # 회원 선택 (폼 밖 → 오른쪽 회원 정보와 연동)
        selected_label = st.selectbox("회원 선택", list(member_options.keys()), key="round_member_select")
        selected_member = member_options[selected_label]

        col_form, col_info = st.columns([3, 2])

        with col_form:
            with st.form("add_round_form", clear_on_submit=True):
                round_date = st.date_input("라운딩 날짜", value=date.today())
                course_name = st.text_input("골프장명 (선택)")
                strokes = st.number_input("타수", min_value=1, max_value=300, value=36, step=1)
                submitted = st.form_submit_button("저장")
                if submitted:
                    ok, msg = add_round(selected_member.id, round_date, int(strokes), course_name)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)

        with col_info:
            st.subheader(f"📊 {selected_label} 기록")
            rounds = get_rounds_by_member(selected_member.id)
            if not rounds:
                st.info("라운딩 기록이 없습니다.")
            else:
                total = sum(r.strokes for r in rounds)
                avg = total / len(rounds)
                st.metric("라운딩 횟수", f"{len(rounds)}회")
                st.metric("평균 타수", f"{avg:.2f}타")
                st.metric("총 타수", f"{total}타")
                st.markdown("**최근 기록**")
                for r in rounds[:5]:
                    course = f" · {r.course_name}" if r.course_name else ""
                    st.markdown(f"- {r.date}{course} · **{r.strokes}타**")

# ===========================================================================
# 4. 라운딩 기록 조회
# ===========================================================================
elif menu == "📋 라운딩 기록 조회":
    st.header("📋 라운딩 기록 조회")

    members = get_all_members()
    if not members:
        st.info("등록된 회원이 없습니다.")
    else:
        search_view = st.text_input("회원 검색 (이름 또는 닉네임)", placeholder="검색어를 입력하세요", key="view_search")
        if search_view:
            keyword = search_view.strip().lower()
            filtered = [m for m in members if keyword in m.name.lower() or keyword in (m.nickname or "").lower()]
        else:
            filtered = members

        if not filtered:
            st.warning(f"'{search_view}' 검색 결과가 없습니다.")
            st.stop()

        member_options = {
            f"{m.name}" + (f" ({m.nickname})" if m.nickname else ""): m.id
            for m in filtered
        }
        selected_label = st.selectbox("회원 선택", list(member_options.keys()), key="view_member_select")
        member_id = member_options[selected_label]

        rounds = get_rounds_by_member(member_id)
        if not rounds:
            st.info(f"{selected_label} 회원의 라운딩 기록이 없습니다.")
        else:
            total = sum(r.strokes for r in rounds)
            avg = total / len(rounds)
            col1, col2, col3 = st.columns(3)
            col1.metric("라운딩 횟수", f"{len(rounds)}회")
            col2.metric("총 타수", f"{total}타")
            col3.metric("평균 타수", f"{avg:.2f}타")

            st.divider()

            for r in rounds:
                col1, col2, col3, col4 = st.columns([2, 3, 2, 1])
                col1.write(str(r.date))
                col2.write(r.course_name if r.course_name else "—")
                col3.write(f"{r.strokes}타")
                if col4.button("삭제", key=f"del_round_{r.id}"):
                    ok, msg = delete_round(r.id)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
