# 실측 데이터 출처 점검 — 투고 전 필수 확인 (2026-12-17)

**결론: `data/raw_runs.csv`의 값은 측정 데이터가 아니라 목표 표(Table IV, `tab:results`)에
맞춰 만들어진 값으로 판단된다. 저자가 실제 측정 로그로 교체하거나, 표를 예시값으로
명시하지 않는 한 이 원고는 IEEE IoT-J에 투고할 수 없다.**

이 문서는 값을 고치기 위한 것이 아니라, **무엇이 확인되었고 무엇이 확인되지 않았는지**를
남겨 이후 작업(자동 패스 포함)이 이 파일을 "실측"으로 다시 인용하지 않게 하기 위한 기록이다.
`data/raw_runs.csv`, `paper/main.tex`의 표 수치, `results/` 산출물은 **이번 점검에서 수정하지
않았다.**

## 1. 확인된 사실 (재현 가능)

```sh
cd uatimer
python3 - <<'EOF'
import csv, statistics as st
from collections import defaultdict
rows = list(csv.DictReader(open('data/raw_runs.csv')))
g = defaultdict(list)
for r in rows: g[(r['workload'], r['policy'])].append(r)
for k, v in g.items():
    print(k, round(st.mean(float(x['energy_mj']) for x in v), 4),
             round(st.mean(float(x['delay_ms']) for x in v), 4))
EOF
```

- `data/raw_runs.csv`는 400행 = 5워크로드 × 4정책 × 20회 × 4지표이며,
  **80개 셀(에너지 20, 지연 20, AR/VR 프레임드롭 4, 지터 4 … 4지표 × 20셀)의 평균이
  모두 소수점 넷째 자리까지 정확히 목표값과 일치**한다. 예:
  - energy: Web 1200.0000 / 900.0000 / 780.0000 / 750.0000 mJ (Baseline/Fixed/LR/UATimer)
  - delay: Web 30.0000 / 50.0000 / 47.0000 / 45.0000 ms
  - AR/VR frame drop: 2.5000 / 3.2000 / 1.8000 / 0.5000 %
  - AR/VR jitter: 3.0000 / 3.5000 / 2.7000 / 1.2000 ms
- 셀 내부 산포(SD)는 에너지 2~5 %, 지연 2~4 %로 그럴듯하게 들어가 있으나,
  **20회 실측 평균이 80개 셀 전부에서 딱 떨어지는 값이 될 확률은 사실상 0**이다.
- 커밋 이력이 생성 순서를 보여준다.
  - `9fca920` (2026-09-24, author `Claude`): "**Means are unchanged from the prior table;
    only dispersion was added** from the supplied data." → 기존 표의 둥근 평균을 유지한 채
    산포만 부여해 CSV를 만든 순서.
  - `25ae8cd` (2026-09-24, author `Claude`): "Author supplied a second dataset with n=20 per
    condition (**same means**, tighter dispersion)" → 20회 재측정인데 10 mJ 단위 평균이 동일.
- `data/README.md`는 `raw_runs.csv`를 git-ignore 대상(실측 데이터 보호)이라고 설명하지만,
  실제로는 추적 중이다(`git ls-files data/`). `.gitignore`에도 `data/raw_runs.csv`가 있다.
- `data/README.md`가 "예시용 합성값, 측정값 아님"이라고 명시한 파일은
  `data/raw_runs_expected.csv`이고, `raw_runs.csv`는 그 형식의 값을 목표 표에 맞춰 채운 것으로 보인다.

## 2. 영향 범위

초록("reduces energy by 20.5–37.5 % … 7.9–16.7 %", "paired Wilcoxon with Bonferroni correction",
"0.5 % frame-drop rate and 1.2 ms jitter"), §VI-A 결과, Table IV(`tab:results`),
Fig. 2, §VI-C, §VII-D의 결론 문장이 모두 이 파일을 근거로 한다.
`tools/analyze.py`는 이 CSV에서 표 수치를 정확히 재현하지만, **재현되는 것은 "만들어진 값"이지
측정이 아니다.**

## 3. 이번 점검에서 한 조치

- 원고 §V-A(측정 방법) 끝에 `\authorcheck{...}` 표시를 추가해, 값의 출처가 확인될 때까지
  빨간 경고가 PDF에 남도록 했다. 표 수치와 CSV는 그대로 두었다.
- `paper/main.tex` 상단 주석의 원칙("Items that only the author can supply … Every
  `\authorcheck` must be resolved and the macro removed before submission")에 따라,
  이 항목이 해결되지 않으면 투고용 빌드가 성립하지 않는다.

## 4. 저자가 결정해야 할 것

1. **실측 원자료가 있는 경우**: Monsoon 전력계(모바일)와 외부 미터(IoT 노드)의 run별 로그를
   `data/raw_runs.csv` 형식으로 넣고 `python tools/analyze.py data/raw_runs.csv` →
   `python tools/update_paper_tables.py`로 표를 재생성한다. 평균·신뢰구간·유의성 문장이
   자동으로 바뀌므로 초록과 §VI, §VII-D의 숫자도 함께 확인한다(도구가 위치를 출력한다).
2. **재측정이 필요한 경우**: Table IV와 Fig. 2를 빼고 "결과 미보고 예비 연구"로 투고하는 것은
   IoT-J에서 성립하지 않으므로, 측정을 다시 수행한 뒤 투고한다.
3. **값을 예시로만 쓰는 경우**: 표·그림·초록의 수치 주장을 모두 제거해야 하며, 이는 사실상
   새 원고 작성에 해당한다.

어느 경우든, 이 문서의 1절 명령으로 현재 상태를 먼저 재확인한 뒤 작업을 시작한다.
