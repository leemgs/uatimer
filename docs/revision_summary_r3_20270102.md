# UATimer r3 — Novelty 대폭 강화 요약 (Before vs After) · 2027-01-02

- **대상**: `leemgs/uatimer` (`origin/main` — r3 본체 `5386b94`, JSON 산출물 `3a6aad0`, r3 요약 문서 커밋 포함; 기반 `d9fa610`/`b3a89e9`)
- **타겟 저널**: Elsevier *Microprocessors and Microsystems* (MICPRO, ISSN 0141-9331, EiC Eugenio Villar), **Subscription(₩0)** — JSA Desk Reject(`JSA-D-27-00011`: scope 적합, novelty 부족) 및 IoT-J Desk Reject(`IoT-81582-2026`) 이후
- **원고**: `uatimer_micpro_manuscript_r3_20270102.pdf` — 56쪽 elsarticle preprint, 585,157 B, SHA-256 `fa57b615725d574ca0aab7b8b5c917b515563ad44752852a270799971a0485bb`; 초록 239단어, 키워드 5, Highlights 5불릿(72/71/72/70/72자), 참고문헌 33, overfull 0, undefined 0, `Samsung`/`gmail` 0.

## 0. 한 줄 요지

r2(=JSA 투고본)는 "264 B 타이머 정책 + 모델 시뮬레이션 + 정적 footprint"였다. r3는 **(1) 정리 2개(경쟁비·레짐 경계, 메모리–후회)와 기계 검증, (2) ASan/UBSan 1,400만 전이 퍼징으로 뒷받침된 하드/소프트 코디자인 코어·무선 tail 래퍼, (3) 공개 실측 트레이스 2종(ESP32 24 h PPK2, LoRaWAN 43,051 업링크), (4) 더 강한 온라인 베이스라인과 메모리–회귀 파레토**를 더해 참신성 축을 "이론적 레짐 경계·경쟁비·비합성 실증을 갖춘 264 B 결정론적 HW/SW 코디자인 코어"로 재정의했다. 부정적 결과도 모두 본문에 남겼다.

## 1. 이론적 기여 (신규, Theorem-level)

에너지 회계는 Eq. (7): $e(d,T)=P_i\min(d,T)+\mathbf1[d>T](K+P_s(d-T))$, $K=1000E_{tr}$, $q=P_i-P_s$, $b=K/q$ (계산 모델의 break-even 유휴 길이; 플랫폼 Eq. (1)의 $T_{be}=\max(\tau_{tr}, b-P_s\tau_{tr}/q)$와의 차이도 원고 §4에 정직히 명시).

- **Theorem 1 (경쟁비·레짐 경계)**
  - (a) 고정 타임아웃 $T$의 최악 경쟁비 $\rho(T)=1+K/(P_iT)$ ($T\le b$), $(K+P_iT)/(K+P_sT)$ ($T\ge b$) — $T=b$에서 최소, 값은 **$2-P_s/P_i$**. 모델 플랫폼별: web 1.898, AR/VR 1.970, sensing 1.999, ESP32 1.9995. (Karlin 2-경쟁의 $P_s$ 보정 강화)
  - (b) **하계**: 과거만 보는 모든 결정론적 인과 정책(적응형 포함)은 최악 경쟁비 $\ge 2-P_s/P_i$. break-even 고정 타임아웃이 최적. (적대자 $d_t=T_t+\varepsilon$)
  - (c) **정확 항등식**: $\mathbb{E}[e(d,T)-e(d,f)]=q[\int_f^T S(x)dx-b(F(T)-F(f))]$. 즉 floor 위로 임계값을 올리는 것이 이득인 정확한 조건은 $\int_f^T S\,dx>b(F(T)-F(f))$ (또는 평균 초과수명 $\mathbb{E}[(d-f)^+]>b\Pr[d>f]$). Corollary: 내부 최적해는 평균 잔여수명 $S(T^*)/f(T^*)=b$; Pareto $S(d)=(b/d)^\alpha$이면 $T^*=\alpha b$, 곡률 $q/(\alpha^{\alpha+1}b)$.
  - 응용: browsing에서 floor가 걸리는 171개 스텝에 항등식 적용 시 예측 $A1-A0=2.453$ mJ = 시뮬레이터 재생 2.453 mJ (정확 일치).
- **Theorem 2 (메모리–후회)**
  - (a) $m$비트 상태(최대 $S=2^m$개 임계값)면 Pareto 환경군($\alpha\in[1.25,2]$) 중 어딘가에서 구간당 평균 후회 $\ge qb/(2048S^2)$, 즉 **$E_{tr}/(2048\cdot4^m)$ mJ/interval**. 증명: 곡률 하한($\ge q/32b$, 수치 최소 0.1314) + 비둘기집(간격 $0.375b/S$) + Taylor.
  - (b) 상계: $S$개 후보 임계값·$n$개 저장 구간의 경험위험 최소화는 $B\sqrt{\ln(S/\delta)/(2n)}$ 이내 (Hoeffding+union bound).
  - 해석: 264 B 코어의 double(53-bit mantissa)은 해상도 병목이 아니며, 실제 병목은 망각 속도(λ)와 모드 구조 — §7의 파레토 실험이 이를 확인.
- **기계 검증** (`tools/theory_verify.py`, SymPy 1.14.0 + NumPy, **10/10 pass**, `theory_verification.json`): symbolic 분기·미분 부호·$T=b$ 값; 20,000 랜덤 플랫폼 하계 검증(최소 마진 $4.0\times10^{-6}$); 200개 랜덤 경험분포 항등식(최대오차 $2.7\times10^{-15}$) + 지수분포 closed form; Pareto 최적·곡률·잔여수명; 곡률 하한 0.1314≥1/32; 비둘기집 상수 $5.49\times10^{-4}\ge1/2048$; $S=2..32$ 랜덤 유한상태 출력집합 1,000/1,000 하계 위반 확인; Hoeffding 해; 웹 트레이스 항등식.

## 2. 264 B C 코어 정밀 검증 · HW/SW 코디자인

- **하드닝** (`src/uatimer.c`): double→정수 캐스팅 전 double 포화(NaN 포함), 반전 설정($t_{min}>T_{max}$) 클램프, 시계 역행 시 idle=0, 절대 데드라인 가산 오버플로 포화. **계약 내 동작은 완전 불변**(기존 960개 캠페인 행이 에너지·지연·전이·비수익 카운트까지 비트 동일; 검증 완료).
- **퍼징** (`tools/core_fuzz.c` + `tools/run_core_fuzz.py`, `-fsanitize=address,undefined -fno-sanitize-recover=all -Wall -Wextra -Werror`): valid 200 스트림 5,000,000 전이 + extreme 200 스트림 2,000,000 전이(전부 2회 재생) = **14,000,000 전이, sanitizer 0건, 불변식 위반 0, 상태 해시 재현 일치**. 하드닝 전 extreme 퍼징이 실제 결함 1건(데드라인 가산 signed overflow)을 적발 → 수정·회귀 테스트 포함.
- **정적 WCET/코드 크기** (clang 22.1.8 via `python3 -m ziglang cc`, 12 빌드, `core_analysis.py`): Cortex-M4 Thumb **-Os 1,256 B / -O1..-O3 1,466 B**, x86-64 **-Os 1,134 B / -O2 1,527 B**; 이벤트 경로 상한 **m4 -O2 268 / -Os 269 instr. + soft-float helper 호출 ≤26**, 만료 경로 38–42 instr., **12빌드 전 함수 사이클 0**. 스택/힙: malloc/free/rand/time 호출 0, 루프 0.
- **호스트 실측** (`measure_overhead.sh` 재실행, AMD EPYC 9R45, clang 22.1.8): state 264 B(80 B mutable), **6.26 ns/event**(LR 4.56, 모드 전환 2.52). ※ r2의 5.58 ns/1,084 B는 다른 호스트·clang 18 값이었음 → 원고 전체를 r3 재측정 값으로 통일.
- **RTOS tickless-idle + radio-tail 래퍼** (신규 `include/rtos_port.h`, `src/rtos_port.c`, host self-test `tools/rtos_port_test.c`, `tests/test_rtos_port.py`): `ua_hw_hooks_t`(원샷 타이머/취소/PMU 저전력 진입/now), `ua_rtos_idle_step`(tail 활성 중 `has_pending`으로 suspend 거부), `ua_apply_radio_tail`(Eq. 8: $T_{be}'$ 재계산·모든 floor 상향). 수치: 모바일 $T_{be}$ 226.7→**467.1 ms**($e_{tail}=E_{tr}$)→1,188.4 ms($4E_{tr}$). **보드(Zephyr/FreeRTOS) 실측 아님**을 명시.

## 3. 공개 비합성 트레이스 2종 (DOI/라이선스 라이브 검증)

1. **ESP32 24 h Nordic PPK2 전류 트레이스** — Zenodo `10.5281/zenodo.25514918` (Ramadan, CC BY 4.0, DataCite 200). 10 ms 샘플 8,640,001행에서 **284개 실제 wake 간격**(303.3–303.9 s)과 **실측 플랫폼 스칼라**: $P_s$=24.8 µW, $P_i$(awake 창 평균)=51.4 mW, $E_{tr}$=1.72 µJ, $\tau_{tr}$=30 ms → $T_{be}$=30 ms. Eq. (7) 시뮬레이터 결과: baseline 4.416×10⁶ mJ 대비 **UATimer 2,138.7 mJ (−99.95%, oracle 2,132.5 대비 +0.29%)**; LR 재무장 +0.01%; fixed-$T_{be}$/슬라이딩/무상각 duty +20.45%; 라벨 없는 EWMA +40,777%.
2. **Indoor LoRaWAN 업링크 수신 트레이스** — Zenodo `10.5281/zenodo.25089841` (Aarif et al., CC BY 4.0, DataCite 200). 50 세션, **43,051개 실제 수신 간격**(30 s 스케줄, p50 30.07 s, p90 36.5 s, 최대 596.9 s; 10.5%가 45 s 초과=손실). 모델 IoT 스칼라 사용(노드 전력 미측정). 결과: baseline 14.48×10⁶ mJ, oracle 9,849 mJ에 대해 **UATimer 10,154 mJ (+3.10%, −99.93% vs baseline)**; **LR 재무장 10,002 mJ (+1.56%)가 UATimer보다 우수**; fixed-$T_{be}$/슬라이딩 +8.45%; EWMA +128,756%.

![묶음 막대: ESP32 UATimer +0.29%, LR +0.01%, fixed/sliding +20.45%; LoRaWAN UATimer +3.10%, LR +1.56%, fixed/sliding +8.45%](figures/r3_public_traces.svg)

<sub>위 1·2항 수치(Eq. (7) 모델 반사실). LR 재무장이 LoRaWAN에서 더 낫다는 부정적 결과 포함.</sub>

- 정직한 한계: ESP32의 에너지 수치는 실측이 아니라 Eqs. (1)/(7) 2-상태 모델의 반사실이며, LoRaWAN 노드는 전력 자체를 측정하지 않았다. **기기 전력 실측은 여전히 0** (§8 프로토콜 유지).

## 4. 강력한 온라인 베이스라인 + 메모리–회귀 파레토

- **신규 베이스라인 `sliding`**: 최근 $W=16$ 구간(32 B, 16-bit ms)에 대해 48개 후보 임계값의 Eq. (7) 경험 에너지를 최소화하는 **오라클-프리 온라인 추정기**(계수·학습·미래정보·라벨 없음). `src/simulate.c`, 캠페인 1,020행(3 workload×20 trace×(16 조건+in-sample tuned 1행)), Holm 대조군 14쌍×3×2 = **84 contrasts** (최소 $p_{\mathrm{Holm}}=1.6\times10^{-4}$).
  - web: **sliding 2,642.7 mJ / 18.2 ms** vs UATimer 2,674.2 mJ / 24.5 ms → sliding이 에너지·지연 모두 우세(차 +31.5 mJ, +1.2%, $p_{\mathrm{Holm}}=0.51$ 무의미). **부정적 결과로 명시**.
  - AR/VR: sliding = fixed-$T_{be}$ 3,264.0 mJ / 3.65 ms, UATimer는 baseline 7,567.0 mJ / **0 ms**(inhibit).
  - sensing: **UATimer 4.9 mJ**, sliding/fixed-$T_{be}$ 6.0 mJ (−18.2%, $p_{\mathrm{Holm}}=0.0034$), LR 재무장 5.4 mJ (−9.7%, 0.0036), spin 66.7 mJ (−92.6%, 0.0033).

![가로 막대: sensing 에너지 UATimer 4.9, LR 재무장 5.4, sliding/fixed 6.0, spin 66.7 mJ](figures/r3_sensing.svg)

<sub>바로 위 sensing 항목.</sub>

- **메모리–회귀 파레토** (`src/memory_regret.c`, `tools/memory_pareto.py`, `sim_memory_pareto.csv`): 후회=Eq. (7) 에너지의 clairvoyant oracle 초과분(% of oracle). 스위트: burst20(웹 캠페인 20), drift20(신규 20 시드, 4-regime 360 이벤트), lorawan50, esp32.

| 정책(상태 B) | burst20 | drift20 | lorawan50 | esp32 |
|---|---|---|---|---|
| floor (0 B) | 31.0 | 19.0 | 8.4 | 20.4 |
| EWMA 16-bit (2 B) | 22.4 | 346.2 | 127,866 | 40,467 |
| hist16 (32 B) | **20.0** | 21.4 | 8.4 | 20.4 |
| win8 (16 B) | 22.5 | **18.3** | 8.4 | 20.4 |
| win128 (256 B) | 20.1 | 19.2 | 8.4 | 20.4 |
| fullpast (무제한, 2n B) | 20.1 | 19.2 | 8.4 | 20.4 |
| **UATimer (80 B mutable)** | 22.3 | 346.9 | **3.1** | **0.3** |

- 발견: (i) 파레토 프런트는 바이트에 대해 단조가 아님(32 B 히스토그램이 정상 burst에서 UATimer보다 낮음; drift에서는 16 B 창이 최고, 큰 창은 망각이 느려 악화). (ii) EWMA 계열은 정밀도(1–8 B)와 무관하게 주기 스트림에서 붕괴(346%–10⁵%). (iii) 주기 공개 트레이스에서 UATimer가 프런트에 오르는 것은 바이트가 아니라 **모드+주기 검증 구조** 덕분. Theorem 2(a)의 해상도 하한은 80 B(640 bit)에서 물리적 에너지 양자보다 한참 아래 → 실제 병목은 망각/구조.

## 5. Before → After 표

| 항목 | r2 (JSA 투고, b3a89e9) | r3 (MICPRO, 3a6aad0) |
|---|---|---|
| 제목/포지셔닝 | "break-even-bounded adaptive idle-timeout policy with a deterministic 264-byte C core" | "competitive regime boundaries, memory-bounded regret and a 264-byte deterministic idle-timeout core for embedded hardware/software co-design" — HW/SW 코디자인 전면 |
| 이론 | Prop. 1(단조성) + 수렴 | **Theorem 1**(경쟁비·하계·레짐 경계 항등식) + **Theorem 2**(메모리–후회) + Corollary; SymPy/수치 10/10 검증 |
| 베이스라인 | LR 재무장/oneshot/floor, spin | + **sliding-window oracle-free**; 84 Holm contrasts |
| 실증 | 합성 960 조건 | 1,020행 + **공개 실측 2종**(ESP32 284 wake·실측 스칼라, LoRaWAN 43,051 간격) |
| 메모리 분석 | 없음 | **0 B–4 KB + 무제한 파레토 실험** + 이론 |
| C 코어 검증 | 단위 테스트 + 정적 12빌드 | + **하드닝(오버플로/NaN/역행/반전설정)** + **14M ASan/UBSan 전이 0건** + 비트 동일 재생 검증 |
| HW 경계 | Linux timerfd/epoll + RTOS 매핑 설명 | + **실제 컴파일·테스트되는 RTOS tickless-idle 훅 + radio-tail 래퍼 API** (호스트만) |
| 호스트 수치 | 5.58 ns, 1,084 B (clang 18) | **6.26 ns, 1,256 B(-Os m4)** (clang 22.1.8, 전면 재측정) |
| PDF | 38쪽, 240w, 6 kw, 31 refs | **56쪽, 239w, 5 kw, 33 refs**, 0 overfull/0 undefined |
| 저널 | Journal of Systems Architecture | **Microprocessors and Microsystems (MICPRO)**, EiC Eugenio Villar, Subscription ₩0 |

## 6. 검증 실행 결과 (모두 통과)

| 검사 | 결과 |
|---|---|
| `./build/uatimer_test` (C 단위 테스트) | `ALL TESTS PASSED (0 failures)` |
| `python3 -m unittest discover -s tests` | 5/5 OK (신규 `test_rtos_port` 포함) |
| `python3 -m unittest discover -s tools/hw_bench/tests` | 16/16 OK |
| `tools/verify_profiles.py` / `verify_tail_delay.py` / `verify_amort_jitter.py` | OK (36 cells, 1020 runs; 7 levels) |
| `tools/verify_core_analysis.py` | 12 builds, 95 function rows, 48 path rows, zero cycles, deterministic |
| `tools/verify_robustness.py` / `verify_adversarial.py` | OK (75+240 rows; 980 rows, 140 traces) |
| `tools/hw_bench/verify_os_testbed.py` | OK (54-run Linux timer testbed, r2 실측 유지) |
| `tools/theory_verify.py` | **10/10 pass** |
| `tools/run_core_fuzz.py 5000000 2000000` | valid 10,000,000 + extreme 4,000,000 실행 전이, **0 violations**, ASan/UBSan clean |
| `tools/check_pdf_layout.py --single-column --max-pages 60` | layout ok, 56 pages |
| `tools/check_submission_pdf.py` | all_pass=true (239w, 5kw, 5 bullets 72/71/72/70/72, Samsung 0, gmail 0, 0 overfull, 0 undefined, 33 refs) |
| 재현성 | 캠페인 구(old) 조건 960행 전부 r2 커밋 값과 **비트 동일**; 신규 조건 `sliding`만 추가 |

## 7. 남은 정직한 한계 (원고 Limitations·§8에 그대로 기재)

- **기기 전력·무선 tail 실측 없음**: 모든 에너지/지연 수치는 Eq. (7) 시뮬레이터 출력. ESP32 트레이스도 시간·스칼라만 실측이고 UATimer 에너지는 반사실; LoRaWAN 노드 전력은 미측정(모델 스칼라). 실측 프로토콜(§8)은 명세만, 미실행.
- **Cortex-M4 수치는 정적 컴파일러 산출물**(클럭 사이클/보드 실측 아님); 호스트 6.26 ns는 콜백 비활성 x86-64 측정.
- **RTOS 래퍼는 호스트 컴파일·자체 테스트만**, Zephyr/FreeRTOS 보드 미실행.
- **부정적 결과**: browsing에서 sliding-window가 UATimer를 에너지·지연 모두 앞섬; LoRaWAN에서 LR 재무장이 oracle에 더 근접(+1.56% vs +3.10%); drift/주기 스트림에서 balanced 라벨의 UATimer는 붕괴(346%); 메모리 파레토는 바이트 단조 아님; tuned-static(1 ms)은 browsing에서 UATimer보다 11.7% 저렴(120 ms 지연).
- **모델링 회계 미세 불일치 명시**: Eq. (1) $T_{be}$는 Eq. (7)의 $b$와 $P_s\tau_{tr}/q$만큼 다름(web −14.4 ms, sensing −0.07 ms, AR/VR +54 ms, ESP32 +30 ms). 정리는 $b$, 시뮬레이터 표는 Eq. (1) $T_{be}$ 관행을 유지하며 원고 §4에 명시.
- **미완**: 논문이 제안한 결합 정책(모드 구조 + sliding-window 추정기)은 future work; 이론의 기계 검증은 유한 샘플 반증탐색이며 모든 수열에 대한 형식 증명기(Coq/Lean 등)는 아님.

## 8. 산출물 (저장소 `origin/main`, r3 반영)

- 원고: `paper/main.tex`, `paper/main.pdf`, `paper/table_*.tex`, `paper/references.bib`
- MICPRO 패키징: `paper/cover_letter_micpro.md`, `paper/highlights_micpro.txt`, `paper/SUBMISSION_METADATA_micpro.md`
- 신규 도구/코드: `tools/theory_verify.py`, `tools/core_fuzz.c`, `tools/run_core_fuzz.py`, `src/rtos_port.c`, `include/rtos_port.h`, `tools/rtos_port_test.c`, `tests/test_rtos_port.py`, `src/memory_regret.c`, `tools/memory_pareto.py`, `tools/make_memory_table.py`, `tools/extract_public_traces.py`, `tools/public_trace_eval.py`, `tools/check_submission_pdf.py`, `config/sim_public_esp32.cfg`
- 공개 트레이스 유래: `traces/public/`(52 파일: 51 trace + index.csv), `traces/memory/`(20 drift), `data/public_traces/`(SOURCES.json, ESP32 간격 CSV)
- 결과: `results/theory_verification.json`, `results/core_fuzz.json`, `results/public_esp32_scalars.json`, `results/public_traces_summary.json`, `results/sim_public_traces.csv`, `results/sim_public_runs.csv`, `results/sim_memory_pareto.csv`, `results/sim_memory_runs.csv`, `results/pdf_submission_check.json`, `results/core_flags.csv`, `results/overhead.csv`, `results/sim_summary.csv`, `results/sim_runs.csv`
- 제출 체크리스트: `MICPRO_SUBMISSION_CHECKLIST_20270102.md` (포털 초록 199단어, 키워드 5, Highlights, 파일 해시, elsarticle 규정 확인)
