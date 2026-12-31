#자격증 추천 화면
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

# 추천 데이터 CSV 파일 경로
CSV_PATH = Path(__file__).resolve().parents[1] / "data" / "recommendations.csv"


# 자격증 추천 화면
def show_recommendation():
    st.header("자격증 추천")

# CSV 데이터 불러오기
    df = pd.read_csv(CSV_PATH, dtype=str)

# 희망 직무 선택
    job = st.selectbox(
        "어떤 직무를 준비하고 있나요?",
        df["job_name"].dropna().unique().tolist(),
        index=None,
        placeholder="희망 직무를 선택해 주세요.",
    )

# 직무를 선택하지 않았다면 추천 결과 숨기기
    if job is None:
        return

# 선택한 직무에 해당하는 데이터 추출
    matches = df[df["job_name"] == job]

# 추천 카드 표시
    for row in matches.itertuples():
        with st.card(f"{row.cert_name} · {row.exam_type}"):
            st.write(row.reason)

            # Q-Net 응시자격 확인 버튼
            st.link_button(
                "Q-Net 응시자격 자가진단",
                "https://q-net.or.kr/myp015.do?id=myp01501&outLink=true",
            )

# 시험 일정 화면 호출
            show_exam_schedule(row)


# 시험 일정 화면
def show_exam_schedule(row):
    cert_code = row.cert_code

# 오늘 날짜
    today = date.today()

# 더미 시험 일정 (추후 API 연동)
    start = today + timedelta(days=21)
    end = today + timedelta(days=28)

    st.subheader("필기 시험 일정")

    st.info("화면 테스트용 예시입니다. 실제 접수·시험 일정은 Q-Net에서 확인해 주세요.")

# 접수 기간 및 시험 기간 표시
    st.write(f"접수 기간 · {today + timedelta(days=7)} ~ {today + timedelta(days=10)}")
    st.write(f"시험 기간 · {start} ~ {end}")

# 임시 목표일 설정
    temporary = st.checkbox(
        "응시일 미정 · 임시 목표일로 설정",
        key=f"temp_{cert_code}"
    )

# 응시일 또는 임시 목표일 선택
    label = "임시 목표일" if temporary else "응시일 (예시)"

    selected = st.date_input(
        label,
        value=None,
        min_value=today + timedelta(days=1) if temporary else start,
        max_value=None if temporary else end,
        key=f"date_{cert_code}_{temporary}",
    )

# 선택 결과 표시
    if selected:
        st.success(f"{label} · {selected}")
        st.caption(
            f"학습 마지막 날은 {selected - timedelta(days=1)}입니다."
        )

    st.button(
        "학습 계획 만들기",
        type="primary",
        key=f"start_{cert_code}",
        disabled=selected is None,
        on_click=open_learning,
        args=(row, selected, temporary),
    )


def open_learning(row, selected, temporary):
    st.session_state["plan"] = {
        "cert_code": row.cert_code,
        "cert_name": row.cert_name,
        "exam_type": row.exam_type,
        "target_date": selected,
        "temporary": temporary,
    }
    st.session_state["active_tab"] = "나의 학습"
