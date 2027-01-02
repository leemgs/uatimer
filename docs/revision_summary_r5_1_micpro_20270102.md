# UATimer r5.1 — MICPRO r5 모의 재심사 지적 정정·재빌드 요약 · 2027-01-02

- **대상 저장소**: `leemgs/uatimer`, branch `main`, r5 기준 커밋 `4892e02`, 그리고 그 뒤에 `origin/main`에 올라온 참고문헌 라이브 감사 커밋 `1b66a46`(Arm 매뉴얼 판·연도 정정, 제목·성씨 brace 보호, 인용 문장 3곳 정합, Open Library Barlow 검증)을 rebase로 통합한 상태를 기준으로 한다. 통합 후 `main.tex`·`references.bib` 모두 유지하고 PDF를 다시 빌드했다.
- **재심사 문서**: `downloads/uatimer-micpro-20270102-r5/review_micpro_r5_20270102.md` — Overall 3.0 (Major Revision), 판정 **Hold(조건부)**: 신규 실험 없이 텍스트·증명 오류만 고쳐 재빌드.
- **윤리 원칙**: `$0`, 신규 실험 0건, 조작 0건. 포털 클릭·메일 발송·Dropbox 수정 없음. 소속·이메일은 `Sungkyunkwan University` / `leemgs@g.skku.edu` 전용(`Samsung`·`gmail` 0건).
- **한 줄 요지**: Theorem 2(a) 증명의 곡률 하한 오류(0.1314 → 실제 0.03285)와 부호 오류를 고치고 상수를 증명 가능한 **1/512**로 낮춰 정리를 참인 형태로 재진술했으며(`b ≤ T_be` 가정 명시), Corollary 1에 `T ≥ b` 한정을 추가했다. p.28 1000배 지수 오타·백분율, 중복 문단, 초록 문구, 이중 마침표, Table 7/9/21 표기, 커버레터 첫 문단을 정정하고 40쪽 PDF를 재빌드해 `origin/main`에 푸시했다.

## 0. 왜 상수를 1/128 → 1/512로 낮췄는가 (정직성)

- r5의 곡률식은 `tools/theory_verify.py`에서 `(b/T)^{α+2}` 대신 `(b/T)^{α}`를 써서 `(b/T)^2` 인자가 빠져 있었고, 그래서 최솟값을 **0.13139 q/b**로 계산했다. 실제 Pareto `S=(b/d)^α`의 `C''(T)/q = α(b/T)^{α+2}((α+1)−T/b)/b`이고 `[b,2b]×[1.25,2]` 최솟값은 **0.0328475 q/b** (`α=1.25, T=2b`, 정확히 `(5/16)·2^{−13/4}`)다. SymPy로 `d/dT C'(T)`와 닫힌식이 일치함을 확인했다.
- 이 실제 하한으로 Taylor 단계는 `½·0.0328475·(0.375 b/S)^2 = 0.002310 qb/S² ≥ qb/(512 S²)` (`1/512 = 0.001953`, 여유 1.18×)까지 증명된다. `1/128 = 0.007813`은 증명되지 않는다.
- 독립 모의 재심사는 “명제 자체는 최악 초과분이 하계의 1.14–1.37배로 수치적으로 견딘다”고 보았지만, 우리는 **증명한 것만 주장**한다. 따라서 r5의 “16배 개선(1/128)”은 “r3/r4 1/2048의 4배(1/512)”로 낮춰 기재했다.
- `b ≤ T_be` 가정(아래 N1)은 AR/VR(`120 ms` vs `b=66 ms`)과 ESP32 공개 노드(`30 ms` vs `0.0335 ms`)에서 성립하고, web(`0.94b`)·sensing(`0.97b`)은 바닥이 `b` 직하라 성립하지 않는다. 원고는 이 두 설정에서 part (a)를 주장하지 않음을 명시했다.


![막대: 1/2048=0.488, 1/512=1.953, 1/128=7.813 (×10⁻³), 증명된 계수 2.310 점선](figures/r5_1_constant.svg)

<sub>점선 아래 상수만 증명됨: 1/512는 여유 1.18×, r5의 1/128은 증명되지 않음.</sub>


![가로 막대: r5 곡률 하한 0.1314 vs 정정값 0.03285](figures/r5_1_curvature.svg)

<sub>r5는 (b/T)^2 인자가 빠진 식으로 계산했음.</sub>

## 1. 체크리스트 Before / After

| # | 위치 | r5 (4892e02) | r5.1 |
|---|---|---|---|
| N1-곡률 | §4 Theorem 2(a) 증명, Table 4 T2a-1 | `C''_α(T) ≥ q/(8b) (exact minimum 0.1314 q/b)` | `C''_α(T) = αq(b/T)^{α+2}((α+1)−T/b)/b ≥ c_min q/b`, `c_min=(5/16)2^{−13/4}=0.03285` (`α=1.25, T=2b`); `T=2b`·`α=1.25`가 최소임을 미분으로 증명; T2a-1 = `(5/16)2^{−13/4}=0.03285` (0.1314 삭제) |
| N1-상수 | §4 Box, Table 4 T2a-2, §1 기여, Table 1 #7, Abstract, Conclusion | `qb/(128S²)`, `E_tr/(128·4^m) mJ`, “16 times the earlier 1/2048”, `m≤13`, T2a-2 `0.008789≥0.007813` | `qb/(512S²)`, `E_tr/(512·4^m) mJ`, “four times the earlier 1/2048”, `m≤11`, T2a-2 `½·0.03285·0.375² vs 1/512 → 0.002310≥0.001953` |
| N1-θ*<b 부호 | §4 Theorem 2(a) 증명 | `C(θ*)−C(T*) ≥ ½(q/8b)u² + qv … (linear term minimised at v=0)` (부호 반대) | 가정 `b≤T_be`로 `Θ'⊂[b,2b]` → `θ*<b` 분기 자체가 불가능하도록 정리. 괄호 주석으로 `(0,b)`에서 `S=1, f_T=0, C'=q>0, C(b−v)=C(b)−qv`(즉 −qv)임을 명기 |
| N1-Tbe 가정 | Theorem 2 문장 | `Assume [b,2b] ⊆ [T_be,T_max]` (T_be<b 허용 → `C(T_be)−C(T*_α)<0` 가능) | `Assume b ≤ T_be and 2b ≤ T_max`; 직후 문단에 AR/VR·ESP32는 충족, web 0.94b·sensing 0.97b는 미충족이라 part (a)를 `T_be≥b`에서만 주장함을 기재. Abstract·§1 기여·Conclusion·Table 1에도 “when T_be≥b” 병기 |
| N1-검사 | `tools/theory_verify.py`, `results/theory_verification.json` | T2a-curvature-floor `0.13139 >= 1/8`; bound `qb/(128S²)`; `m_max=13` | 곡률식 `(b/T)^{α+2}`로 수정 + `sp.diff(C'(T)/q)`와 닫힌식 symbolic 일치 확인 추가; `cmin=0.032848=(5/16)2^{-13/4}`; `coeff=0.002310 ≥ 1/512`; 반례 탐색·Monte-Carlo bound `1/512`; `m_max=11`; **12/12 pass**, min slack `9.846e-4 qb` |
| m5 (N8) | Corollary 1 문장·증명 | “the unique minimizer is T*=αb” (한정 없음) | “the unique minimizer **over T≥b** is T*=αb”; 증명에 `T<b`면 `C'=q>0`이라 `T≥b` 최적이 정리라는 설명 추가 |
| m1 (N2) | §7.5 LoRaWAN p.28 | `against 14.48 × 10^3 mJ (baseline)` | `against 14.48 × 10^6 mJ (baseline)` (Table 16 `14,480,567.1 mJ`와 일치) |
| m2 (N3) | §7.6 ESP32 파형 p.28 | `76.39 J (97.3% of the 78.79 J)` | `76.39 J (96.95% of the 78.79 J)` |
| m3 (N5) | pp.25·27 중복 문단 | “Break-even misspecification” 끝과 “Hyperparameters” 첫머리에 λ/α·±5% 지터 문장이 거의 그대로 두 번 | “Break-even misspecification” 끝의 중복 두 문장 삭제; “Hyperparameters” 절에만 유지(정보 손실 0: 4.1%, 2,674.2–2,784.5 mJ, 지연 15.2–35.8 ms, λ=0.5 최저, 1.7%, 5.5 mJ, 5.96–6.02 mJ 전부 유지) |
| m4 (N6) | Abstract | `machine checks and 14 million sanitizer transitions verify both` | `twelve symbolic and numerical checks verify the algebra and 14 million sanitizer transitions verify implementation invariants` |
| m4 (N7) | Abstract | `no device power was measured.` | `no device power of our own was measured.` (초록 198→210단어, ≤250, p.1 완결 유지) |
| m6 (N4) | §7.7 nRF9151 | `T_be = 11 ms.` | `T_be = 11 ms (the ceiling of the 10.198 ms Eq. (1) value; results/public_nrf9151_scalars.json lists both the raw and rounded values).` |
| m6 (N9) | §5.7 문장, Table 9 | `56 B on the expiry path`; 표 “Static stack: event / expiry path” | `56 B on the RTOS expiry path, which is the 40 B ua_rtos_idle_step frame plus the 16 B ua_on_expiry frame of the core itself`; 표 라벨 “event / RTOS expiry path”; Table 9 캡션에 56 B = 40 B + 16 B 분해 명기 (`arm_qemu_verify.py` 생성기와 `table_arm.tex` 동시 수정) |
| m7 (N9) | Table 1 #2 | `Tables 12, 11` | `Tables 11, 12` (`\ref{tab:oracle}, \ref{tab:ablation}` 순) |
| m7 (N9) | Table 7 | `Cycles per event (RTL FSM) 79–79` | `79` (`rtl_verify.py` 생성기가 min==max면 단일값 출력) |
| m7 (N9) | Table 21 (%) 열 | Sensing/balanced 행에 `×1152`가 % 열에 혼입 | `+115,111.3` (% 단위; 비율 1152× = 1+115,111.3/100). `make_jsa_tables.py` 수정, 나머지 행(`+7.0`, `-56.9`)은 불변 |
| m7 (N9) | 이중 마침표 7곳 | `\paragraph{…letter.}` 등 제목 끝 마침표 + elsarticle이 자동 부가하는 마침표 → 인쇄 “letter..”, “break-even time..” 등 | 7개 `\paragraph` 제목의 수동 마침표 제거(클래스가 자동 부가) → 인쇄는 단일 마침표. PDF 추출 `..` 0건 확인 |
| m8 (N9) | 커버레터 첫 문단 | `and a host-tested tickless-idle plus radio-tail wrapper` | `and a tickless-idle plus radio-tail wrapper that is host-tested and executed on the emulated Cortex-M4`; 제목 `r5.1`, 항목 4에 Theorem 2 정확 상수·`T_be≥b`·theory_verify 패키지 동봉 기술 추가, 초록 210단어로 갱신 |
| m9 | §7.3 | `stays within 8.2% on browsing … and 5.6% on sensing` | `stays within 8.2% of its nominal (s=1) value on browsing … and 4.7% on sensing` (CSV 재계산: web 8.19%, sensing 4.71%) |
| m7 보론 | `results/table_memory.tex` 주석 | `MODELED Eq. (7) output` (구 번호, PDF 미출력 주석) | `MODELED Eq. (13) output` (`make_memory_table.py` 포함) |

## 2. 수정 파일

- 원고·문서: `paper/main.tex`(본문·Table 4·Table 9 캡션·초록), `paper/main.pdf`(40쪽, 549,357 B, SHA-256 `bf33ba9e9f7f333c235148853f9115d5cef6aeb5d4f88b4bb39aa989b5958af4`), `paper/cover_letter_micpro.md`, `paper/highlights_micpro.txt`, `paper/SUBMISSION_METADATA_micpro.md`, `paper/table_jsa_context.tex` (참고문헌 감사 커밋 `1b66a46`이 바꾼 `paper/references.bib`·`paper/main.tex` 3문장·`results/reference_live_audit_r4.json`·`tools/reference_live_audit.py`도 그대로 포함)
- 표·결과: `results/theory_verification.json`(재실행), `results/table_arm.tex`, `results/table_rtl.tex`, `results/table_memory.tex`(주석), `results/pdf_submission_check.json`(게이트 재실행), `results/reproducibility_manifest.json`(97파일 재해시)
- 도구: `tools/theory_verify.py`(곡률식·상수·symbolic 검사), `tools/arm_qemu_verify.py`(Table 9 라벨), `tools/rtl_verify.py`(79 단일값), `tools/make_jsa_tables.py`(Table 21 % 열), `tools/make_memory_table.py`(주석), `tools/build_manifest.py`(note r5.1)

## 3. 재현 검증 (생성기 수정이 산출물과 일치하는지)

| 실행 | 결과 |
|---|---|
| `python3 tools/theory_verify.py` | **12/12 pass**; `T2a-curvature-floor` symbolic d/dT 일치 True, `min = 0.032848 = (5/16)2^-13/4`; `T2a-pigeonhole-constant 0.002310 ≥ 1/512`; `1000/1000` counterexample, min slack `9.846e-04 qb`; `T2a-regret-montecarlo` bound `1/512` |
| `python3 tools/rtl_verify.py` (EDA env) | 재실행 결과 `rtl_verification.json` 완전 동일, `table_rtl.tex`는 `79–79 → 79` 한 줄만 변화 |
| `python3 tools/arm_qemu_verify.py` (EDA env) | `ALL BIT-EXACT: True`, `arm_qemu_verification.json` 완전 동일, `table_arm.tex`는 라벨 한 줄만 변화 |
| `python3 tools/make_jsa_tables.py` | 5개 표 재생성, `table_jsa_context.tex`만 `+115,111.3`으로 변화 (나머지 4개 동일) |
| `./build/uatimer_test`, `python3 -m unittest discover -s tests` | `ALL TESTS PASSED (0 failures)`, `Ran 5 tests … OK` |
| `python3 tools/check_submission_pdf.py` | `all_pass: true` — 40쪽, 초록 210단어, 키워드 3, Highlights `[74,72,73,73,75]` (≤85), `Samsung` 0 / `gmail` 0 / `Sungkyunkwan` 1 / `leemgs@g.skku.edu` 1, undefined 0, overfull 0, LaTeX error 0, 참고문헌 36 |
| `python3 tools/check_pdf_layout.py paper/main.pdf --single-column --max-pages 40` | `pages: 40 (limit 40)`, `layout ok: every object inside the print area` |
| PDF 빌드 | pdflatex + bibtex + pdflatex ×2, 오류 0, 40쪽, 0 overfull, 0 undefined (참고문헌 감사 `1b66a46` 통합 후 재빌드) |
| `python3 tools/build_manifest.py` | 97 files hashed, 0 missing |

## 4. 하지 않은 것 (제약)

- 신규 실험·실보드 측정·P&R/QEMU/퍼징 재실행(원 r5 산출물 그대로 사용, 표 라벨 확인용 `rtl_verify`/`arm_qemu_verify`만 재실행하여 동일 재현 확인), 포털 Transfer/Submit/Decline 클릭, 메일 발송, Dropbox 수정 — 전부 없음.
- 모의 재심사의 M2(자체 기기 전력·보드 실측 0), M3(참신성) 및 선택 권장 항목(Cortex-M4 실보드 1건, `tuned static` 원자료 행 추가)은 신규 실험·데이터가 필요해 이번 범위에서 제외. 원고의 정직한 한계 표기는 그대로 유지.
- 패키지에는 재심사 권고대로 `tools/theory_verify.py`와 그것이 읽는 `config/sim_{web,arvr,sensing}.cfg`, `traces/campaign/web_r01..r20.trace`를 포함해 패키지 안에서 바로 실행 가능하게 했다.
