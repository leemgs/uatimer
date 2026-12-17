# Ablation 실행 가이드 (P0-4)

> **2026-12-17 3차 패스: `ρ_m → 0` (duty-cycled) 모드가 추가되어 A3와 A3−duty 행이 나뉘었다.**
> `src/simulate.c`가 아래 A0–A3 + `duty_off` + `fixed_tbe` 조건을 같은 트레이스에서 실행하고,
> `tools/sim_campaign.py`가 `results/sim_ablation.csv`·`results/table_ablation.tex`를 만든다.
> 결과 요약(20 트레이스 평균, 에너지): AR/VR에서 A1−A0 = −25.7 %(바닥의 값), sensing에서
> A2−A1 = −29.7 %(모드 스케일의 값), AR/VR에서 A3−A2 = +122.7 %(inhibit는 에너지를 쓰고 지연 0을 산다),
> sensing에서 A3−A3(−duty) = −99.8 %(duty 레이블의 값, 6.0 vs 3,986.9 mJ). web에서는 A0–A3−duty가 동일(음성 결과).
> 이 문서의 아래 부분은 **실기** 캠페인용 절차로 남긴다.

이 문서는 `REVIEWER_ACCEPT_TODO.md` §5 프로토콜을 실행 가능한 스크립트로 옮긴 것이다.
**스크립트는 에너지·지연 값을 생성하지 않는다.** 값은 저자의 실측 명령이 출력한 것만 기록된다.

## 조건 정의 (프로토콜 보정 2건)

| 조건 | 정의 | 구현 |
|---|---|---|
| A0 `ewma` | `T_eff = clip(T̂, 1 ms, T_max)`; 바닥·모드·inhibit 없음 | `alpha=0`, `T_be=T_min=1` |
| A1 `floor` | A0 + break-even 바닥 `T_be` | `alpha=0`, `T_min=T_be` |
| A2 `mode` | A1 + 모드 스케일 ρ_m, 모드별 바닥; inhibit 끔 | 기본 설정, `inhibit=false` |
| A3 `full` | A2 + inhibit + duty-cycled 레이블 (논문 보고 조건) | 기본 설정 |
| A3−duty `duty_off` | A3에서 duty-cycled 레이블을 energy-conservative로 되돌림 (직전 개정의 규칙표) | `src/simulate.c --only duty_off` |
| A4 `fixed_tbe` | 고정 타임아웃 = `T_be` | 정적 정책 |

**보정:** (1) 기존 프로토콜의 조건 1은 `clip(T̂, T_be, T_max)`로 이미 바닥을 포함해 조건 2와 구분되지
않았다. A0에서 바닥을 제거해 A1과의 차이가 "바닥 적용 여부"만 되도록 했다. (2) `ρ_m → 0` 모드가 생기면서
duty 레이블이 정책 항목이 되었으므로, A0–A2는 duty 레이블을 energy-conservative로 매핑해 세 가지
mean-tracking 모드 사다리를 유지하고, duty 모드의 기여는 A3−duty → A3 대비로 분리한다.
하드웨어에서도 같은 정의로 구현해야 한다.

## 순서

```sh
make all
python3 tools/run_ablation.py replay              # 1) 트레이스 기반 정책 수준 점검 (에너지 아님)
python3 tools/run_ablation.py plan --seed <정수>   # 2) 블록 랜덤화 일정 (시드를 논문에 기록)
python3 tools/run_ablation.py run --cmd "<측정 명령 {workload} {condition} {run}>"
python3 tools/run_ablation.py analyze             # 4) 대응 검정
```

- `replay`: 합성 트레이스에서 전이 횟수·이득 전이/손실 전이·수면 시간만 비교한다. 조건 정의가
  서로 다른 동작을 만드는지 확인하는 용도이며, 논문 결과로 인용하지 않는다.
- `plan`: 워크로드마다 run 번호 블록 안에서 5개 조건 순서를 섞는다(기본 20회, 5워크로드).
- `run`: 계획 순서대로 `--cmd`를 실행한다. 명령은 마지막 줄에
  `energy_mj,delay_ms[,frame_drop_pct,jitter_ms]`를 출력해야 한다. 중단 후 재실행하면 완료된 run은
  건너뛴다. `--dry-run`으로 명령만 확인할 수 있다.
- `analyze`: 사전 지정한 5개 대응 비교(A1−A0, A2−A1, A3−A2, A3−A0, A3−A4)를 워크로드×지표
  (에너지, 지연)별로 계산한다. 차이 평균과 95% CI, 참조 대비 %, Wilcoxon p, 전체에 대한
  Holm 보정 p를 `results/ablation_summary.csv`에 쓴다. 셀 평균 대부분이 소수 첫째 자리까지
  정확하면 출처 경고를 낸다(`DATA_PROVENANCE_REVIEW.md` 참고).

## 하드웨어 측 요구사항 (저자)

1. 측정 대상 펌웨어/데몬이 `{condition}`을 받아 위 표대로 동작해야 한다(정책 코어는
   `src/uatimer.c`, 조건 매핑 참고 구현은 `src/ablate.c`).
2. 측정 창 길이, 이벤트 지연 측정 경로, 장비 모델을 §V-A에 기재한다(P0-3).
3. 결과가 음성(예: A3와 A1 차이가 없음)이어도 그대로 보고하고 제목·기여 문장을 맞춘다.
   기대 결과를 미리 쓰지 않는다.

## 확인한 것 / 확인하지 않은 것

- 확인: C 변형 5종이 합성 트레이스에서 서로 다른 전이 수를 내고(예: video A0 671 vs A1 455
  suspend), 분석기가 `scipy` 환경에서 동작함(라벨된 더미 입력으로 코드 경로만 검증, 값은 폐기).
- 미확인: 실제 에너지·지연 효과. 합성 트레이스의 `sensing`/`arvr`은 단일 모드라 A2↔A3 차이가
  나타나지 않는다. 이는 트레이스의 한계이지 inhibit의 효과 평가가 아니다.
