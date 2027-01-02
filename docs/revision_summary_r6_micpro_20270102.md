# UATimer r6 — MICPRO 4.5점 갭 해부 후속 보강(파이프라인 48 MHz RTL, 형식 증명, 게이트레벨 검증, 부트스트랩) 요약 · 2027-01-02

- **대상 저장소**: `leemgs/uatimer`, branch `main`, r6 기준 커밋 `8af3a9b2c346458aad3e78d75ad6a2d9faa14bd5` (r5.1: r5 `1b66a46` + 같은 날 병행 수정된 Theorem 2(a) 곡률 하한·상수 $E_{tr}/(512\cdot4^m)$·$b\le T_{be}$ 가정·표기 정정 통합본)
- **타깃 저널**: Elsevier *Microprocessors and Microsystems* (MICPRO, ISSN 0141-9331) — Subscription(₩0) 경로
- **심사 기준**: `attachments/2027-01-02/prompt-MICPRO-review-20270102-v1-d13117e57e1843eaafb34ca965bc71db.txt`
- **윤리 원칙**: 모든 신규 수치는 공개·무료 도구와 공개 데이터/저장소 산출물에서 결정론적으로 재생성했다. 실물 보드 실측·실제 전력값은 추가하지 않았고(외부 물리 자산 블로커로 명시), 새로운 수치는 정적 도구 출력·SMT 증명·게이트레벨 기능 시뮬레이션·기존 시뮬레이터/공개 파형 결과의 통계 재분석으로 정확히 라벨링했다. 허위 실측·조작 0건.
- **소속·이메일**: `Geunsik Lim` / `Sungkyunkwan University` / `leemgs@g.skku.edu` 전용 (`Samsung`·`gmail` 0건).

## 0. 한 줄 요지

r5의 최대 내부 보완점이던 ① 48 MHz 미클로즈(파이프라이닝 필요), ② 형식 증명 부재(수치/기호 검사만), ③ 합성 후 넷리스트 검증 부재, ④ 고정소수점 오차의 이론적 상한 부재, ⑤ 표본 신뢰구간의 제한(LoRaWAN 50 세션 등), ⑥ 도판 부족(2개)을 모두 공략했다. **3단 파이프라인 RTL 변형**이 비트 동일을 유지한 채 48 MHz를 클로즈(81 cycles, $F_{\max}$ 57.40–61.02 MHz, 1.69 µs/event, 기준 코어 24 MHz 3.29 µs 대비 1.95× 저지연)했고, **Z3 SMT 10개 불변식 증명**과 **515,854,340개 Q20.12 상태 전수 스캔(최대 1 ms 차)**으로 고정소수점 정확도를 형식적으로 뒷받침했으며, **합성 후 iCE40 게이트레벨 넷리스트 2종**을 1,625 커맨드에서 C twin과 비트 동일(0 mismatch)로 검증했다. 또한 **짝지은 부트스트랩 95% CI**를 캠페인·LoRaWAN 50 세션에 제시하고, **메모리–후회 Pareto·경쟁비 도판 2개**를 추가했다. 원고는 40쪽 → **47쪽**(표 25, 그림 4, 참고문헌 36 유지).


![KPI 카드: Z3 10/10 unsat, 515,854,340 상태 전수 스캔, 최대 차이 1 ms, 파이프 RTL 불일치 0/10,897, 게이트레벨 불일치 0/1,625, 1,272 LC, 47쪽, Overfull·undefined 0](figures/r6_checks.svg)

<sub>§4 검증 결과 표의 보고값(515.9 M = 515,854,340 상태). 도구·형식 검사 출력이며 보드 측정 아님.</sub>

## 1. r5.1(`8af3a9b`) → r6 Before / After

| 항목 | r5.1 기준 `8af3a9b` (Theorem 2 상수 1/512) | r6 |
|---|---|---|
| 원고 쪽수 / 표 / 그림 / 참고문헌 | 40쪽 / 21표 / 2그림 / 36 | **47쪽 / 25표 / 4그림 / 36** |
| 초록 단어수 | 198 | **245** (≤250) |
| 기준 RTL (`uatimer_core.v`) | 79 cycles, $F_{\max}$ 38.55–40.46 MHz, 1,267 LC, 920 LUT4/504 FF | 유지(변경 없음) |
| 48 MHz 타이밍 | 미클로즈(명목 1.65 µs, 파이프라인 필요) | **파이프라인 변형 `uatimer_core_pipe.v`로 클로즈: $F_{\max}$ 57.40–61.02 MHz(평균 59.25), icetime 60.38 MHz/16.56 ns/56 levels** |
| 파이프라인 변형 | 없음 | 81 cycles/event(모드 변경 ≤24), **10,897 커맨드 C twin 비트 동일 0 mismatch**, 1,272 LC(893 LUT4, 544 FF, 432 carry), 16.39–17.42 ns 임계경로, 비트스트림 135,100 B, **48 MHz 1.69 µs/event** |
| 합성 후 검증 | RTL iverilog 시뮬레이션만 | **게이트레벨 기능 시뮬레이션 2종**: yosys `synth_ice40` 넷리스트(기준 16,000줄/파이프 16,198줄) + `cells_sim.v` + Icarus, 1,625 커맨드, **0 mismatch(둘 다)** |
| 형식 검증 | SymPy/수치 12 검사(유한 표본 탐색) | + **Z3 SMT 10개 전칭 불변식 전부 unsat(증명)** + **전수 스캔 515,854,340 상태, 최대 1 ms, balanced/duty 정확** |
| 고정소수점 이론 | 없음(경험적 99.9929% 일치만) | **Proposition 2(고정소수점 충실도)**: λ=1/2에서 EWMA 1 LSB(2⁻¹² ms) 오차 불변, 임계값 차 ≤1 ms 증명 |
| 철회 안전성 | 서술만 | **Proposition 3(fail-safe revocation)**: 위반 구간당 최대 1회의 zero-floor suspend, 초과에너지 ≤ $E_{tr}$, 위반 즉시 $n_{stable}$=0로 floor 복원 |
| 통계 | t-구간·Wilcoxon–Holm | + **짝지은 부트스트랩 10,000회**: web excess 15.94%(CI 14.77–17.18), sensing 1.60%(1.59–1.60), LoRaWAN 50세션 평균 2.93%(2.44–3.45), 각 비교군 Δ mJ CI와 P(UATimer<) |
| 도판 | 2개(구조, 에너지–지연) | + **Fig. 2 경쟁비 ρ(T)**, **Fig. 4 메모리–후회 Pareto** |
| PDF 게이트 | 40쪽, pass | **47쪽**, Overfull 0, undefined 0, LaTeX 오류 0, BibTeX 경고 0, layout ok, `check_submission_pdf all_pass=true` |

## 2. 신규 연구·검증 상세

### 2.1 파이프라인 RTL 변형 (48 MHz 클로즈) — `rtl/uatimer_core_pipe.v`
- 기준 코어의 임계경로(24.72–25.94 ns, 189 segments)는 곱셈기 이후 조합 사슬(반올림 시프트 2회, $T_{\max}$ 클립, floor 클램프, 32-bit deadline 덧셈)이 최종 상태로 몰리는 구조였다.
- 파이프라인 변형은 산술을 전혀 바꾸지 않고 `S_FIN0`(scaled+$T_{\max}$ 클립), `S_FIN1`(floor 클램프), `S_FIN2`(deadline·출력) 3단 레지스터로 분할한다. 이벤트 경로 79→81 cycles, 모드 변경 ≤22→≤24 cycles.
- 동일한 10,897 커맨드 자극(20개 browsing 트레이스 + 무작위 스트레스: 4개 모드, 감가상각·철회, inhibit, 시계 역행·중복, 포화 갭)에서 C twin 출력과 **0 mismatch**.
- 5개 seed nextpnr-ice40(48 MHz 타깃, HX8K CT256 모델): seed별 $F_{\max}$ 57.40/58.62/59.52/61.02/59.67 MHz, 임계경로 17.42/17.06/16.80/16.39/16.76 ns, 1,272 LC(7,680의 16.6%). icetime 교차검증 60.38 MHz/16.56 ns/56 logic levels. yosys `synth_ice40`: 893 LUT4, 544 FF, 432 SB_CARRY; ABC cmos2 4,234 2입력 게이트+542 FF.
- 도착 시간: 16 MHz 5.06 µs, 24 MHz 3.38 µs, **48 MHz 1.69 µs**(기준 코어의 최속 클로즈 포인트 24 MHz 3.29 µs의 1.95× 단축).

![막대: seed별 Fmax 57.40, 58.62, 59.52, 61.02, 59.67 MHz, 목표 48 MHz 점선](figures/r6_fmax_seeds.svg)

<sub>§2.1 5개 seed nextpnr-ice40 결과(HX8K CT256 타이밍 모델).</sub>


![불릿: 기준 코어 평균 39.91 MHz(48 미달), 파이프라인 평균 59.25 MHz(48 초과)](figures/r6_fmax_vs_base.svg)

<sub>기준 코어 값은 r5 §1, 파이프라인 값은 §1·§2.1.</sub>


![가로 막대: 기준 4.94·3.29 µs, 파이프 5.06·3.38·1.69 µs](figures/r6_latency.svg)

<sub>r5 §1 이벤트 지연 · §2.1 도착 시간. 1.69 µs는 기준 코어 최속 3.29 µs의 1.95× 단축.</sub>

- 스크립트: `tools/rtl_verify_pipe.py` → `results/rtl_verification_pipe.json`, `results/table_rtl_pipe.tex`; `tools/pnr_verify_pipe.py` → `results/pnr_flow_pipe.json`, `results/pnr_timing_pipe.csv`, `results/table_pnr_pipe.tex`.
- 한계(정직): 8k 다이 chipdb 타이밍 모델 결과이며 실리콘/전력 측정이 아니다.

### 2.2 합성 후 게이트레벨 기능 검증 — `tools/gatelevel_verify.py`
- yosys `synth_ice40 -top <top>; write_verilog -noattr`로 기준·파이프라인 넷리스트를 생성(16,000/16,198줄)하고, yosys iCE40 `cells_sim.v`(iverilog -g2012)와 각 테스트벤치로 1,625 커맨드 자극(4개 browsing 트레이스의 duty 감가상각/철회 구간 + 무작위 스트레스 450 커맨드)을 시뮬레이션.
- 두 넷리스트 모두 C twin 출력 1,625줄과 **mismatch 0**.
- 스크립트: `tools/gatelevel_verify.py` → `results/gatelevel_verification.json`, `results/table_gatelevel.tex`.
- 한계(정직): 기능 등가만 검증(게이트 지연·전력 아님, 보드 아님). 전체 10,897 커맨드 자극은 `--full` 옵션(약 6분/디자인).

### 2.3 Z3 SMT 형식 증명 + 전수 스캔 — `tools/z3_core_proof.py`, `tools/fx_error_scan.py`
- Z3가 RTL 정수 산술(바닥 시프트·포화·floor 클램프·감가상각 조건)을 수학적 정수로 인코딩하고, 합법적 설정·상태 전체에 대해 10개 명제를 반증(negation)으로 검사: 모두 `unsat` = 증명.
  - F1a/b: $0\le T_{eff}\le T_{\max}$; F1c: $T_{eff}<T_{be}$는 검증된 주기 규칙에서만; F1d: 감가상각 아니면 $T_{eff}\ge T_{be}$; F2: deadline 32-bit 포화; F3a/b: $\rho_q$·$\hat T$에 대한 단조성(Prop. 1); F4: EWMA uint32 범위; F5: EWMA 1-LSB 오차 1스텝 불변(Prop. 2); F6: 위반 구간에서 $n_{stable}$=0(Prop. 3).
- 전수 스캔(`tools/fx_error_scan.c` → `tools/fx_error_scan.py`): 출시 계수 4모드에 대해 비클립 범위의 모든 Q20.12 추정값 **515,854,340개**를 정확 유리수(double 코어의 정확 산술)와 비교. 최대 차이 1 ms, balanced/duty 모드 0. 에너지·latency 모드에서 1 ms 차이가 나는 상태는 각 11,460,356개/3,338,790개(내부 반올림과 0.7/1.3의 Q0.16 근사가 0.5 경계에 걸리는 경우).
- 결과: `results/core_formal_proofs.json`, `results/fx_error_scan.json`, `results/table_formal.tex`.
- 원고에 Proposition 2(고정소수점 충실도)와 Proposition 3(fail-safe revocation) 추가, 해석적 증명+Z3+전수 스캔 삼중 검증.

### 2.4 짝지은 부트스트랩 통계 — `tools/bootstrap_stats.py`
- `results/sim_runs.csv`(1,020 런)와 `results/sim_public_runs.csv`(ESP32 1 trace, LoRaWAN 50 세션)에서 10,000회 짝지은 재표집(seed 20270102)으로 95% percentile CI와 $P(\text{UATimer}<)$ 계산.
- web: delay-matched oracle 초과 평균 15.94% (CI 14.77–17.18), fixed_tbe −189.5 mJ(CI −218.7…−159.1), LR −401.8, sliding +31.5 mJ(UATimer가 99.8%에서 열위, 부정 결과 유지), 3s fixed −1,367.8.
- sensing: 1.60% (1.59–1.60), 모든 비교군 대비 우위. AR/VR: 0.00% (inhibit).
- LoRaWAN 50 세션: 세션별 평균 초과 2.93% (2.44–3.45; 집계 3.10%), LR이 세션당 3.0 mJ 우위(P=0.00), fixed_tbe/sliding은 +10.5 mJ 열위. ESP32는 단일 기록이라 CI 미정의(점값만).
- 결과: `results/bootstrap_stats.json`, `results/table_bootstrap.tex`. 가정(교환가능성, 모델 오설정 미포함) 명시.


![구간 그림: web 15.94% [14.77–17.18], sensing 1.60% [1.59–1.60], LoRaWAN 2.93% [2.44–3.45]](figures/r6_bootstrap.svg)

<sub>§1 통계 행 · §2.4. 시뮬레이터·공개 파형 결과의 재표집이며 ESP32는 단일 기록이라 CI 없음.</sub>

### 2.5 도판 2개 — `tools/make_figs.py`
- `paper/fig_competitive.tex`(Fig. 2): 네 플랫폼의 $\rho(T)$ vs $T/b$ (최소점 $T=b$, $2-P_s/P_i$).
- `paper/fig_memory_pareto.tex`(Fig. 4): 4개 suite의 상태 바이트–후회 % log–log 산점, UATimer 80 B 링 표시, 500% 초과 EWMA는 표 참조.

## 3. 원고 수정 위치
- Abstract: 파이프라인 48 MHz·게이트레벨·Z3·전수 스캔 반영(245단어).
- §1 기여 3·4 및 Table 1(delta) 행 14–17 추가.
- §4: Theorem 1 후 Fig. 2; Theorem 2 후 Proposition 2·3; §4.2 "Formal invariants, exhaustive fixed-point scan and revocation" + Table(formal).
- §5.6 끝에 파이프라인 변형 안내, §5.7 "Pipelined variant closing 48 MHz"(Table pnrpipe), §5.8 "Post-synthesis gate-level verification"(Table gatelevel).
- §7.1 뒤 "Paired bootstrap intervals"(Table bootstrap), §7.8 메모리 Pareto에 Fig. 4 및 문장.
- §8.3 증거 경계, §8.5 한계, §9 결론, Data availability, Makefile 타깃(`pipe`, `formal`, `gatelevel`, `bootstrap`, `figs`), `tools/build_manifest.py` 갱신.
- `paper/highlights_micpro.txt` 5불릿(70/72/73/73/75자 ≤85), `paper/cover_letter_micpro.md`, `paper/SUBMISSION_METADATA_micpro.md` r6 동기화.

## 4. 검증 결과 (전부 통과)
| 검사 | 결과 |
|---|---|
| Clean PDF 빌드(pdflatex→bibtex→pdflatex×2) | 47쪽, 585,893 B(16i→4096i 문구 수정 후 최종 빌드 해시는 커밋 로그/보고서 참조), Overfull 0, undefined 0, LaTeX 오류 0, BibTeX 경고 0 |
| `tools/check_submission_pdf.py` | `all_pass=true`: 47p, abstract 245w, keywords 3, highlights 5(≤75), refs 36, Samsung 0/gmail 0, overfull 0, undefined 0 |
| `tools/check_pdf_layout.py --single-column --max-pages 60` | 47 pages, layout ok (every object inside print area) |
| `tools/z3_core_proof.py` | 10/10 proved (`unsat`), Z3 5.5.0 |
| `tools/fx_error_scan.py` | 515,854,340 states, max abs diff 1 ms |
| `tools/rtl_verify_pipe.py` | bit_exact true, 10,897 lines, 0 mismatch, 81/81 cycles, mode 24 |
| `tools/pnr_verify_pipe.py` | 5 seeds Fmax 57.40–61.02 MHz, icetime 60.38 MHz, 1,272 LC |
| `tools/gatelevel_verify.py` | base/pipe 0 mismatch over 1,625 commands |
| `tools/bootstrap_stats.py` | JSON/표 생성 완료 |
| 기존 검증 재실행 | C 테스트/unittest/hw_bench/theory 12/12/rtl_verify/arm_qemu 등 통과(보고서 §검증 참조) |
| `tools/reference_live_audit.py` | 참고문헌 36편 100% 유지(35 DOI/URL verified + DOI 없는 서적 1) |

## 5. 남은 정직한 외부 물리 블로커 (해소 불가)
- **자체 실물 보드/폰 전력·무선 tail 실측 0건**: nRF9151/STM32/Android Monsoon 등 물리 계측 자산이 없어 §8.4 프로토콜은 명세로만 남는다. 모든 에너지/지연은 Eq. (13) 시뮬레이터 또는 공개 PPK2 파형 적산이며, 이 점은 초록·표 캡션·§8.3–8.5에 계속 명시.
- **Zephyr/FreeRTOS 실제 보드 실행 없음**: QEMU MPS2-AN386 Cortex-M4 명령어셋 에뮬레이션(비트 동일·116 B 워터마크)까지.
- **파이프라인 $F_{\max}$는 HX8K 8k 다이 타이밍 모델**(실리콘 아님), 전력 수치 없음.
