from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st
from views.consultation import show_consultation

from services.adjustment import propose_adjustment

UNITS_PATH = Path(__file__).resolve().parents[1] / "data" / "learning_units.csv"


def show_learning():
    st.header("나의 학습")
    plan = st.session_state.get("plan")

    if not plan:
        st.info("자격증 추천 탭에서 날짜를 선택하고 ‘학습 계획 만들기’를 눌러 주세요.")
        return

    label = "임시 목표일" if plan["temporary"] else "응시일 (예시)"
    target = plan["target_date"]
    with st.card(f"{plan['cert_name']} · {plan['exam_type']}"):
        st.write(f"{label} · {target}")
        st.write(f"학습 마지막 날 · {target - timedelta(days=1)}")

    st.subheader("하루 공부 시간")
    st.caption("공부하기 어려운 날은 0분으로 설정하세요. 시험 당일은 제외해요.")
    left, right = st.columns(2)
    with left:
        weekday = st.number_input(
            "평일 하루 (분)", min_value=0, max_value=1440, value=60, step=10
        )
    with right:
        weekend = st.number_input(
            "주말 하루 (분)", min_value=0, max_value=1440, value=120, step=10
        )

    today = date.today()
    # 입력값이나 목표일이 달라지면 이전 결과를 숨긴다.
    inputs = (today, target, plan["cert_code"], plan["temporary"], weekday, weekend)
    if st.session_state.get("schedule_inputs") != inputs:
        st.session_state.pop("schedule_inputs", None)
        st.session_state.pop("review_preview", None)

    if st.button("학습표 생성", type="primary"):
        st.session_state["schedule_inputs"] = inputs

    if st.session_state.get("schedule_inputs") != inputs:
        return

    if target <= today:
        st.warning("자격증 추천 탭에서 내일 이후의 날짜를 다시 선택해 주세요.")
        return
    try:
        units = pd.read_csv(UNITS_PATH).sort_values("sort_order").to_dict("records")
        if not units:
            st.warning("learning_units.csv에 학습 단원을 추가해 주세요.")
            return
        rows = build_preview(today, target, weekday, weekend, units)
    except (OSError, ValueError, KeyError):
        st.error("data/learning_units.csv의 경로와 열 이름을 확인해 주세요.")
        return

    if not rows:
        st.warning("목표일 전까지 공부할 수 있는 날이 없어요. 시간이나 목표일을 바꿔 주세요.")
        return

    result = show_today(today, plan, rows)
    rows = show_adjustment(rows, today, inputs, result)

    total = sum(row["시간(분)"] for row in rows)
    hours, minutes = divmod(total, 60)
    st.subheader("학습표 미리보기")
    st.write(f"공부하는 날 {len(rows)}일 · 총 {hours}시간 {minutes}분")
    st.caption("기본표는 단원 순서대로 배정해요. 복습 변경안을 적용하면 이 표에 반영돼요.")
    table = pd.DataFrame(rows).drop(columns=["_date", "_unit_id"])
    st.dataframe(table, hide_index=True, alt="날짜별 공부 시간과 학습 단원, 목표")
    assigned = {row["_unit_id"] for row in rows}
    remaining = [unit for unit in units if unit["unit_id"] not in assigned]
    if remaining:
        st.warning("미배정 단원 · " + ", ".join(unit["unit_name"] for unit in remaining))


def show_today(today, plan, rows):
    """오늘 배정된 단원만 기록하고, 쉬는 날에는 다음 일정만 안내한다."""
    st.subheader("오늘의 학습 목표")
    task = next((row for row in rows if row["_date"] == today), None)
    if task is None:
        upcoming = rows[0]
        st.info(f"오늘은 쉬는 날이에요. 다음 학습은 {upcoming['날짜']} · {upcoming['단원']}입니다.")
        return

    with st.card(task["단원"]):
        st.caption(f"{task['날짜']} · {task['구분']} · {task['시간(분)']}분")
        st.write(task["학습 목표"])

    show_consultation(task)

    # 하루에 한 단원만 배정하므로 같은 자격증의 같은 날 기록은 한 번만 저장한다.
    records = st.session_state.setdefault("study_results", {})
    day_key = (plan["cert_code"], today.isoformat())
    saved = records.get(day_key)
    if saved and saved["unit_id"] != task["_unit_id"]:
        st.warning("오늘 다른 단원의 기록이 있어요. 저장하면 기존 기록을 교체합니다.")
        saved = None

    st.subheader("학습 결과")
    st.caption("기록은 현재 브라우저 세션에서만 유지돼요. 다시 저장하면 오늘 기록이 수정돼요.")
    prefix = f"{plan['cert_code']}_{today}_{task['_unit_id']}"
    amounts = ["완료", "일부 완료", "미완료"]
    levels = ["설명하기 어려움", "적용하기 어려움", "혼자 가능"]
    amount = st.radio(
        "오늘 계획한 분량을 얼마나 마쳤나요?",
        amounts, horizontal=True, key=f"amount_{prefix}",
        index=amounts.index(saved["completion"]) if saved else None,
    )
    level = None
    if amount == "완료":
        prior = saved.get("understanding") if saved else None
        level = st.radio(
            "오늘 배운 내용을 혼자 적용할 수 있나요?",
            levels, horizontal=True, key=f"level_{prefix}",
            index=levels.index(prior) if prior else None,
        )
    elif amount:
        st.caption("분량을 마치지 못한 날은 이해도를 선택하지 않아도 돼요.")

    ready = amount is not None and (amount != "완료" or level is not None)
    if st.button("오늘 기록 수정" if saved else "학습 결과 저장",
                 disabled=not ready, key=f"save_{prefix}"):
        st.session_state.pop("review_preview", None)
        records[day_key] = {
            "unit_id": task["_unit_id"],
            "unit_name": task["단원"],
            "completion": amount,
            "understanding": level,
        }
        st.rerun()

    if saved:
        summary = saved["completion"]
        if saved["understanding"]:
            summary += " · " + saved["understanding"]
        st.success(f"오늘 저장한 결과 · {summary}")
        if (amount, level) != (saved["completion"], saved["understanding"]):
            st.caption("변경한 선택은 ‘오늘 기록 수정’을 눌러야 저장돼요.")
            st.session_state.pop("review_preview", None)
            return None
        return saved
    return None


def task_label(row):
    return f"{row['단원']} · {row['구분']}"


def show_adjustment(base, today, inputs, result):
    # 같은 조건에서 적용한 결과만 재사용한다. 미리보기는 항상 기본표에서 계산한다.
    applied = st.session_state.setdefault("applied_reviews", {})
    previous = applied.get(inputs)
    current = previous["rows"] if previous else base
    if not result:
        return current

    st.subheader("복습 조정")
    proposal = propose_adjustment(base, today, result)
    kind = proposal["kind"]
    if proposal["unplaced"]:
        st.warning("다음 학습일이 없어 배정하지 못했어요. " + task_label(proposal["unplaced"]))
        return current

    if previous:
        st.caption("현재 적용한 과제 · " + previous["kind"] + " / 일정에서 빠진 과제 · "
                   + task_label(previous["dropped"]))
    if previous and previous["kind"] == kind:
        st.success("이미 반영된 학습표예요. 같은 날에는 한 번만 배정해요.")
        return current
    if not kind and not previous:
        st.info("혼자 적용할 수 있어 기존 학습표를 유지해요.")
        return current

    if kind:
        st.write(f"다음 학습일에 ‘{kind}’을 제안해요. 하루 공부 시간은 그대로예요.")
    else:
        st.write("혼자 적용할 수 있어 이전에 추가한 과제를 빼고 기본 학습표로 돌아갈 수 있어요.")

    # 다른 계획이나 수정 전 기록의 미리보기를 잘못 적용하지 않도록 구분한다.
    token = (inputs, result["unit_id"], result["completion"], result["understanding"],
             previous["kind"] if previous else None)
    if st.button("변경안 확인"):
        st.session_state["review_preview"] = token
    if st.session_state.get("review_preview") != token:
        return current

    changes = []
    for old, new in zip(current, proposal["rows"]):
        if old != new:
            changes.append({"날짜": old["날짜"], "시간(분)": old["시간(분)"],
                            "변경 전": task_label(old), "변경 후": task_label(new)})
    st.dataframe(changes, hide_index=True, alt="적용 시 달라지는 학습일별 과제 비교")
    if not previous:
        st.warning("적용하면 이번 일정에서 빠지는 과제 · " + task_label(proposal["dropped"]))
    elif kind:
        st.info("기존 추가 과제를 교체해요. 더 밀려나는 과제는 없어요.")
    else:
        st.info("다시 배정되는 과제 · " + task_label(previous["dropped"]))

    yes, no = st.columns(2)
    if yes.button("변경안 적용", type="primary"):
        if kind:
            applied[inputs] = proposal
        else:
            applied.pop(inputs, None)
        st.session_state.pop("review_preview", None)
        st.rerun()
    if no.button("취소"):
        st.session_state.pop("review_preview", None)
        st.rerun()
    return current



# 팀 계산 함수가 준비되면 이 미리보기 함수를 교체한다.
def build_preview(today, target, weekday, weekend, units):
    rows = []
    for offset in range((target - today).days):
        day = today + timedelta(days=offset)
        minutes = weekday if day.weekday() < 5 else weekend
        if minutes == 0:
            continue
        index = len(rows)
        unit = units[index % len(units)]
        rows.append({
            "_date": day,
            "_unit_id": unit["unit_id"],
            "날짜": f"{day} ({'월화수목금토일'[day.weekday()]})",
            "시간(분)": minutes,
            "구분": "학습" if index < len(units) else "복습",
            "단원": unit["unit_name"],
            "학습 목표": unit["learning_goal"],
        })
    return rows
