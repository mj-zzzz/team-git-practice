import streamlit as st

from views.learning import show_learning
from views.recommendation import show_recommendation


# 페이지 설정
st.set_page_config(
    page_title="CertiMate",
    page_icon="🎓",
    layout="wide"
)

# 메인 제목
st.title("🎓 CertiMate")
st.subheader("AI 자격증 학습 도우미")

st.write(
    "희망 직무에 맞는 자격증을 추천받고 "
    "나만의 학습 계획을 만들어 보세요."
)

st.divider()

# 탭 생성 및 선택 상태 관리
tab1, tab2 = st.tabs(
    ["자격증 추천", "나의 학습"],
    key="active_tab",
    on_change="rerun",
)

# 자격증 추천 화면
with tab1:
    show_recommendation()

# 나의 학습 화면
with tab2:
    show_learning()