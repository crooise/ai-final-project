# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import unicodedata

import config


과목_별칭 = {
    "영어": "영어",
    "english": "영어",
    "수학": "수학",
    "math": "수학",
    "물리": "물리",
    "프로그래밍": "프로그래밍",
    "programming": "프로그래밍",
}


def 과목_정규화(과목):
    """알려진 과목 표기를 대표 과목명으로 바꾼다."""
    원본 = 과목 or ""
    키 = "".join(unicodedata.normalize("NFC", 원본).split()).casefold()
    return 과목_별칭.get(키, 원본.strip())


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)

    return 행들


def _수치_파싱(원값, 최댓값):
    """원본 문자열 수치를 검증해 정수로 돌려준다. 오류 시 사유 키를 반환한다."""
    if 원값 is None or 원값.strip() == "":
        return None, "수치가 비어 있음"

    try:
        값 = int(원값)
    except ValueError:
        return None, "숫자가 아님"

    if 값 < 0 or 값 > 최댓값:
        return None, "범위 밖"

    return 값, None


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 과목_정규화(행[설정["분류열"]])
        값, 오류_사유 = _수치_파싱(행[설정["수치열"]], 설정["최댓값"])

        if 오류_사유 is not None:
            버림[오류_사유] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 요약_통계(남김):
    """남은 행 기준으로 분류별 합계·건수·최댓값과 전체 평균을 계산한다."""
    합계 = {}
    건수 = {}
    최대 = {}
    전체합 = 0

    for _, 분류, 값 in 남김:
        합계[분류] = 합계.get(분류, 0) + 값
        건수[분류] = 건수.get(분류, 0) + 1
        if 분류 not in 최대 or 값 > 최대[분류]:
            최대[분류] = 값
        전체합 += 값

    평균 = (전체합 / len(남김)) if 남김 else None
    return {
        "합계": 합계,
        "건수": 건수,
        "최대": 최대,
        "평균": 평균,
    }


def _내림차순_항목_출력(제목, 항목_사전, 단위_또는_접미사, is_건수=False):
    """정렬된 항목 목록을 통일된 포맷으로 출력한다."""
    print()
    print(제목)
    for 이름 in sorted(항목_사전, key=lambda k: -항목_사전[k]):
        값_문자열 = format(항목_사전[이름], ",")
        if is_건수:
            print("  %-12s %10s %s" % (이름, 값_문자열, 단위_또는_접미사))
        else:
            print("  %-12s %10s %s" % (이름, 값_문자열, 단위_또는_접미사))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    요약 = 요약_통계(남김)

    _내림차순_항목_출력("[분류별 합계]", 요약["합계"], 단위)
    _내림차순_항목_출력("[분류별 건수]", 요약["건수"], "건", is_건수=True)
    _내림차순_항목_출력("[분류별 최댓값]", 요약["최대"], 단위)

    print()
    if 요약["평균"] is not None:
        print("전체 평균: %.1f %s" % (요약["평균"], 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)
    
    요약 = 요약_통계(남김)
    최대값_그래프_저장(요약["최대"], 설정)

def 최대값_그래프_저장(최대_사전, 설정, 파일명="공부시간_분류별_최댓값.png"):
    """분류별 최댓값을 막대그래프 이미지 파일로 저장한다."""
    if not 최대_사전:
        print("그래프로 그릴 최댓값 데이터가 없습니다.")
        return None

    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib가 설치되어 있지 않아 그래프 저장을 건너뜁니다. (pip install matplotlib)")
        return None

    plt.rcParams["font.family"] = "Malgun Gothic"
    plt.rcParams["axes.unicode_minus"] = False

    정렬_키 = sorted(최대_사전, key=lambda k: -최대_사전[k])
    값_목록 = [최대_사전[k] for k in 정렬_키]
    단위 = 설정.get("단위", "")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(정렬_키, 값_목록)
    ax.set_title(f"{설정.get('이름', '기록')} - 분류별 최댓값 비교")
    ax.set_xlabel("분류")
    ax.set_ylabel(f"최댓값 ({단위})" if 단위 else "최댓값")
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    plt.savefig(파일명, dpi=150)
    plt.close(fig)
    print(f"최댓값 그래프 저장 완료: {파일명}")
    return 파일명

if __name__ == "__main__":
    main()