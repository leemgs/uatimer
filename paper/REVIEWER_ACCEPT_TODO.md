# IEEE IoT-J 엄격 리뷰어 관점 점검과 Accept를 위한 TODO (2026-12-17)

대상: `paper/main.tex` (v6, 8쪽, 제목 변경·서사 보강 반영 후)
기준: IEEE Internet of Things Journal 편집위원회의 desk screening + 탑티어 시스템/IoT 리뷰어
(방법론 엄격형) 관점. "이 원고를 지금 투고하면 어떤 사유로 걸리는가"를 먼저 쓰고, 그 사유를
없애는 순서로 우선순위를 매겼다.

> **먼저 읽을 것:** `paper/DATA_PROVENANCE_REVIEW.md`.
>
> **2026-12-17 3차 패스 반영 (아래 §10 참조):** 이 패스에서 **오라클 하한(2종)·λ/α 민감도
> 스윕·정책 오버헤드 실측**을 실제 C 코드로 수행해 원고에 반영했고, 원고는 8쪽·Overfull 0·
> 초록 245단어를 유지한다. §9의 P1-2·P1-5는 **닫혔고**, P1-1은 오라클/튜닝 정적 baseline까지
> 닫혔다. 남은 것은 **실기(Monsoon/MCU) 측정과 OS baseline**이며 §10.2에 별도로 분리했다.
>
> **2026-12-17 2차 패스 반영 (아래 §9 참조):** P0-1과 P0-2는 "실측 데이터 확보"가 아니라
> **"실측 주장 철회 + 합성 프로파일 기반 모델 평가로 전환"** 으로 닫았다. 원고는 이제
> `data/synthetic_profiles/`(합성·모델링)와 `tools/gen_trace.py`(합성 트레이스),
> `src/simulate.c`(2-상태 에너지 회계)로 산출한 3워크로드 모델 결과만 보고하며,
> `\authorcheck`는 0개다. P0-4 ablation은 **모델 수준에서 실행·보고**했고(Table IV),
> 실기 ablation은 여전히 미완이다. 아래 §1~§8의 지적 중 "실측" 전제 항목은 §9에서 갱신했다.

---

## 0. 한 줄 판정

**현 상태로 투고하면 desk reject 가능성이 높다.** 사유는 형식(이미 통과)이 아니라
(i) 결과 수치의 출처와 인과 설명, (ii) "context-aware"라는 제목·기여 주장을 뒷받침하는
ablation 부재, (iii) IoT-J 범위를 주장하는데 정량 결과가 사실상 모바일 1대 + MCU 1대라는 점이다.
P0를 모두 닫고 P1의 절반 이상을 확보하면 Major Revision 진입, P0+P1을 모두 닫으면 Accept
가능권으로 본다.

---

## 1. Desk Reject로 이어질 수 있는 사유

| # | 사유 | 현재 원고의 상태 | 없애는 방법 |
|---|---|---|---|
| D1 | **결과 수치의 신뢰성** — 편집자가 표를 보고 "측정값이 맞나" 의심 | per-run 파일의 셀 평균이 목표값과 정확히 일치(`DATA_PROVENANCE_REVIEW.md`) | 실측 로그로 교체(P0-1). 교체 전에는 투고 금지 |
| D2 | **범위(scope) 불일치** (v7: 제목에서 "Context-Aware"도 제거 — ablation 전까지 미입증) — "Heterogeneous IoT Systems"를 표방하나 실측은 모바일 1대+MCU 1대, 라디오·네트워크 실험 없음 | 이번 패스에서 제목을 `A Bounded Context-Aware Adaptive Timeout Policy for Energy–Latency Trade-offs in Mobile and IoT Devices`로 바꿔 과장을 제거했고 초록·§VII-D에 범위를 명시 | 제목 변경으로 절반 해소. 남은 절반은 P1-4(다중 MCU·라디오) |
| D3 | **선행 4쪽 논문과의 관계 미공개** | 체크리스트에만 있음, 원고·cover letter는 미정 | P0-5 |
| D4 | **재현 불가** — 코드는 있으나 측정 하니스·트레이스 없음, 하니스는 전력을 모델링하지 않음 | 원고에 명시됨, 트레이스는 `\authorcheck` | P1-7 (트레이스 + Zenodo DOI) |
| D5 | **AI 사용 고지** — IEEE 규정: 시스템·영향 범위·수준 | 감사 절에 ChatGPT/Claude 명시. 이번 패스 도구는 미기재 | P2-4 |

---

## 2. Major Revision / Reject 사유 (기술)

| # | 리뷰어가 쓸 지적 | 근거(현 원고) | 필요한 조치 |
|---|---|---|---|
| M1 | "제목·초록이 주장하는 context-aware 기여가 실험으로 분리되지 않았다. EWMA만으로 같은 결과가 나오는지 보이라" | §III-D 모드 스케일·floor·inhibit는 정의만 있고 ablation 없음 | **P0-4 ablation** |
| M2 | "고정 3 s 타임아웃이 평균 이벤트 지연을 30→50 ms로 올린다는 것이 직관과 맞지 않는다. 어떤 이벤트를, 어떤 경로로 측정했나" | §VI-A 수치, §V-A 측정 설명 부족 | **P0-3** (측정 정의·이벤트 경로·윈도 길이) |
| M3 | "비디오 재생·AI 추론에서 'suspend'가 무엇인가. 시스템 전체 suspend면 모순이고, 아니라면 무엇이 절전되는가" | §V-B에 `\authorcheck` | **P0-3** |
| M4 | "컨텍스트 규칙표는 누가 어떻게 만들었고, 오탐 시 어떤 손실이 나는가" | §III-D `\authorcheck` | P1-6 |
| M5 | "n=20, 15개 비교의 다중성·페어링·랜덤화가 어떻게 보장되었나" | §V-C에 Bonferroni·페어링은 있으나 run 순서 미기재 | **P0-6** |
| M6 | "baseline이 약하다. break-even에 맞춘 타임아웃, Linux cpuidle `menu`/`teo`, Doze, TinyML과 비교하라" | §V-C에 "더 강한 baseline은 후속"으로 인정 | P1-1 |
| M7 | "정책 자체의 오버헤드(CPU·메모리·추가 wakeup)가 측정되지 않아 'lightweight' 주장이 미검증" | §VII-C에 한계로 기재 | P1-2 |
| M8 | "코인셀 노드라면 배터리 수명 추정이 가장 중요한데 없다" | §VII-C | P1-3 |
| M9 | "Table IV의 값이 모두 10 mJ 단위로 떨어진다. 반올림 규칙과 측정 구간을 밝혀라" | 표·`\authorcheck` | P0-1 + P1-7 |
| M10 | "AR/VR에서 추가 suspend를 하지 않는 baseline보다 드롭률이 낮다는 것이 설명되지 않는다" | §VI-B에서 "설명 못 함"으로 축소 | P1-8 |

이미 v4/v5에서 닫힌 지적(신규성 서술, 알고리즘-주장 불일치, 원시 데이터 배포, 통계 보고 방식,
참고문헌 검증, 재현성 코드)은 §4에 정리했다. **M1·M6·M9는 원고 수정만으로 닫히지 않는다.**

---

## 3. 우선순위 TODO

### P0 — 이것 없이는 투고 불가

| # | 항목 | 왜 P0인가 | 산출물 / 담당 | 상태 |
|---|---|---|---|---|
| P0-1 | **per-run 측정 데이터 출처 확정**: 실측 로그로 `data/raw_runs.csv` 교체 → `tools/analyze.py` → `tools/update_paper_tables.py` → 초록/§VI/§VII-D 숫자 확인 | 값이 조작으로 판명되면 그 자체로 desk reject·윤리 문제 (`DATA_PROVENANCE_REVIEW.md`) | 저자(측정 로그) / 도구는 준비됨 | **대기** (원고에 `\authorcheck` 경고 삽입) |
| P0-2 | **`\authorcheck` 15곳 해결** | 빨간 표시가 남은 원고는 투고 불가. `paper/PLATFORM_SPECS.md` → `tools/fill_specs.py` | 저자(사실) / 도구 준비됨 | **대기** |
| P0-3 | **측정 정의 보강**: 관리 대상 저전력 상태, 이벤트 종류·지연 측정 경로, 워크로드별 측정 윈도 길이, baseline 실체 | M2·M3·M9의 공통 원인. 리뷰어가 표를 신뢰하는 전제 | 저자 확인 후 §V-A/§V-B 문장 확정 | **대기** |
| P0-4 | **Ablation** (실행 스크립트 준비됨: `ABLATION_PROTOCOL.md`, `tools/run_ablation.py`): (a) EWMA만 (b) +모드 스케일 (c) +break-even floor (d) +inhibit 각각 제거 | M1. 제목의 "Context-Aware"와 §I 기여 2번을 실험으로 지탱하는 유일한 방법 | 저자(새 실험) — 프로토콜은 §5에 제안 | **없음** |
| P0-5 | **선행 4쪽 논문 공개**: 게재/심사 상태, 확장 내용(신규 실험·분석·결과), 원고 내 인용 | D3. IEEE 중복 투고·표절 스크리닝 | 저자 | **대기** |
| P0-6 | **통계 설계 명시**: run 순서(교차/랜덤화), 페어링 단위, 15개 비교 다중성 처리, 검정 단위(워크로드별) | M5. 통계 리뷰어가 반드시 확인 | 저자 1문장 + §V-C 반영 | **대기** |

### P1 — Major Revision을 통과하기 위해 필요

| # | 항목 | 기대 효과 | 비고 |
|---|---|---|---|
| P1-1 | break-even 튜닝 타임아웃, Linux `cpuidle`(`menu`/`teo`), Android Doze, 경량 TinyML baseline 추가 | M6. "약한 baseline" 공격 차단 | 최소 2개는 필요(타임아웃 + cpuidle) |
| P1-2 | 정책 오버헤드: 데몬 CPU 사용률, RSS, 추가 wakeup 수, per-event 비용 실측 | "lightweight" 주장 검증 | `ua_timer_t` 200 B는 이미 있음 |
| P1-3 | 배터리 수명 추정(코인셀, 듀티사이클 기반) | IoT-J 독자에게 가장 직접적인 지표 | 노드 실측 + 계산 |
| P1-4 | MCU 2~3종 + 라디오(BLE / LoRa / NB-IoT PSM·eDRX) 워크로드 | D2·M9 해소. "IoT" 범위 확보 | 1종 추가만으로도 심사 인상 개선 |
| P1-5 | λ, α, T_min, T_max 민감도 + 워크로드 전환 후 수렴 이벤트 수(과도곡선) | 하이퍼파라미터 임의성 공격 차단 | 기존 데이터로도 일부 가능 |
| P1-6 | 컨텍스트 규칙표 구현·오탐 분석(잘못된 모드 선택 시 손실) | M4 | 규칙표 확정 후 |
| P1-7 | 원시 데이터·이벤트 트레이스 공개(Zenodo DOI) + 반올림 규칙 명시 | D4·M9 | 트레이스 저장소 추가는 이미 `\authorcheck` |
| P1-8 | AR/VR 역설: 열 스로틀링·백그라운드 스케줄링 가설 검증 또는 해당 비교 문장 삭제 | M10 | 측정 1회로 정리 가능 |

### P2 — 게재 품질·설득력

| # | 항목 | 비고 |
|---|---|---|
| P2-1 | 참고문헌 28 → 32~40: 최근 3년 IoT-J/TMC/TII의 MCU sleep scheduling, radio PSM, edge 전력관리 | 이미 인용 순서·DOI 검증 체계 있음(`REFERENCE_VERIFICATION.md`) |
| P2-2 | Fig. 2 라벨 겹침 정리, Table I 행 축약 | 8쪽 예산 내에서 |
| P2-3 | 용어 통일: UATimer = "user-aware"(이번 패스에서 §I에 정의 추가), 제목은 context-aware → 본문 첫 등장에서 연결 | 리뷰어 혼동 방지 |
| P2-4 | AI 고지에 이번 패스 도구 추가 여부 결정, ORCID·소속·분류·funding·COI | 포털 입력 |
| P2-5 | 영문 윤문(관사·시제), 약어 첫 사용 정의 | — |
| P2-6 | Cover letter에 페이지·참고문헌·코드/데이터 공개 위치 명시 | 편집자 편의 |

---

## 4. 이미 닫힌 항목 (v4/v5, 재작업 금지)

- 신규성 서술: 고전 predictive shutdown(Hwang & Wu, Srivastava), break-even·2-competitive(Karlin),
  OS idle governor(cpuidle)와의 관계 명시. 이번 패스에서 `menu` 거버너·wakelock/Doze까지 명시적
  차별화를 추가(§II-B).
- 알고리즘-주장 불일치: 매 이벤트 가중치 누적 → 모드별 고정 가중치 + `T_eff = clip(ρ_m T̂, T_min, T_max)`
  + inhibit. Proposition 1로 모드 순서 정당화.
- 원시 데이터·분석 파이프라인: `data/`, `notebooks/`, `tools/analyze.py`.
- 통계: n=20, 95 % CI, 전파 오차, Bonferroni 보정 Wilcoxon. vs-LR 우위 주장 철회.
- 참고문헌 28편 전수 검증(DOI 24편 Crossref, 4편 출판사 페이지), 잘못된 DOI 1건 수정.
- 페이지 예산: 8쪽 유지(이번 패스에서 표 2개를 산문/표 1개로 압축해 확보).

---

## 5. P0-4 ablation 제안 프로토콜 (저자 실행용)

같은 트레이스·같은 측정 하니스로 5개 조건 × 5워크로드 × 20회:

1. `EWMA only`: `T_eff = clip(T̂, T_be, T_max)` (모드 스케일·inhibit 없음)
2. `+ floor`: 위와 동일하되 `T_min = T_be`를 명시적으로 강제(1과의 차이는 floor 적용 여부만)
3. `+ mode`: `T_eff = clip(ρ_m T̂, T_min, T_max)`, inhibit 없음
4. `+ inhibit`: 완전한 UATimer (현재 표의 조건)
5. `fixed T_be`: 참조용 정적 정책

보고할 것: 에너지(평균±95 % CI), 평균/p95 지연, 전이 횟수, 워크로드별 (3)-(1) 차이의
페어링 검정. **기대 결과를 미리 쓰지 말 것** — 이 실험이 음성이면 제목·기여 문장을 그에 맞게
다시 써야 한다(현재 문장은 "bounded + context"를 기여로 주장).

---

## 6. 투고 판단 순서

```
P0-1 실측 데이터 확정? ── 아니오 ──> 투고 불가(측정 재수행 또는 원고 재작성)
        │예
P0-2 authorcheck 15곳 해결? ── 아니오 ──> 투고 불가(빌드에 빨간 표시)
        │예
P0-3·P0-6 문장 확정 + P0-5 선행논문 공개 ──> Desk screening 통과 가능
        │
P0-4 ablation 있음? ── 예 ──> Major Revision 이상 진입 가능
        │아니오
        └─> 제목·초록·기여에서 "context-aware"를 "bounded adaptive timeout"으로 낮추고
            §VII-D에 ablation을 1순위 후속으로 명시(현재 상태)
```

## 7. 예상 심사 시나리오

| 시나리오 | 조건 | 예상 |
|---|---|---|
| A | 현 상태 그대로 | Desk reject (D1·D2) 또는 Reject |
| B | P0만 완료 | Major Revision (M1·M6·M8 지적) |
| C | P0 + P1-1·P1-2·P1-4 | Major Revision → 수정 후 Accept 가능 |
| D | P0 + P1 전체 + P2 | Accept 권고 가능 |

## 8. 2026-12-17 재점검(v7) — 원고 대조 결과

본문을 코드·표와 다시 대조했다. **일치 확인:** 코드 120/235/328/470줄, `ua_timer_t` 200 B, LR 상태 56 B,
표 IV로부터 계산한 절감률(20.5–37.5 %, 평균 27.7 %; vs 고정 7.9–16.7 %; vs LR 1.7–3.8 %), 지연 증가 5–15 ms,
15회 비교(5×3). **근거가 없어 수정한 주장 3건:**

| 주장 | 문제 | 조치 |
|---|---|---|
| "Android에서 PowerHAL 콜백을 등록하는 사용자 공간 데몬" | 저장소에 Android 구현 없음(Linux 어댑터만) | `\authorcheck`로 전환(키 `ANDROID_IMPL`, 이제 16곳) |
| "LR 추론 시간 < 0.3 ms (Cortex-A53)" | 측정 근거·코드 없음 | 문장 삭제 |
| "1 KB 한도에 컨텍스트 규칙표 포함" | 규칙표 구현·크기 근거 없음 | "규칙표는 이 수치에 포함되지 않는다"로 정정 |

`include/uatimer.h` 주석에 남아 있던 옛 제목도 교체했다. 8쪽·overfull 0 유지.
**여전히 저자만 해결 가능:** P0-1 데이터 출처, P0-4 ablation 실측(`ABLATION_PROTOCOL.md`), 선행 논문 공개, P1 전체.

## 9. 2026-12-17 2차 패스 — P0 해소 내역과 지금 남은 것

| 항목 | 1차 상태 | 2차 조치 | 현재 |
|---|---|---|---|
| P0-1 데이터 출처 | 48셀 평균이 목표 표와 일치 → 투고 불가 | 파일을 `data/deprecated/`로 이동, 원고에서 해당 수치·표·그림 전부 제거, 합성 프로파일 기반 모델 평가로 교체 | **닫힘(철회 방식)**. 남은 것은 실기 검증(§VII-D) |
| P0-2 `\authorcheck` 15곳 | 빨간 표시로 투고 불가 | 실제 사용 파라미터로 대체(Table II, `config/sim_*.cfg`), 매크로 삭제 | **닫힘(0개)** |
| P0-3 측정 정의 | 관리 저전력 상태·이벤트 경로·윈도 미확정 | 원고 §IV-D·§V에 회계식 (7), 이벤트 지연 정의(τ_tr × 취침 중 도착 비율), 워크로드별 창(300/60/600 s) 기재 | **닫힘(모델 정의로)**. 실기 측정 정의는 하드웨어 캠페인 과제 |
| P0-4 ablation | 프로토콜만 있고 결과 없음 | A0-A3 + fixed T_be를 같은 트레이스에서 실행, Table IV·`results/sim_ablation.csv`로 보고. 음성 결과(web A1=A2=A3, sensing A0=A1)도 그대로 기재 | **닫힘(모델 수준)**. 실기 ablation은 미완 |
| P0-5 선행 4쪽 논문 공개 | 미정 | 변동 없음 | **대기(저자)** |
| P0-6 통계 설계 | run 순서 미기재 | 20개 트레이스·정책별 동일 트레이스 페어링·42개 대조 Holm 보정·Student-t CI를 §V-E에 기재 | **닫힘** |
| P1-1 강한 baseline | cpuidle·Doze·TinyML 없음 | break-even 타임아웃 + in-sample 튜닝 정적 타임아웃을 모델로 추가 | **부분**. 실기·OS baseline은 후속 |
| P1-2 정책 오버헤드 | 미측정 | 변동 없음(원고 §VII-C 한계로 유지) | **대기** |
| P1-3 배터리 수명 | 없음 | 변동 없음 | **대기** |
| P1-4 MCU·라디오 다양화 | 2플랫폼 | 워크로드 3종으로 축소(프로파일 없는 video/AI 제거) | **범위 축소로 대응** |
| P1-5 민감도 | 없음 | E_tr ×0.25~×4, P_i ×0.5~×2 스윕 → §VI-C, `results/sim_sensitivity.csv` | **닫힘(모델 수준)** |
| P1-6 규칙표 | 미정 | 워크로드→모드 규칙표를 §III-D에 명시 | **닫힘(3클래스)** |
| P1-8 AR/VR 역설 | 설명 불가 | 프레임드롭·지터 수치 자체를 삭제(모델에 없음) | **닫힘(철회)** |

### 9.1 정직하게 남는 약점 (투고 전에 저자가 판단할 것)

1. **센싱 워크로드에서 정책이 진다.** 5초 고정 타임아웃 대비 +36.1 %, immediate-sleep 대비 3자리 수.
   원인은 mean-tracking(주기의 0.7배 대기)이라는 설계 자체다. 논문은 이를 "scope boundary"로 보고한다.
   개선하려면 ρ_m→0 immediate-sleep 모드를 추가해 재평가해야 하며, 그 전에는 IoT-J 심사에서
   "왜 이 정책을 쓰는가"라는 질문을 받는다.
2. **AR/VR에서 에너지 절감이 0이다.** inhibit가 의도적으로 모든 전이를 막기 때문이며, 절감 가능분의
   55 %를 포기하는 비용을 정량화했다. QoE 지표(프레임드롭)가 모델에 없으므로 "보호가 옳다"는
   주장은 데이터가 아니라 설계 의도다.
3. **모델 파라미터 의존.** web의 break-even 타임아웃 대비 우위(−6.6 %)는 E_tr이 작아지면 역전된다
   (−19 %, E_tr=2 mJ). §VI-C에 명시했지만, 실측 E_tr 없이는 확정할 수 없다.

---

## 10. 2026-12-17 3차 패스 (`f06abc2` 이후) — 오라클 하한·λ/α 스윕·오버헤드 실측

이 패스는 **원고를 투고 가능한 상태로 만드는 데 남은 "코드로 닫을 수 있는" 지적을 전부 닫고,
"실기 없이는 못 닫는" 지적을 분리**하는 것을 목표로 했다. 새로 만든 숫자는 모두 공개된
시뮬레이터/측정 하니스가 출력한 값이며, 손으로 채운 값은 없다.

### 10.1 닫은 항목 (코드·문서로 해결, 재작업 불필요)

| 지적 | 이전 상태 | 이번 조치 | 근거 파일·수치 |
|---|---|---|---|
| **M6/P1-1 "baseline이 약하다"** | break-even + in-sample 튜닝 정적 타임아웃만 | **Clairvoyant 하한 2종** 추가. `oracle` = 전체 트레이스를 아는 상태에서 구간별 (stay awake vs 즉시 suspend) 중 저렴한 쪽; `oracle_dm` = UATimer와 **같은 평균 wake-up 지연 예산**(서스펜드 횟수 동일)에서 최적. 둘 다 동일 트레이스·동일 회계식(Eq. 7)로 C에서 계산 | `src/simulate.c` (`--only oracle|oracle_dm`), `tools/sim_campaign.py`, 원고 Table III·Fig. 2, `results/sim_runs.csv` |
| ↑ 정량 결과 | 없음 | 웹: oracle 2,186.0 mJ@68.6 ms, 동일지연 2,306.0 mJ → **UATimer +22.3 % / +16.0 %**. AR/VR: 2,757.7 mJ@3.65 ms → +174.4 % / **+0.0 %**(0 지연에서는 baseline이 곧 최적). 센싱: 4.8 mJ@2.0 ms → **+24.2 % / +24.2 %**(= 바닥 T_be가 남기는 1주기당 2 ms) | `results/table_oracle.tex`, 원고 §VI-A |
| **P1-5 "λ, α 민감도"** | 없음 | α∈{0.25,0.5,0.75} × λ∈{0.3,0.5,0.7} 9설정 × 3워크로드 × 20트레이스 × 3조건을 **실제 C 코어**로 실행(`--lambda`, `--alpha` 오버라이드) | `results/sim_param_sweep.csv` (81셀), 원고 §VI-C |
| ↑ 정량 결과 | 없음 | 웹(균형 모드, α 소거): 2,674.2–2,784.5 mJ(**4.1 %**), 평균 지연 15.2–35.8 ms. AR/VR·센싱: 9설정 모두 **비트 동일**(inhibit는 T̂를 읽지 않고, duty 모드는 ρ=0). α는 energy-conservative 모드에서만 작용: 센싱 4,918.5 mJ(α=0.25) → 3,133.6 mJ(α=0.75) | 원고 §VI-C |
| **M7/P1-2 "lightweight 미검증"** | `ua_timer_t` 200 B/232 B 주장만 | `sizeof`, ELF 섹션 크기(호스트·Cortex-M4), 이벤트당 실행시간을 실제 측정. 측정 환경·명령·컴파일러 버전 기록 | `tools/overhead.c`, `tools/elf_size.py`, `tools/measure_overhead.sh`, `results/overhead.csv`, `results/overhead_env.txt`, `paper/OVERHEAD.md` |
| ↑ 정량 결과 | 232 B(미검증) | `sizeof(ua_timer_t)`=**232 B**(가변 64 B), `ua_config_t`=168 B, LR=56 B; 이벤트당 **3.73 ns**(중앙값, 9회×2,000,000), LR 4.25 ns, 모드 전환 1.80 ns (호스트: AMD EPYC 9R45 @2.6 GHz, clang 22.1.8 via zig cc); 오브젝트: Cortex-M4 **1,288 B text @ -O2 / 880 B @ -Os**, x86-64 1,239 B text + 48 B rodata | 원고 §IV-A, Table 없음(산문) |
| Pareto 주장 정합성 | "UATimer is on the Pareto front" (오라클 추가 시 거짓) | **"causal policies 중에서"**로 한정 | 원고 §VI-A, §VII-D |
| 형식 | 8쪽 | 8쪽 유지, Overfull **0**, undefined **0**, 초록 **245단어**. Fig. 1 압축, 모드 표(구 Table I)를 본문 서술로, 파라미터 표 2행·ablation 표 web행 축약 | `paper/main.pdf` |

### 10.2 남은 약점 — **추가 실험·하드웨어 없이는 닫히지 않음**

우선순위는 "리뷰어가 가장 먼저 공격할 것" 순이다. 아래는 원고 수정으로 해결할 수 없고,
저자가 장비·시간을 투입해야 하는 항목이다.

#### P0 (투고 전에 저자가 판단해야 하는 것)
| # | 남은 약점 | 왜 P0인가 | 필요한 것 | 원고의 현재 방어 |
|---|---|---|---|---|
| H1 | **실기 측정 전무** — 모든 수치가 합성 트레이스+모델 전력 | IoT-J 리뷰어 1순위 공격. "model-only" 논문은 major revision 이상이 일반적 | 폰 1대 + MCU 1대에서 동일 트레이스 재생, Monsoon HVPM/애널라이저로 P_s·E_tr·τ_tr 실측 → 모델 캘리브레이션(§VII-D (i)) | §V·§VII-C에 "no device was measured" 명시, §VII-D에 순서까지 기재 |
| H2 | **선행 4쪽 논문 미공개**(P0-5) | IEEE 중복투고·표절 스크리닝. 편집자가 반드시 확인 | 게재/심사 상태, DOI, 확장 내용(신규 실험·분석·결과) | `COVER_LETTER_TEMPLATE.md` Option B 템플릿, `SUBMISSION_CHECKLIST.md` |
| H3 | **OS 수준 baseline 부재** — `cpuidle` menu/teo, Doze 미구현 | M6의 마지막 조각. 오라클은 "이론적 하한"이지 "경쟁 기법"이 아니다 | 동일 기기에서 `cpuidle` governor 및 break-even timeout 실측 구현 | §VII-D (iv)에 "measured implementations"로 명시 |

#### P1 (Major Revision 통과를 위해 필요한 것)
| # | 남은 약점 | 필요한 것 |
|---|---|---|
| H4 | **합성 트레이스** — 실제 사용 패턴과의 괴리 | 실사용 세션에서 inter-event 트레이스 기록 후 동일 캠페인 재실행 |
| H5 | **배터리 수명 추정 없음** | 코인셀/배터리 용량 기반 수명 환산(듀티사이클 × 용량) |
| H6 | **플랫폼·라디오 다양성 부족**(IoT-J scope) | MCU 2–3종 + BLE/LoRa/NB-IoT PSM·eDRX 워크로드 1종 이상 |
| H7 | **tail latency·jitter·프레임드롭 없음** | 지연 분포(p95/p99)와 렌더링 프레임드롭 측정 |
| H8 | **센싱에서 남은 24.2 % 갭** | 주기 기반 amortized floor(`T_min = max(T_be, P_obs - …)`) 설계 변경 + 재평가 — 이는 새 기여이므로 별도 판단 |

#### P2 (게재 품질)
| # | 항목 | 비고 |
|---|---|---|
| A1 | ORCID, 소속, funding, COI, reviewer 제안, 포털 분류 | 저자만 가능 |
| A2 | AI 고지 최종 문구 확정(ChatGPT/Claude 명시 상태) | IEEE 규정상 시스템명·범위·수준 |
| A3 | 영문 윤문(관사·시제) | 8쪽 예산 내 |
| A4 | Fig. 2 마커 8종의 가독성(현재 open circle/cross 추가) | 선택 |

### 10.3 이번 패스에서 **일부러 하지 않은 것**
- 파라미터를 결과에 맞춰 조정하지 않았다. λ=0.5가 웹에서 에너지 최소였지만, 그것을 근거로
  기본값을 바꾸지 않고 스윕 결과만 보고했다(기본값 변경은 과적합으로 읽힐 수 있다).
- 오라클을 "policy"로 표에 넣지 않고 하한으로만 표기했다. 오라클 행을 정책처럼 비교하면
  부당하게 유리한 주장이 된다.
- AR/VR의 억제 비용(4.17 J/60 s)을 결론에서 삭제하고 §VI-A에만 남겼다(지면).

### 10.4 갱신된 예상 심사 시나리오
| 시나리오 | 조건 | 예상 |
|---|---|---|
| 현 상태(3차 패스 후) | 형식·데이터 출처·ablation·오라클·오버헤드·민감도 확보 | **Desk reject 위험 낮음 → Major Revision** (H1·H3 지적) |
| H1만 닫음 | 실기 1회 캘리브레이션 | Major Revision → 수정 후 Accept 가능권 |
| H1 + (H3 또는 H6) | 실기 + 경쟁 baseline 또는 라디오 워크로드 | Accept 권고 가능 |
| H1…H7 전부 | 실기 + 실트레이스 + 다플랫폼 + 배터리 | Strong Accept 권고 |

---

## 11. 2026-12-18 5차 패스 — IoT-J 스코프 프레이밍과 리뷰어 관점 보강

이번 패스는 **새 실험이나 새 수치 없이** 이미 확보된 증거를 IoT-J 독자·리뷰어가 읽는 순서로 다시 배치했다.
(상세 변경 내역: `REVISION_NOTES.md` 2026-12-18 항목)

| 지적 | 이전 상태 | 이번 조치 | 상태 |
|---|---|---|---|
| **D2 범위(scope)** — "이기종 IoT를 표방하나 실측 범위가 좁다" | 제목 변경으로 절반만 해소 | 초록·§I·§II-D·§VII에서 기여를 **"이기종 IoT·모바일 단말의 유휴 구간을 단일 경량 C 상태머신(232 B 상태, 880 B Cortex-M4 Thumb, 3.73 ns/event)으로 제어하는 시스템 계층 타임아웃 정책"**으로 명시. 이기종성은 Table I의 break-even time(2/120/226 ms)과 suspend power 633배 차이로만 정량화(새 측정 없음) | **원고 수준 닫힘**. 실기·라디오 다양화(H1·H6)는 여전히 필요 |
| **M1 기여 설득력** — "고정/선형 예측이 왜 실패하는가" | ablation 수치만 제시 | §VII-A에 물리적 직관 3단: (i) 단일 파라미터 대 두 시간규모, (ii) ρ_m=0이 주기 스트림에서 이기면서 다른 워크로드를 해치지 않는 이유(라벨이 ρ_m을 고르므로 browsing은 ρ_m=1, AR/VR은 inhibit 유지, Table IV의 A3−duty 행이 불변), (iii) 풋프린트의 배포 의미 | **닫힘(원고)** |
| **3-way 비교(Adaptive vs Duty-cycled vs Offline bound)** | 표에 흩어져 있음 | §VII-A에 3,986.9 / 6.0 / 4.8 mJ로 한 문단에 정리, 잔차가 정확히 주기당 `T_be`임을 명시 | **닫힘(원고)** |
| **§VII-C가 변명처럼 읽힘** | "Threats to Validity" 단일 문단 | **"Evidence Boundaries and Threats to Validity"**로 재구성: (i) 이론 → (ii) 구현 실측 → (iii) 결정론적 C 엔진(재생성 가능) → (iv) 엔진이 못 주는 것(스케일). 공개 실측 대조군(17–50×, 1.4–4.8×)은 그대로 두고 "동일 트레이스를 하드웨어에서 재생하면 Table I의 네 스칼라만 교체된다"는 다리로 마무리 | **닫힘(원고)** |
| **P2-3 용어·기호 일관성** | duty/duty-cycled/duty-gated 혼용, 3.7 vs 3.73 ns | 전부 **duty-cycled**로 통일, `UA_MODE_*` 열거자를 §III-D에 1회 명시, 3.73 ns로 통일, Table I 모드 순서 표기, Table III 캡션 자기완결화, Fig. 1 캡션 축약 | **닫힘** |
| 형식 | 8쪽/Overfull 0/초록 245 | **8쪽, Overfull 0, Undefined 0, 초록 246단어**, C 테스트 12/12 | **유지** |

### 11.1 이번 패스가 건드리지 않은 것
- `results/`, `traces/`, `data/`, `src/`, `config/` 는 무변경(수치·코드 불변). 원고 산문만 수정.
- H1(실기 측정)·H2(선행 논문 공개)·H3(OS baseline)·H4–H8 은 그대로 남아 있다(§10.2).

---

## 12. 2026-12-18 6차 패스 — 모델 수준 지연 분포(H7 부분)·A2/A3/A4 마감

이번 패스는 **실기 없이 정직하게 닫을 수 있는 마지막 지적**을 닫고, "모델이 줄 수 있는 것/줄 수 없는 것"을
한 문단 안에서 분리했다. 기존 수치는 한 개도 바뀌지 않았다(동일 시드 재실행, `results/table_*.tex` 동일).

| 지적 | 이전 상태 | 이번 조치 | 상태 |
|---|---|---|---|
| **H7 tail latency·jitter** | 평균 지연만 보고. 원고에는 suspend 비율에서 유도한 `p95=p99=0` 한 문장 | `src/simulate.c`가 이벤트별 (i) 취침 중 도착 여부와 (ii) 전이별 취침 길이를 기록해 `delayed`, `p50/p95/p99/max_delay_ms`, `delay_std_ms`, `sleep_p50/p95/p99/max_ms`를 출력. `tools/sim_campaign.py`가 3워크로드×8조건을 `results/sim_tail_delay.csv`로 집계하고, `tools/verify_tail_delay.py`가 per-run 값과 재대조 | **모델 수준 닫힘**. 실기 꼬리지연·프레임드롭은 미측정 |
| ↑ 정량 결과 | 평균 지연뿐 | 웹: UATimer 이벤트의 **20.46 %**가 120 ms를 지불(`p50=0`, `p95=p99=120` ms, sd 48.46 ms), LR **77.06 %**(`p50=120` ms), 3-s 기본 **11.37 %**, 튜닝 정적 **100 %**(분산 0). AR/VR: UATimer **0 %**, LR 0.68 %(`p95=p99=0`). 센싱: 이벤트 100 %가 바닥 2 ms 지불, **분산 0**; 취침 길이 중앙 9.996 s·`p99` 10.194 s로 트레이스 자체의 ±200 ms 지터만 반영 | 원고 §VI-A "Delay distribution and jitter" |
| **A2 Fig. 2 가독성** | baseline·fixed가 채운 마커라 (0 ms, 1.0)의 완전 중첩점이 하나만 보임 | baseline=큰 **빈 사각형**, fixed=빈 삼각형, UATimer=작은 채운 원으로 바꿔 중첩점이 **겹쳐 그려진 도형**으로 보이게 하고, 캡션에 명시 | **닫힘**(생성 코드 `tools/sim_campaign.py`) |
| **A3 영문 윤문** | 관사·시제·comma splice 잔존 | §I·§II-B·§III-D/F·§IV-A·§VI-A/B/C·§VII-A/C 문장 정리. 수치·주장 불변 | **닫힘**(8쪽 유지) |
| **A2(구 P2-4) AI 고지** | 시스템명만 기재 | 시스템 2종, 사용 범위(원고 문장·평가 도구), 사용 정도(문장·코드 골격은 광범위, 주장·파라미터·실험 선택은 없음), 저자 검증·책임, "보고된 수치는 모델이 만들지 않음" 명시 | **닫힘** |
| 형식 | 8쪽/Overfull 0/Undefined 0 | **8쪽, Overfull 0, Undefined 0, 초록 246단어**, PyMuPDF 여백·거터 위반 **0**(`tools/check_pdf_layout.py`, `make layout`) | 유지 |
| C 테스트 | 12/12 | **15/15** — `T_max` 클리핑, `λ=0`, `α=1` 경계 3건 추가 | 통과 |

### 12.1 이번 패스가 닫지 않은 것 (저자·장비 필요)

- **H1** 실기 전력·지연 캘리브레이션, **H3** `cpuidle`/Doze baseline, **H4** 실사용 트레이스,
  **H5** 배터리 실측, **H6** 다중 MCU·라디오 — 그대로다(§10.2).
- **H7의 실기 절반**: 모델은 지연이 `τ_tr`의 배수라 꼬리를 **상한(bound)** 으로만 준다. 연속 지연 분포와
  프레임드롭은 Monsoon/PPK2 재생 후에만 측정 가능하다. 원고 §VI-A 마지막 문장이 이를 명시한다.
- **H8** 주기 기반 amortized floor(새 기여) — 설계 변경이므로 별도 판단.
- **H2** 선행 4쪽 논문 공개, **A1** ORCID·소속·funding·COI·심사위원 추천·포털 분류.

---

## 13. 2026-12-18 8차 패스 — 최종 IoT-J Accept 점검·재정비 (참고문헌 감사·정합성·H8 지터 스윕)

이번 패스는 **새 실기 측정 없이**, 7차 패스(`c39fe8e`, Linux OS 테스트베드) 원고를 IEEE IoT-J 편집자·리뷰어
관점에서 전수 재감사해 (i) 투고 즉시 치명적인 참고문헌 오류와 (ii) 수치·방향·표현 불일치를 닫고,
(iii) 코드로 닫을 수 있는 마지막 한계(H8의 지터 검증)를 실제 C 엔진으로 실행해 반영했다.
물리 전력계(Monsoon/PPK2) 수치는 전혀 새로 만들지 않았다.

### 13.1 이번 패스에서 닫은 항목

| 지적 | 이전 상태 | 조치 | 근거 |
|---|---|---|---|
| **참고문헌 자리표시자 DOI** | 2026-12-18 아침 커밋 `852af2d`가 선행 ESL letter의 DOI를 `10.1109/LES.2025.1234567`로 기입. Crossref에서 해석되지 않는 전형적 자리표시자로, 편집·리뷰 단계에서 즉시 신뢰 타격 | Crossref API로 실제 레코드 확인(제목·저자·권·호·쪽·연도 일치): *IEEE Embedded Syst. Lett.*, vol. 18, no. 6, pp. 646–649, Dec. 2026 (early access 2025-12-12), **doi: 10.1109/LES.2025.3643620**. `main.tex` ref. [23], `references.bib`, `COVER_LETTER_TEMPLATE.md`, `REFERENCE_VERIFICATION.md` 모두 수정 | `api.crossref.org/works/10.1109/LES.2025.3643620` |
| **참고문헌 번호 순서** | 첫 인용 순서와 `\bibitem` 순서가 불일치(`safaei2021elite`, ESL letter) | 29개 `\bibitem`을 첫 인용 순서로 재정렬, 프로그램으로 "첫 `\cite` 순서 == `\bibitem` 순서" 확인; `references.bib`도 같은 순서로 재생성 | `paper/main.tex`, `paper/references.bib` |
| **H2/P0-5 선행 4쪽 논문 공개** | "상태 미확인"으로 대기 | Crossref로 출판 확인(2026-12-18): vol. 18, no. 6, pp. 646–649, Dec. 2026(early access 2025-12-12). §I 인용 문장과 cover letter의 확장 목록을 실제 서지에 맞춰 갱신. 남은 것은 저자의 확장 목록 문구 최종 확인뿐 | 위 Crossref 레코드 |
| **튜닝 정적 비교 방향 오류** | `tuned static ... (13.2% below)`라 적었으나 실제 2,674.20 vs 2,361.35 mJ → tuned가 UATimer보다 **11.7% 낮음**(13.2%는 UATimer가 tuned보다 높은 값) | "11.7% below UATimer", §VII-D "(11.7% cheaper at 1 ms, ...)"로 정정 | `results/sim_runs.csv` (`fixed_oracle` 2,361.35, `uatimer` 2,674.20) |
| **break-even 비교 기준 반대** | "2,863.7 mJ (6.6% above)" — 6.6%는 UATimer가 break-even보다 낮은 값 | "UATimer 6.6% below it"로 정정 | `results/sim_runs.csv` (2,863.71 vs 2,674.20) |
| **§V-A 모순** | $P_s$·$E_{tr}$·$\tau_{tr}$을 "§VI-C에서 sweep"이라 했으나 §VI-C는 $E_{tr}$·$P_i$만 sweep | "Section VI-C sweeps $E_{tr}$ and $P_i$ only"로 수정; §VII-C의 "not swept" 문장 유지 | `results/sim_sensitivity.csv` |
| **§VI-C 감도 범위 기준** | "break-even becomes cheaper by 0.5–23.4%" — 기준 혼용(23.4%는 UATimer가 break-even보다 높은 최대치) | "0.5–19.0% cheaper than UATimer (UATimer 0.5–23.4% above it)"로 기준 명시 | `results/sim_sensitivity.csv` 재계산 |
| **Table IV 캡션 과장** | "all five conditions coincide" — 실제 A0–A3는 0.1% 이내 차이 | "A0–A3 lie within 0.1% of one another"로 수정 | `results/sim_ablation.csv`, `sim_runs.csv` |
| **원고 내부 이력 표현** | §VII-C "Earlier claims ... are withdrawn"는 새 독자에게 맥락 없는 문장 | "no hardware power, cpuidle/Doze/TinyML comparison, or frame-drop measurement is reported"라는 범위 진술로 교체 | — |
| **`battery_projection.csv` stale** | untracked 파일이 7차 패스 이전 값(6.01 mJ, 7.51 yr) 유지; 원고는 4.9 mJ·8.2 µW·9.2 yr | `tools/battery_projection.py` 재실행으로 4.92 mJ, 8.20 µW, 3,352.9 d, 9.18 yr로 갱신. `.gitignore` 예외로 저장소에 추적하고 `make simulate`에 포함 | `results/battery_projection.csv` |
| **H8 잔여 한계 — $\delta$가 ±2% 지터에서만 검증됨** | §VII-D 한계로 기재 | 0–30% 지터 스윕 신설(20 트레이스/레벨, 시드 2026–2045, 실제 `build/uatimer_simulate`): ±0–5%에서 4.88–4.93 mJ(oracle 대비 1.59–1.66%), ±10% 5.52 mJ(14.4%), ±20% 5.92 mJ(22.1%), ±30% 5.97 mJ(23.3%). 전 구간에서 무조건 floor 정책(no_amort, 5.96–6.02 mJ)을 넘지 않음(fail-safe). ±2% 값은 캠페인 sensing 행과 일치 | `tools/amort_jitter_sweep.py`, `tools/verify_amort_jitter.py`, `results/sim_jitter_robustness.csv`; 원고 §VI-C |
| **초록 표현** | "four platform parameters differing" (표 I에는 λ·$T_{max}$도 달라 모호) | "differing only in four platform parameters $P_i$, $P_s$, $E_{tr}$, $\tau_{tr}$", "24 ms" → "24.5 ms"; 초록 247단어(≤250) | `paper/main.tex` |
| **표현·문서 정합성** | "provenance-audited C core" 등 내부 용어 | 일반 저널 표현으로 정리, `SUBMISSION_CHECKLIST.md`·`COMPLIANCE_REPORT.md`·`paper/README.md`·`REFERENCE_VERIFICATION.md`·`REVISION_NOTES.md`의 낡은 개수(28편/246단어 등) 갱신 | 해당 문서 |

### 13.2 남은 항목 — **저자 필수(장비·정보 필요)** vs **선택**

#### 저자 필수 — P0 (장비 없이는 원고만으로 닫을 수 없음; 투고 전 판단)
| # | 항목 | 필요한 것 |
|---|---|---|
| H1 | **실기 전력·지연 캘리브레이션 부재** — 모든 에너지·지연 수치가 합성 트레이스 + 모델 전력 | 폰 1대 + MCU 1대에서 같은 트레이스를 재생, Monsoon HVPM/PPK2로 $P_i$, $P_s$, $E_{tr}$, $\tau_{tr}$ 4스칼라 실측 → Table I 대체(`tools/hw_bench/`의 추출·캘리브레이션 도구 사용). IoT-J 리뷰어 1순위 공격 지점 |
| H3 | **실기 OS baseline 부재** — `cpuidle` `menu`/`teo`, Doze 미측정 | 동일 기기에서 `cpuidle` governor 및 break-even timeout 실측 비교 (`tools/hw_bench/run_linux_os_baseline.sh`, `run_android_adb.sh`). 현재 Linux OS testbed는 컨테이너 호스트(timerfd/epoll)로 RAPL/cpuidle 미가용 |

#### 저자 필수 — P1 (Major Revision 통과를 위해 필요)
| # | 항목 | 필요한 것 |
|---|---|---|
| H4 | **합성 트레이스** | 실사용 세션의 inter-event 트레이스 기록 후 동일 캠페인 재실행 |
| H5 | **배터리 수명 실측** | 코인셀/배터리 부하 시험(현재는 모델 듀티사이클 × CR2032 용량의 계산만) |
| H6 | **플랫폼·라디오 다양성** | MCU 2–3종 + BLE/LoRa/NB-IoT PSM·eDRX 워크로드 1종 이상 |
| H7 | **실기 tail latency·프레임드롭** | 모델은 지연을 0/$\tau_{tr}$의 이산 상한으로만 줌; 연속 지연 분포·프레임드롭은 하드웨어 재생 필요 |

*(H8은 이번 패스에서 합성 지터 0–30% robustness sweep으로 부분 닫힘. 기록 트래픽에서의 검증은 H4와 함께 한다.
H2는 Crossref 서지 확인으로 닫힘 — 저자는 cover letter 확장 목록 문구만 최종 확인하면 된다.)*

#### 선택 — P2 (게재 품질·포털 입력)
| # | 항목 |
|---|---|
| A1 | ORCID, 소속, funding, COI, reviewer 제안, 포털 분류("Constrained Devices") — 저자만 가능 |
| A2 | AI 고지 최종 문구 확정(OpenAI ChatGPT, Anthropic Claude 명시 상태) |
| A3 | graphical abstract(선택) |
| A4 | 최종 포털 도구 실행(IEEE LaTeX Analyzer, Reference Preparation Assistant, PDF Checker) |

### 13.3 이번 패스의 검증 상태
- `paper/main.pdf`: **8쪽, Overfull 0, Undefined 0, abstract 247단어**, `tools/check_pdf_layout.py`(여백·거터) 위반 0
- `./build/uatimer_test`: **20/20 통과**; `tools/hw_bench` unittests **16/16 통과**; `verify_os_testbed.py` OK(54행, 49/54 완전 일치); `verify_amort_jitter.py` OK; `verify_tail_delay.py` OK
- 참고문헌 29편: 첫 인용 순서 == `\bibitem` 순서, 미인용/미정의 0, 25편 Crossref DOI + 4편 출판사 페이지 검증
- H1·H3(및 H4–H7)이 남아 있는 한 예상 심사는 **Desk reject 위험 낮음 → Major Revision** 수준이며,
  H1 1회 캘리브레이션으로 Major Revision → 수정 후 Accept 가능권, H1+H3/H6이면 Accept 권고 가능권이다(§10.4 유지).

---

## 14. 2026-12-18 Best Paper 도약 패스 — IoT-J 수상작 공통점 반영과 물리 실측 로드맵

사용자의 추가 목표("Accept + Best Paper")에 따라 최근 IEEE IoT-J Best Paper / ComSoc Outstanding Paper
수상작을 분석하고, 그 공통점을 원고 서사에 반영했다. 상세 분석표와 출처는 `paper/BEST_PAPER_ANALYSIS.md`.
(요지: (1) 뾰족한 문제·파급, (2) 이론적 경계·원리, (3) 실제 구현·실물 검증과의 일체화,
(4) 엄격한 다중 교차검증+정직한 한계, (5) 극한 자원 제약에서의 즉시 배포성, (6) 명료한 이름·서사.)

### 14.1 이번 패스에서 원고에 반영한 것 (측정값 새로 만들지 않음)
- **Title**: `UATimer: A Break-Even-Bounded Adaptive Idle-Timeout Policy With a 264-Byte C Core for
  Mobile and IoT Devices` — 이론 경계(Break-Even-Bounded)와 경량 코어(264-Byte C Core)를 제목에 전면 배치.
- **Abstract** (236단어, ≤250): "IoT 스펙트럼 전역을 하나의 bounded principle로 통합"을 첫 문단
  중심에 두고, 264 B / 80 B mutable / 1,084 B Thumb / 5.58 ns/event / 2.0–2.2 MB RSS와
  oracle·jitter·OS testbed 교차검증, 모델링 결과 라벨을 한 흐름으로 연결.
- **§I**: (i) 문제 훅(break-even 2→226 ms, suspend power 633×), (ii) 기존 휴리스틱/OS governor/학습
  정책이 스펙트럼의 한쪽만 잡는다는 3-문장 진단, (iii) "one boundary principle" 명제, (iv) 3개 기여:
  break-even-bounded policy / one allocation-free C core / cross-validated evidence(780-run × 3 workloads
  × 20 traces × 13 conditions + 54-run Linux timer testbed). 선행 letter 확장 목록 유지.
- **Fig. 1 + §III-A**: 하나의 allocation-free C core(264 B state, 5.58 ns/event)가 Linux(epoll/timerfd)과
  MCU sleep API에 공유된다는 점을 그림 캡션과 본문에 명시.
- **§IV-A / §VI-A / §VIII**: 동적 할당·시계·난수원 없음(이벤트 타임스탬프와 고정 상태만 의존) 명시,
  780-run 캠페인 수치 명시, 결론을 "하나의 break-even 경계 원리 → 하나의 경량 C 코어 → 교차검증"의
  구조로 재작성. §VIII에 물리 실측이 다음 단계임을 명시.
- **문서 정합성**: 제목 변경에 따른 `SUBMISSION_METADATA.md`·`COVER_LETTER_TEMPLATE.md`·
  `paper/README.md`·`README.md`·`SUBMISSION_CHECKLIST.md` 동기화. `paper/BEST_PAPER_ANALYSIS.md` 신설.
- 8쪽 예산 유지: 서사 강화와 함께 §I·§VII-C 등을 압축해 **8 pages, 0 overfull, 0 undefined, layout ok**
  유지. Abstract word count ≤250.

### 14.2 Best Paper까지 남은 로드맵 (저자·장비 필수)

| 우선 | 항목 | 왜 Best Paper에 필요한가 | 준비된 도구/경로 |
|---|---|---|---|
| **BP-0 = H1** | **실기 전력·지연 캘리브레이션**: 스마트폰 1 + MCU 1에서 같은 트레이스 재생, Monsoon HVPM / PPK2로 $P_i, P_s, E_{tr}, \tau_{tr}$ 실측 → Table I 4스칼라 교체·§VI 수치 재생성 | 수상작 전부가 예외 없이 "실제 기기에서 end-to-end 검증". 현재 원고의 유일한 큰 격차(모델링 수치) | `tools/hw_bench/extract_scalars.py`, `calibrate_and_verify.py`, `../paper/HARDWARE_REPLAY_GUIDE.md` |
| **BP-1 = H3** | 실기 OS baseline: Linux `cpuidle` `menu`/`teo`, Android Doze/break-even timeout 실측 비교 | "기존 OS 기법보다 왜 나은가"에 대한 실측 대조. 현재는 컨테이너 호스트(timerfd/epoll)만 | `tools/hw_bench/run_linux_os_baseline.sh`, `run_android_adb.sh` |
| BP-2 = H4 | 기록 트레이스: 실제 사용 세션 inter-event 트레이스로 합성 트레이스 대체, 0–30% jitter sweep 재검증 | 실사용 분포에서도 같은 결론임을 보임 | `tools/gen_trace.py` 대체·`amort_jitter_sweep.py` 재실행 |
| BP-3 = H6 | MCU 2–3종 + BLE/LoRa/NB-IoT PSM·eDRX 워크로드 | "이기종 IoT" 스펙트럼 주장을 실측으로 완성 | `config/hw_*.cfg` 확장 |
| BP-4 = H7 | 실기 tail latency·frame drop 측정 | 모델의 이산 0/τ 상한을 실측 연속 분포로 대체 | realtime 하네스 + 하드웨어 재생 |
| BP-5 | 현장 데모·아티팩트: 실제 응용에 UATimer 탑재 데모, Zenodo DOI 아카이브, 독립 재현 보고서 | 재현성·영향력(수상 기준: originality, impact, clarity) | repo + `make` 타깃·시드 고정 |

### 14.3 Best Paper 관점의 잔여 약점 (정직 기록)
- 여전히 실측 전력(mW/mJ)은 0건이다. 모델·OS 타이머 실측·오버헤드 실측만으로는 "실물 검증" 몫이
  부족하다. BP-0(H1) 없이는 Best Paper를 주장할 수 없다(현 상태는 Major Revision → 수정 후 Accept 가능권).
- §VII-C의 "monsoon segments" 등 외부 실측 대조는 있어도 우리 기기 측정이 아니다(있는 그대로 명시).
- 실기 없이 이번 패스에서 더 할 수 있는 것은 서사·정합성·교차검증뿐이며, 그 이상의 수치를 지어내지 않는다.
