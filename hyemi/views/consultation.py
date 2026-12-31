"""오늘의 학습 상담. 현재는 외부 요청 없이 예시 답변만 표시한다."""
import re

import streamlit as st


EXAMPLES = {
    "U01": (
        "기능 요구는 무엇을 해야 하는지, 품질 조건은 얼마나 잘해야 하는지를 정해요.",
        "‘학습표 생성’은 기능이에요. 날짜별 과제가 만들어졌는지 확인해요. "
        "‘2초 안에 표시’는 성능 조건이에요. 버튼을 누른 뒤 표가 뜰 때까지 시간을 재요.",
        "‘성적표를 내려받는다’와 ‘100명이 동시에 내려받아도 3초 안에 끝난다’를 구분하고 각각의 확인 방법을 써 보세요.",
    ),
    "U02": (
        "JOIN은 서로 다른 표의 행을 연결하고 GROUP BY는 같은 기준의 행을 묶어요.",
        "고객 한 명의 주문이 2천 원, 3천 원이면 주문 표와 연결한 뒤 고객이 두 번 보여요. "
        "고객 ID로 묶고 SUM을 쓰면 한 행에 5천 원이 나와요.",
        "고객 A의 주문은 1천 원과 4천 원, B는 2천 원이에요. JOIN 직후의 행 수와 고객별 합계를 구해 보세요.",
    ),
    "U03": (
        "프로그램은 저장된 실행 파일이고, 프로세스는 그 프로그램이 실행 중인 인스턴스예요.",
        "같은 파이썬 파일을 터미널 두 곳에서 동시에 실행하면 파일은 하나여도 실행 중인 파이썬 프로세스는 두 개예요.",
        "한 터미널에서 실행을 중지하면 남은 프로세스와 원본 파일은 각각 어떻게 될까요?",
    ),
    "U04": (
        "인증은 누구인지 확인하고, 권한 검사는 그 사람이 요청한 작업을 해도 되는지 확인해요.",
        "학습자가 로그인해도 서버는 관리자 기록을 보여주기 전에 관리자 권한을 별도로 확인해야 해요.",
        "공부 시간에 음수를 입력한 상황과 일반 사용자가 관리자 기록을 요청한 상황에는 각각 어떤 검사가 필요할까요?",
    ),
}


def get_answer(*, unit_id, unit_name, goal, minutes, question):
    """팀 API가 준비되면 이 함수에서 요청하고 답변 문자열을 반환한다."""
    concept, example, exercise = EXAMPLES.get(unit_id, (unit_name, goal, "오늘의 목표를 자신의 말로 설명해 보세요."))
    if any(word in question for word in ("문제", "퀴즈", "연습")):
        return f"**연습 문제**\n\n{exercise}\n\n힌트 · {concept}"
    if re.search(r"시간|계획|순서|[0-9]+\s*분", question):
        if minutes < 3:
            return f"{minutes}분 동안 이 문장을 읽고 핵심 단어를 짚어 보세요.\n\n{concept}"
        intro = max(1, minutes // 4)
        return (f"**{minutes}분 공부 순서**\n\n"
                f"1. 개념 확인({intro}분) · {concept}\n"
                f"2. 직접 풀기({minutes - 2 * intro}분) · {exercise}\n"
                f"3. 목표 점검({intro}분) · {goal}")
    return f"**핵심 개념**\n\n{concept}\n\n**예시**\n\n{example}"


def show_consultation(task):
    context = dict(unit_id=task["_unit_id"], unit_name=task["단원"],
                   goal=task["학습 목표"], minutes=task["시간(분)"])
    key = f"tutor_{task['_date']}_{task['_unit_id']}_{task['시간(분)']}"
    state = st.session_state.setdefault(key, {"messages": [], "pending": None})

    with st.expander("AI에게 질문하기 · 예시 모드"):
        st.caption(f"{context['unit_name']} · {context['minutes']}분")
        st.info("Gemini 연결 전입니다. 질문의 키워드에 따라 준비된 개념·연습 문제·시간 배분 예시를 보여줘요. 외부로 전송하지 않아요.")
        for role, message in state["messages"]:
            with st.chat_message(role):
                if role == "user":
                    st.text(message)
                else:
                    st.markdown(message)

        if state["pending"] is not None:
            st.warning("답변을 불러오지 못했어요. 학습표와 질문은 그대로 남아 있어요.")
            st.text(state["pending"])
            retry, cancel = st.columns(2)
            if cancel.button("질문 취소", key=key + "_cancel"):
                state["pending"] = None
                st.rerun()
            if not retry.button("다시 시도", key=key + "_retry"):
                return
            question = state["pending"]
        else:
            with st.container(horizontal=True):
                quick = [q for q in ("개념 설명", "연습 문제", "시간 배분")
                         if st.button(q, key=key + q)]
            typed = st.chat_input("오늘의 단원에 대해 질문해 보세요", key=key + "_input")
            question = (typed or (quick[0] if quick else "")).strip()
            if not question:
                return

        try:
            with st.spinner("답변을 준비하고 있어요…"):
                answer = get_answer(**context, question=question)
                if not isinstance(answer, str) or not answer.strip():
                    raise ValueError("빈 답변")
        except Exception:
            # 연동 실패 시 상담 영역만 재시도하고 질문이나 인증 정보를 출력 로그에 남기지 않는다.
            state["pending"] = question
            st.rerun()
        state["messages"].extend([("user", question), ("assistant", answer)])
        state["pending"] = None
        st.rerun()
