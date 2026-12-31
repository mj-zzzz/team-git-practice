"""하루 한 단원 학습표용 복습 규칙. 화면이나 원본 데이터는 변경하지 않는다."""

#핵심 코드 1. 복습 유형 결정
def review_kind(result):
    """저장한 결과를 다음 학습일의 과제 유형으로 바꾼다."""
    if result["completion"] in ("일부 완료", "미완료"):
        return "이어서 학습"
    if result["completion"] != "완료":
        raise ValueError("학습 분량을 확인해 주세요.")
    choices = {
        "설명하기 어려움": "개념 복습",
        "적용하기 어려움": "예제 연습",
        "혼자 가능": None,
    }
    if result.get("understanding") not in choices:
        raise ValueError("완료한 날에는 이해도를 선택해 주세요.")
    return choices[result["understanding"]]

#핵심 코드 2. 기존 학습표 복사
def propose_adjustment(base, today, result):
    """기본표에서 매번 다시 계산한다. 날짜와 분은 두고 과제만 한 칸씩 이동한다."""
    rows = [row.copy() for row in base]
    proposal = {"rows": rows, "kind": None, "dropped": None, "unplaced": None}
    current = next((r for r in rows if r["_date"] == today), None)
    if not current or current["_unit_id"] != result["unit_id"]:
        return proposal

    kind = review_kind(result)
    proposal["kind"] = kind
    if kind is None:
        return proposal

    goal = {
        "이어서 학습": "마치지 못한 부분을 이어서 공부하세요.",
        "개념 복습": "핵심 개념을 자신의 말로 설명해 보세요.",
        "예제 연습": "새 예제 하나를 도움 없이 풀어 보세요.",
    }[kind]
    fields = ("_unit_id", "단원", "구분", "학습 목표")
    pending = {key: current[key] for key in fields}
    pending["구분"] = kind
    pending["학습 목표"] = goal + " " + current["학습 목표"]

#핵심 코드 3. 다음 학습일 찾기
    future = [r for r in rows if r["_date"] > today and r["시간(분)"] > 0]
    if not future:
        proposal["unplaced"] = pending
        return proposal

#핵심 코드 4. 과제 한 칸씩 이동
    for slot in future:
        displaced = {key: slot[key] for key in fields}
        slot.update(pending)
        pending = displaced
    proposal["dropped"] = pending
    return proposal
