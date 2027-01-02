# UATimer r5 — MICPRO 하드웨어 검증 격상(P&R·STA·Cortex-M4 실행·2차 실측 파형) 요약 · 2027-01-02

- **대상 저장소**: `leemgs/uatimer`, branch `main`, r4 기준 커밋 `5984bd8`
- **타겟 저널**: Elsevier *Microprocessors and Microsystems* (MICPRO, ISSN 0141-9331) — Subscription(₩0) 경로
- **윤리 원칙**: `$0` 무료·공개 도구와 공개 CC-BY 데이터만 사용, 조작·허위·과장 0건. 실물 보드·실측 전력 없음. P&R/STA는 도구 출력(8k 타이밍 모델)으로, Cortex-M4는 QEMU 명령어셋 에뮬레이션 실행으로, 실측 파형은 공개 PPK2 샘플 적산으로 정확히 구분해 라벨링했다. 부정적 결과(balanced 라벨 UATimer 198% 초과)를 그대로 기재했다.
- **소속·이메일**: `Geunsik Lim` / `Sungkyunkwan University` / `leemgs@g.skku.edu` 전용 (`Samsung`·`gmail` 0건).

## 0. 한 줄 요지

r4의 최대 한계였던 “RTL은 합성 셀 수만, P&R·타이밍 없음”, “Cortex-M4는 정적 컴파일 산출물만”, “실측 파형은 주기적 ESP32 1종뿐”을 세 갈래로 메웠다. ① nextpnr-ice40 0.7 + icetime으로 **실제 배치·배선과 정적 타이밍**(iCE40 HX8K CT256 모델, 1,267 LC, $F_{\max}$ 38.55–40.46 MHz, 임계 경로 24.72–25.94 ns)을 산출하고 ABC gate-equivalent(4,002 2입력 게이트 + 501 FF)를 추가했다. ② **arm-none-eabi-gcc 14.2.1**로 코어·RTOS 포트를 Cortex-M4용으로 빌드하고 **QEMU MPS2-AN386**에서 400개 이벤트 워크로드를 실행해 x86-64 호스트와 **비트 동일** 출력(다이제스트 `48bb5ab4179ec6d7`)을 확인했으며 `-fstack-usage` 정적 스택(이벤트 경로 120/128 B)과 실행 시 스택 하이워터마크(**116 B**)를 측정했다. ③ Zenodo 24407093(CC BY 4.0)의 **nRF9151 LTE-M CoAP Block1 6스윕 PPK2 1 ms 실측 파형**(60 전송, 54 비주기 갭, 2.0 M 샘플)을 새로 추출·재생해, duty 라벨에서는 oracle +0.02% 이지만 balanced 라벨에서는 **oracle +198%** 라는 부정적 결과를 정직하게 보고했다. 원고는 r4 37쪽 → r5 **40쪽**(초록 198단어 p.1 완결, 표 21, 그림 2, 참고문헌 36).

## 1. r4 → r5 Before / After

| 항목 | r4 (`5984bd8`) | r5 |
|---|---|---|
| 원고 쪽수 / 표 / 그림 / 참고문헌 | 37쪽 / 18표 / 2그림 / 36 | **40쪽 / 21표 / 2그림 / 36** |
| 초록 | 199단어, p.1 완결 | **198단어, p.1 완결** |
| RTL 검증 | iverilog 비트동일 10,897 명령, yosys 합성(920 LUT4/504 FF/417 carry)만 | + **nextpnr-ice40 P&R·STA**: 1,267 LC(7,680의 16.5%), 135/256 SB_IO, 6/8 SB_GB, **$F_{\max}$ 38.55–40.46 MHz(5 seed, 평균 39.91)**, 임계 경로 **24.72–25.94 ns**, icetime 교차검증 40.24 MHz/24.85 ns/94 levels, 비트스트림 135,100 B |
| UP5K 적합성 | LUT4 17.4% | LUT4 17.4%, pack 시 LC 1,267/5,280(**24.0%**); 인터페이스 135비트 > UP5K SB_IO 96개 → P&R은 8k 다이(HX8K CT256, chipdb-8k)에서 수행함을 명시 |
| Gate-equivalent | 없음 | ABC `-g cmos2`: **NAND2 1,836 + NOR2 1,467 + INV 699 = 4,002 2입력 게이트 + 501 FF** (기술 독립 참고치) |
| 이벤트 지연 | 79주기 @ 가정 16 MHz = 4.9 µs | 79주기 = **4.94 µs@16 MHz, 3.29 µs@24 MHz** (타이밍 클로즈), 48 MHz는 미클로즈(명목 1.65 µs, 파이프라이닝 필요) |
| 전력 추정 | 없음 | **없음(정직)**: 가용 도구 체인에 전력 모델이 없어 추정치를 넣지 않음 |
| Cortex-M4 빌드 | clang ziglang 정적 산출물 12빌드(1,256–1,466 B) | + **arm-none-eabi-gcc 14.2.1**: 코어 `.text` 1,080 B(`-Os`)/1,220 B(`-O2`)+`.rodata` 128 B, `.data`/`.bss` 0; RTOS 포트 476/500 B; 베어메탈 이미지 9,048/10,496 B(+8 data, 532/536 bss) |
| 스택 | 정적 프레임 합산만(≤92 B, ziglang 기반) | **-fstack-usage**: 이벤트 경로 **120 B(`-Os`)/128 B(`-O2`)**, expiry/RTOS 경로 56 B, libgcc soft-float helper leaf ≤16 B; **QEMU 실행 워터마크 116 B** (0xA5 페인트) |
| ARM 실행 | 없음 | **QEMU MPS2-AN386(Cortex-M4) 400 스텝 실행** → 호스트와 **비트 동일**(405줄, FNV-1a `48bb5ab4179ec6d7`), 4모드·amortized 0임계 22스텝·suspend 193·radio-tail veto 111 포함 |
| 실측 파형 | ESP32 PPK2 24 h(10 ms, 283 갭, 주기 303.6 s) 1종 | + **nRF9151 LTE-M CoAP Block1**(1 ms, 6스윕, 60 전송, **54 비주기 갭** 7.24–94.11 s, 중앙 29.60 s, 2,001,521 샘플) |
| 2차 파형 스칼라 | — | P_awake **146.8609 mW**(D0 60창 중앙전류 36,715.2 µA; D2 통신창만 38,091 µA/152.3641 mW), P_sleep **2.9214 mW**(갭 중앙 730.4 µA), E_tr **1.4767 mJ**(평균, 중앙 0.8322, 최대 5.0662), τ_tr≤3 ms, **T_be=11 ms** |
| 2차 파형 재생 | — | oracle 53,861.5 mJ(=측정 갭 적산): **UATimer(duty) 53,849.6(−0.02%)**, fixed T_be 53,849.6, sliding 53,849.6, LR re-arming 55,131.5(+2.36%), spin 55,498.0(+3.04%), **UATimer(balanced) 160,520.1(+198.02%, 26/54 suspend)**, fixed 10 s 113,532.1(+110.79%), LR+floor 194,729.4(+261.54%), A0 EWMA 160,520.1, baseline 210,062.5 |
| 파형 vs 2상태 모델 | ESP32 최대 +1.33% | nRF9151: oracle 행 **+1,164.84%** — 54갭 중 4갭(23,106.9 mJ/53,861.5 mJ)이 측정상 connected 상태(중앙 32.7 mA 2갭, 6.8–7.7 mA 2갭)여서 Eq.(12)의 P_sleep 가정과 크게 다름. 전 정책 동일하게 측정 적분으로 청구 |
| 감도 | — | P_awake를 D0 창 평균 113.9242 mW로 바꿔도 순위 불변(balanced +145.60%) |
| 도구(신규) | — | `tools/pnr_verify.py`, `tools/arm_qemu_verify.py`, `tools/arm_fw/{linker_mps2_an386.ld,startup.c,harness.c}`, `tools/extract_public_waveform_nrf9151.py`, `tools/waveform_replay_nrf9151.py` |
| 데이터(신규) | — | `config/sim_public_nrf9151.cfg`, `traces/public/nrf9151_coap_block1.trace`, `data/public_traces/nrf9151_coap_block1_gaps.csv`, `data/public_traces/SOURCES.json` 항목 |
| 산출물(신규) | — | `results/pnr_flow.json`, `pnr_timing.csv`, `table_pnr.tex`, `arm_qemu_verification.json`, `arm_memmap.csv`, `arm_stack_usage.csv`, `table_arm.tex`, `public_nrf9151_scalars.json`, `waveform_replay_nrf9151.csv/.json`, `table_waveform_replay_nrf9151.tex` |


![분기 막대: oracle 대비 UATimer duty −0.02%, LR re-arming +2.36%, spin +3.04%, fixed 10 s +110.79%, UATimer balanced +198.02%, LR+floor +261.54%](figures/r5_nrf9151_replay.svg)

<sub>위 표 “2차 파형 재생” 행. fixed T_be·sliding의 −0.02%는 같은 에너지 53,849.6 mJ에서 산출. 부정적 결과(balanced +198%)를 그대로 표시.</sub>


![불릿: HX8K LC 16.5%, UP5K LC 24.0%, UP5K LUT4 17.4%, HX8K SB_IO 52.7%](figures/r5_fpga_util.svg)

<sub>위 표 RTL 검증·UP5K 적합성 행. SB_IO 비율은 135/256에서 산출.</sub>

## 2. 환경 도구 (모두 ₩0, 오프라인, Debian trixie .deb를 워크스페이스에 추출)

| 도구 | 버전 | 용도 | 비고 |
|---|---|---|---|
| yosys | 0.52 | synth_ice40, generic, `abc -g cmos2` | 기존(r4) |
| iverilog / vvp | 12.0 | RTL 테스트벤치 | 기존(r4) |
| nextpnr-ice40 | 0.7-1+b2 | P&R (up5k pack-only, hx8k ct256 P&R) | 신규. Debian 빌드가 chipdb 경로 `/usr/share/nextpnr/`를 하드코딩 → 쓰기 불가 환경이라 바이너리 문자열을 `/workspace/.eda/`(chipdb 심링크)로 패치해 사용(재현 시 일반 설치면 불필요) |
| fpga-icestorm (+chipdb) | 0~20250207 | icepack, icetime | 신규 |
| arm-none-eabi-gcc / binutils | 14.2.1 / 2.44 | Cortex-M4 오브젝트·ELF·.su | 신규 |
| qemu-system-arm | 10.0.13 | `-M mps2-an386 -cpu cortex-m4 -semihosting` | 신규 |
| 미사용 | verilator 5.032, opensta | 설치 가능하나 미사용(iCE40 STA는 nextpnr+icetime으로 충분) | — |

## 3. 새 수치의 출처(스크립트 → 산출물)

1. `python3 tools/pnr_verify.py` → `results/pnr_flow.json`, `pnr_timing.csv`, `table_pnr.tex` (build/pnr/에 yosys 로그, nextpnr report 5개, asc, bin, icetime.rpt).
2. `python3 tools/arm_qemu_verify.py` → `results/arm_qemu_verification.json`, `arm_memmap.csv`, `arm_stack_usage.csv`, `table_arm.tex` (build/arm/에 ELF, .su, QEMU/호스트 출력).
3. `python3 tools/extract_public_waveform_nrf9151.py --zip CoAP_Block1_Size_and_Encoding_6_Sweeps.zip` → `results/public_nrf9151_scalars.json`, trace, cfg, gaps CSV, SOURCES.json, npz(`/workspace/tmp/uatimer-r5/nrf9151_sweeps.npz`).
4. `python3 tools/waveform_replay_nrf9151.py` → `results/waveform_replay_nrf9151.{csv,json}`, `table_waveform_replay_nrf9151.tex`.
5. 원고 r5: Abstract/§1 기여·Table 1 3행 추가, §5.5 끝 문장 정정 및 **§5.6(P&R/STA, Table 8)·§5.7(Cortex-M4, Table 9)** 신설, §5.2/§5.3 캡션·문장의 “host-tested only” 정정, **§7.7(2차 파형, Table 18)** 신설, §7.2·§7.3·§7.5·§8·Data availability 동기화.

## 4. 데이터 추출 규칙(재현 가능)

- Zenodo 24407093 레코드의 `CoAP_Block1_Size_and_Encoding_6_Sweeps.zip` (SHA-256 `e31ff70db69c21e3bac9a40813eae6a5e9d620e3fcfe2cd9ecf5123368f538a9`, CC BY 4.0) 6개 PPK CSV(1 ms 샘플)와 6개 수신측 CSV(각 10전송 status=ok)를 사용.
- GPIO 문자열 D0–D2는 X/− 문자를 직전 유효상태로 유지(레코드 방법론 문서에 근거).
- 각 스윕 시작의 D2→D1→D0 ~50 ms 식별 펄스(방법론 Fig. 3)는 전송에서 제외. 스윕 2·3·6에는 식별 펄스 앞에 중단된 초기 시도(D0 1.4–4.3 s)가 있어 함께 제외 → 스윕당 정확히 10전송, 총 60전송·54갭 확인(수신 CSV 10행과 일치).
- 갭 = D0 하강 → 다음 D0 상승(ms). D0 창 내부는 활성창(모든 정책 공통, 표에서 제외; 합 46,700.9 mJ), 갭은 측정 1 ms 샘플 적분(합 53,861.5 mJ).
- 카운터팩추얼은 ① D0 종료 후 awake wait를 측정 plateau P_awake로 청구, ② LR 재진입 초과분을 측정 E_tr로 청구 두 가지뿐이며 JSON/표에 라벨링.

## 5. 남은 정직한 한계 (원고 Limitations·§7.3에 기재)

- **실물 보드 실측 0**: P&R/STA는 HX8K CT256 chipdb 타이밍 모델(UP5K는 SB_IO 96<135로 핀 배치 불가), QEMU는 명령어셋 에뮬레이션(사이클/전력 미주장), 전력 추정 없음.
- **48 MHz 미클로즈**: $F_{\max}$ 38.55–40.46 MHz. 48 MHz를 쓰려면 파이프라이닝 필요.
- **2차 파형의 부정 결과**: balanced 라벨 UATimer는 54갭 중 26개만 suspend, oracle +198%(3.0×). duty 라벨은 −0.02%. 컨텍스트 라벨이 결과를 지배함을 실측으로 확인.
- **측정 파형 성격**: nRF9151 값은 Thingy:91 X 보드 포함 whole-device 공급 전류(모뎀 단독 아님), 4.0 V. 54갭 중 4갭은 측정상 connected 상태가 지속되어 2상태 모델과 +1,165% 괴리(전 정책 동일 청구). P_awake(중앙 plateau 146.86 mW) 대신 D0 창 평균(113.92 mW)을 써도 순위 불변.
- **LR은 여전히 in-sample 적합**, sliding은 online, 지연은 wake-up 지연만. 실측 갭 재생은 ESP32·nRF9151 두 종이며 nRF9151 갭 수는 54개로 작음.

## 6. 검증 실행 결과 (전부 통과)

| 검사 | 결과 |
|---|---|
| `./build/uatimer_test` | ALL TESTS PASSED (0 failures) |
| `python3 -m unittest discover -s tests` | 5/5 OK |
| `python3 -m unittest discover -s tools/hw_bench/tests` | 16/16 OK |
| `tools/theory_verify.py` | 12/12 passed |
| `tools/verify_core_analysis.py` | 12 builds, 95 function rows, 48 path rows, zero cycles, deterministic |
| `tools/verify_tail_delay.py`, `verify_robustness.py`, `verify_adversarial.py`, `verify_profiles.py`, `verify_amort_jitter.py` | 전부 재현 일치 |
| `tools/rtl_verify.py` | 비트동일 10,897 명령, 99.9929%/70,671, 920 LUT4/504 FF/417 carry |
| `tools/pnr_verify.py` | 5 seed P&R 성공, Fmax 38.55–40.46 MHz, icetime OK |
| `tools/arm_qemu_verify.py` | ALL BIT-EXACT TRUE (Os/O2 모두), watermark 116 B |
| `tools/waveform_replay.py` (ESP32) | 동일 결과 재현 (oracle 2,123.6 mJ, UATimer +0.29%) |
| `tools/waveform_replay_nrf9151.py` | 재생 완료, 부정 결과 포함 표 생성 |
| `tools/reference_live_audit.py` | 35/36 verified, 0 need check (barlow1965reliability은 DOI 없는 서적) |
| `tools/check_submission_pdf.py` | all_pass=true: 40p, 198w, 3kw, 5 bullets ≤85, 36 refs, Samsung 0/gmail 0, overfull 0, undefined 0 |
| `tools/check_pdf_layout.py --single-column --max-pages 40` | 40 pages (limit 40), layout ok |
| PDF 빌드 | pdflatex + bibtex + pdflatex×2, 오류 0 |
