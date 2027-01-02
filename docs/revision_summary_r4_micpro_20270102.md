# UATimer r4 — MICPRO 엄격 심사(R1) 지적 해소 및 대대적 보강 요약 · 2027-01-02

- **대상 저장소**: `leemgs/uatimer` (`origin/main`, 기준 커밋 `109c0d3`, 2027-01-02T07:09:39Z)
- **타겟 저널**: Elsevier *Microprocessors and Microsystems* (MICPRO, ISSN 0141-9331) — Subscription(₩0) 경로
- **이전 이력(투명 공개)**: IEEE IoT-J `IoT-81582-2026` 거절(2027-01-01 00:14 KST, device-level scope·modeled power), JSA `JSA-D-27-00011` 거절(2027-01-02 15:33 KST, aim & scope 적합·novelty 부족)
- **원고**: `paper/main.pdf` — 60쪽 `elsarticle` preprint, 608,540 B, SHA-256 `69cad97e258fce93eb2283eded8ea91e69226cf502bf5e6d267a8d677615f38b`; 초록 245단어, 키워드 5, Highlights 5불릿(72/63/64/69/67자), 참고문헌 35, Overfull 0, undefined 0, LaTeX 오류 0, `Samsung`/`gmail` 0.
- **윤리 원칙**: 실물 보드/MCU/무선 전력 실측 없음(허위 실측 0), 모든 에너지·지연 수치는 시뮬레이터 출력으로 명시, 모델링/정적 분석을 실측으로 오표기하지 않음. 새로 추가한 수치·정리·참고문헌은 모두 스크립트로 재생성·기계 검증·라이브 DOI 확인을 거쳤다.

## 0. 한 줄 요지

r3(`109c0d3`)를 MICPRO 기준으로 엄격 재심사(R1)한 결과 **핵심 정리(Theorem 1(c))의 부등호 방향 오류와 Corollary 1의 거짓 명제(평균잔여수명 조건)**라는 중대한 기술 결함이 발견되었다. r4는 이를 **수학적으로 교정하고 반례로 못 박았으며**(Theorem 1(c) 방향 수정, hazard-rate 기반 Corollary 1 재작성, 반례 2건, 13/13 기계 검증), Eq. (1) $T_{be}$와 Eq. (7) $b$의 회계 불일치를 **Proposition 2 + 재생 실험**으로 정량화하고, r3가 future work로 남긴 **모드 게이트 슬라이딩 윈도 하이브리드(112 B)**를 실제 구현·평가해 regime-shift 실패(346.9%)를 18.64%로 해소했다. 정적 검증은 x86-64/Cortex-M4/M3/M0+ **24빌드**와 **정적 스택 예산(≤92 B, M4)**으로 확장했고, 참고문헌은 35편 전수 라이브 검증(35/35)했다.

## 1. R1 엄격 심사에서 도출된 지적사항 (기준 `109c0d3`)

### Major
- **M1 — Theorem 1(c) 부등호 방향 반전 (치명)**: 본문은 “floor를 $f$에서 $T$로 올리면 $\int_f^T S(x)\,dx > b(F(T)-F(f))$일 때 에너지가 줄어든다”고 적었으나, 바로 위 항등식 $\mathbb{E}[e(d,T)-e(d,f)]=q[\int_f^T S-b(F(T)-F(f))]$에서 에너지 감소는 **$< 0$**, 즉 **$\int_f^T S < b(F(T)-F(f))$**일 때다. 초록의 “mean excess idle life exceeds the break-even length”와 극한 조건 $\mathbb{E}[(d-f)^+]>b\Pr[d>f]$도 같은 방향 오류. 기계 검증(`theory_verify.py`)은 항등식만 확인하고 부등호 방향을 확인하지 않아 10/10 통과로 가려져 있었다.
- **M2 — Corollary 1의 평균잔여수명(MRL) 명제 거짓 + 용어 오류**: “floor에서 MRL $\le b$이면 floor가 최적”은 거짓이다. 반례: $P_i=1$, $P_s=0.01$, $K=10.89$ ($q=0.99$, $b=11$), $\Pr[d=1]=0.99$, $\Pr[d=1000]=0.01$이면 $\mathbb{E}[d]=10.99\le b$이지만 $f=0\to T=1$이 기대에너지를 9.79만큼 **낮춘다**. 또한 $S(T^*)/f(T^*)=b$는 **역위험률(inverse hazard)** 조건이지 평균잔여수명이 아니며(지수분포에서만 일치), Pareto $\alpha=2$, $f=b$에서는 MRL $=b$인데도 최적 $T^*=2b$가 floor를 개선한다. 증명의 부등식 $\int_f^T S\le \mathbb{E}[d-f\mid d>f](F(T)-F(f))$도 성립하지 않는다.
- **M3 — Eq. (1) $T_{be}$ vs Eq. (7) $b$ 회계 불일치의 정량화 부재**: 논문이 “band $[T_{be},b)$에서 시뮬레이터는 수익으로 세지만 실제로는 아님”, “$T_{be}>b$면 보수적”이라고만 서술했으나, Eq. (7) 회계에서 설정된 $T_{be}$를 고정 임계값으로 쓸 때의 최악 경쟁비는 web 1.955, AR/VR 2.721, sensing 2.034, ESP32 626.4로 2를 넘을 수 있다. 경계·보호 모드·재생 결과를 명시하지 않았다.
- **M4 — Theorem 2의 regret 정의·가정 불일치**: 정리는 $\min_{T'\in[T_{be},T_{\max}]}$ 기준 regret을 정의했으나, 실험(`memory_regret.c`)은 비제약 clairvoyant $\mathrm{OPT}(d)=\min(P_id,K+P_sd)$ 기준이며 헤더 주석의 $C^*(d)$ 공식(“$d\le2b$, $2E_{tr}$”)도 코드와 불일치. 또한 “$m$비트 상태만으로 적응”이라는 가정이 시간 인덱스 비의존(상태만의 함수)임을 명시해야 하며, 증명의 “per-interval optimum differs by a constant” 문장도 부정확.
- **M5 — 하드웨어 검증 강도(MICPRO 핵심 관문)**: 자체 기기 전력·무선 실측 0은 정직하게 명시되어 있으나, 정적 검증이 Cortex-M4 단일 타깃이고 스택 예산·코드 배치 등 MICPRO 독자가 요구할 하드웨어 자원 경계가 부족. 이는 Desk Reject는 아니지만 Overall을 Major Revision 경계로 제한한다.
- **M6 — 신규성 서사와 미완 약속**: r3 결론의 future work “모드 구조 + 슬라이딩 윈도 결합 정책”이 Novelty 축(선행 ESL letter 대비 델타)을 약화시켰다.

### Minor
- `include/uatimer.h`·`src/uatimer.c` 주석의 구식 번호(Eq. 3·6·7, Section III-D)가 현 원고 번호(Eq. 3·5·6, Section 3.4)와 불일치.
- Theory 첫 문단이 바로 아래 Eq. (7)을 지칭하지 않고 뒤쪽 Eq. (12) (`eq:eaccount`)를 참조하는 오참조.
- 위험률/평균잔여수명 구분에 대한 신뢰성 이론 문헌 인용 부재, Cortex-M4 FPU 옵션(단정밀도)에 대한 Arm TRM 인용 부재.
- 검증 개수(10개) 표기와 실제 검증 항목의 정합성 업데이트 필요.

## 2. r4 보강 내용

### 2.1 이론 교정·강화 (Theorem-level)
- **Theorem 1(c)**: 부등호 방향을 올바르게 수정하고 Eq. (boundarycond)를
  $\int_f^T S(x)\,dx=\mathbb{E}[(\min(d,T)-f)^+] < b(F(T)-F(f))$로 명시; 극한 조건을 $\mathbb{E}[(d-f)^+] < b\Pr[d>f]$로 수정. 초록·서론·본문의 “exceeds” 서술 제거.
- **Corollary 1 재작성**: $C'(T)=qS(T)[1-bh(T)]$, $h=f_T/S$; 내부 최적 $h(T^*)=1/b$ (역위험률 $S/f=b$, **MRL 아님** — `guess1988meanresiduallife` 인용); floor 최적 충분조건 $h(T)\le 1/b\ \forall T>f$ (비감소 위험률이면 $h(f)\le1/b$); Pareto는 $T^*=\alpha b$, floor 최적 iff $f\ge\alpha b$. 증명에 위 두 반례를 명시.
- **Proposition 2 (Floor–accounting alignment)**: $T_{be}=\max(\tau_{tr}, b-P_s\tau_{tr}/q)$; $T_{be}\le b$일 때 $\rho(T_{be})=2-P_s/P_i+P_s\tau_{tr}/(P_iT_{be})$ (web +5.4%, sensing +0.06%). AR/VR·ESP32는 $\tau_{tr}$ 지배이며 각각 inhibit·amortized duty가 보호함을 명시.
- **Theorem 2 정리**: regret 기준을 $\mathrm{OPT}(d)=\min(P_id,K+P_sd)$로 통일(실험과 일치), “$m$비트 상태만의 함수(시간 인덱스 비의존)” 가정 명시, $\mathbb{E}[\mathrm{OPT}]\le C_\alpha(T^*)$를 통해 기대 regret 하계가 그대로 성립함을 정리·검증.
- **Proposition 3 (Hybrid safety)**: 하이브리드가 floor·모드 순서·inhibit·amortized 규칙을 보존.
- **기계 검증**: `tools/theory_verify.py`를 **13개 검사**로 확장 — 10/10 → **13/13 pass**, `results/theory_verification.json` 갱신.
  - 신규 `T1c'`: 200 랜덤 시행 중 56건 개선, 방향 불일치 0.
  - `T1d'`·`T1d''`: hazard 최적 조건 통과 + 두점 반례 $E[e]$ 변화 $-9.7911$로 구 MRL 명제 반박 기록.
  - `T1f`: floor alignment 항등식 기호 검증.
  - `T2a-4`: $\mathbb{E}[\mathrm{OPT}(d)]\le C_\alpha(T_\alpha^*)$ (Pareto $\alpha\in[1.25,2]$, 최소 마진 0.75, $qb$ 단위).

### 2.2 Floor alignment 재생 실험 (`tools/floor_alignment.py`)
설정 floor($T_{be}$)와 회계 정합 floor($\lceil b\rceil$)로 동일 시뮬레이터를 재생(5개 suite):
| Suite | 설정 floor 에너지 (mJ) | 정합 floor 에너지 (mJ) | 변화 |
|---|---:|---:|---:|
| web (20 traces) | 53,483.98 | 53,511.78 | +0.052% |
| AR/VR (20) | 151,339.55 | 151,339.55 | 0.000% |
| sensing (20) | 98.42 | 99.20 | +0.785% |
| lorawan50 (50) | 10,153.96 | 10,306.52 | +1.503% |
| esp32 (1) | 2,138.71 | 2,132.75 | −0.279% |

![분기 막대: web +0.052%, AR/VR 0%, sensing +0.785%, lorawan50 +1.503%, esp32 −0.279%](figures/r4_floor_alignment.svg)

<sub>위 표의 변화 열.</sub>

→ 결론이 floor 관례에 의존하지 않음을 정량 증명(`results/floor_alignment_summary.csv`, `floor_alignment.json`).

### 2.3 모드 게이트 슬라이딩 윈도 하이브리드 (112 B) 구현·평가
`src/memory_regret.c`에 `uatimer_sw` 추가: 80 B 코어 + $W=16$ 16-bit 창(32 B). mean-tracking 모드에서만 창 기반 경험적 최소화 임계값을 $\mathrm{clip}(\rho_m T_{sw}, T_{min}^{(m)}, T_{\max})$로 적용; duty 모드는 코어(amortized 포함), latency는 inhibit 유지.
| 정책 (state B) | burst20 | drift20 | lorawan50 | esp32 | 평균 | 최악 |
|---|---:|---:|---:|---:|---:|---:|
| UATimer core (80) | 22.34 | 346.94 | 3.10 | 0.29 | 93.17 | 346.94 |
| Window W=16 (32) | 20.89 | 18.64 | 8.45 | 20.45 | 17.11 | 20.89 |
| **UATimer+SW hybrid (112)** | **20.89** | **18.64** | **3.10** | **0.29** | **10.73** | **20.89** |
| Histogram H=16 (32) | 19.96 | 21.38 | 8.45 | 20.45 | — | — |
| Window W=8 (16) | 22.54 | 18.30 | 8.45 | 20.45 | — | — |

![묶음 막대: drift20에서 core 346.94% vs 하이브리드 18.64%, lorawan50·esp32에서는 하이브리드가 core와 같은 3.10%·0.29%](figures/r4_hybrid.svg)

<sub>위 표의 UATimer core · Window W=16 · 하이브리드 세 행.</sub>

- drift20 모델 에너지 781,806.7 → 207,529.6 mJ(−73.5%), burst20 53,484.0 → 52,853.8 mJ(−1.18%).
- 단일 suite Pareto에는 없음(hist16이 burst에서 0.9pp, win8이 drift에서 0.3pp 우세, 주기 suite는 80 B 코어가 동일 성능) — 정직하게 명시. 대신 두 비주기 suite 최고 추정기와 1pp 이내이면서 주기·latency 보장을 동시에 유지하는 유일한 정책.
- `results/sim_memory_pareto.csv`, `sim_memory_runs.csv`, `paper/table_memory.tex` 갱신.

### 2.4 하드웨어/컴파일러 정적 검증 확장
- `tools/core_analysis.py`: 타깃 2개(x86-64, M4) → **4개(x86-64, Cortex-M4, M3, M0+)**; 빌드 12 → **24**; 함수 187행, 경로 96행. `sys.setrecursionlimit` 보강(M0+ `-O0` 1009-instruction 함수 대응).
  - Cortex-M4: flash 1,256–1,466 B, event 268–269 instr, expiry 38–42.
  - Cortex-M3: flash 1,256–1,470 B, event 269, expiry 38–42.
  - Cortex-M0+: flash 1,294–1,472 B, event 342–346, expiry 60–63.
  - 모든 빌드 함수 사이클 0 (루프 없음).
- **정적 스택 예산 신규**(`tools/core_stack.py`, `results/core_stack_usage.csv`): 프로로그 `push`/`sub sp` 합산, 도달 함수 합(재귀 없음) — Cortex-M4 event **≤92 B**, expiry 16 B (`-Os`; `-O2` 72/16); M3 92/16; M0+ 60/20; x86-64 40/24. soft-float helper 내부 스택 제외 명시.
- `tools/verify_core_analysis.py`가 스택 CSV까지 재현·검증.

### 2.5 패키징·참고문헌·재현성
- 참고문헌 33 → **35**(`guess1988meanresiduallife` [30], `arm2020cortexm4trm` [33]), 전 35편 **라이브 검증 35/35**(`tools/reference_live_audit.py`, `results/reference_live_audit_r4.json`, `docs/reference_audit_2027-01-02_r3.md`): doi.org handle/Crossref/DataCite/OpenAlex retraction/HTTP 200, 0 retracted, 0 불일치.
- `paper/highlights_micpro.txt`(72/63/64/69/67자), `paper/cover_letter_micpro.md`(r4 델타·JSA/IoT-J 거절 공개·[22] ESL letter), `paper/SUBMISSION_METADATA_micpro.md` 갱신.
- `tools/build_manifest.py` → `results/reproducibility_manifest.json`(핵심 파일 SHA-256·툴체인 버전, 타임스탬프 미포함).
- Data availability에 신규 스크립트 4종 명시; Theory·flags·hybrid·limitations·conclusion·delta Table 1(17행) 동기화; C/헤더 주석의 구식 수식 번호 수정.
- `include/uatimer.h`·`src/uatimer.c`는 주석만 수정(코드 로직 불변, 퍼징 해시 동일).

## 3. 검증 실행 결과 (모두 통과)
| 검사 | 결과 |
|---|---|
| C 단위 테스트 `./build/uatimer_test` | `ALL TESTS PASSED (0 failures)` |
| `python3 -m unittest discover -s tests` | 5/5 OK |
| `python3 -m unittest discover -s tools/hw_bench/tests` | 16/16 OK |
| `tools/theory_verify.py` (SymPy 1.14.0) | **13/13 pass** (`results/theory_verification.json`) |
| `tools/verify_core_analysis.py` | 24 builds, 187 func rows, 96 path rows, zero cycles, deterministic re-run match; stack 80 entries verified |
| `tools/run_core_fuzz.py 5000000 2000000` | valid 10,000,000 + extreme 4,000,000 = 14M transitions, **0 violations**, ASan/UBSan clean, state hash `7520c5cc5c46e528` / `45266086ef5d733c` (r3와 동일), loops 0 |
| `tools/memory_pareto.py` + `make_memory_table.py` | 재생성, `uatimer_sw` 포함 |
| `tools/floor_alignment.py` | 5 suite 재생, 요약 CSV/JSON 생성 |
| `tools/reference_live_audit.py` | **35/35 verified**, 0 check |
| `tools/check_pdf_layout.py --single-column --max-pages 60` | 60 pages (limit 60), layout ok |
| `tools/check_submission_pdf.py` | `all_pass=true`: 60p, 245w, 5kw, 5 bullets ≤72, 35 refs, 0 Overfull/undefined/errors, Samsung 0/gmail 0 |
| PDF 빌드 | pdflatex(TeX Live 2026) + bibtex + pdflatex×2: 오류 0, BibTeX 경고 1(기존 `kim2012diapause` 빈 페이지) |

## 4. 남은 정직한 한계 (원고 Limitations·§8·§8.4에 그대로 기재)
- **기기 전력·무선 tail 실측 0**: 모든 에너지/지연 수치는 Eq. (7) 시뮬레이터 출력. ESP32 공개 트레이스는 시간·4개 스칼라만 실측(에너지는 반사실), LoRaWAN 노드 전력은 미측정(모델 스칼라). 실측 프로토콜(§8.4)은 명세만, 미실행.
- **정적 수치의 경계**: Cortex-M0+/M3/M4 명령어 수·flash·스택은 컴파일러 정적 산출물(보드 사이클/스택 하이워터 실측 아님); stack 수치는 soft-float helper 스택 제외. 호스트 6.26 ns는 x86-64 측정.
- **RTOS 래퍼**는 호스트 컴파일·자체 테스트만, Zephyr/FreeRTOS 보드 미실행.
- **부정적 결과 유지**: browsing에서 sliding이 UATimer보다 약간 우세(2,642.7 vs 2,674.2 mJ); LoRaWAN에서 LR 재무장 우세(+1.56% vs +3.10%); drift/주기 스트림에서 balanced EWMA 붕괴(346.9%) — 하이브리드가 이를 18.64%로 회복하나 112 B로 코어(80 B)보다 큼; 하이브리드는 단일 suite Pareto에 없음; tuned-static은 browsing에서 11.7% 저렴(120 ms 지연).
- **모델링 관례**: Eq. (1) $T_{be}$ vs Eq. (7) $b$ 차이는 Proposition 2와 floor alignment 재생(<1.51%)으로 정량화했으나, 시뮬레이터 표는 Eq. (1) 관례를 유지.
- **기계 검증**은 SymPy/수치 반증탐색이며 Coq/Lean 형식 증명기 아님.

## 5. 산출물 (저장소, r4 반영)
- 원고/패키징: `paper/main.tex`, `paper/main.pdf`, `paper/references.bib`, `paper/table_*.tex`, `paper/highlights_micpro.txt`, `paper/cover_letter_micpro.md`, `paper/SUBMISSION_METADATA_micpro.md`
- 신규/수정 도구: `tools/theory_verify.py`, `tools/floor_alignment.py`, `tools/core_analysis.py`, `tools/core_stack.py`, `tools/verify_core_analysis.py`, `src/memory_regret.c`, `tools/memory_pareto.py`, `tools/make_memory_table.py`, `tools/make_jsa_tables.py`, `tools/reference_live_audit.py`, `tools/build_manifest.py`
- 결과: `results/theory_verification.json`, `results/floor_alignment_summary.csv`, `results/floor_alignment_runs.csv`, `results/floor_alignment.json`, `results/core_flags.csv`, `results/core_static_paths.csv`, `results/core_static_functions.csv`, `results/core_stack_usage.csv`, `results/core_stack_functions.csv`, `results/sim_memory_pareto.csv`, `results/sim_memory_runs.csv`, `results/core_fuzz.json`, `results/pdf_submission_check.json`, `results/reference_live_audit_r4.json`, `results/reproducibility_manifest.json`
- 문서: 이 파일, `docs/reference_audit_2027-01-02_r3.md`; 코드 `src/memory_regret.c`, `include/uatimer.h`, `src/uatimer.c`
