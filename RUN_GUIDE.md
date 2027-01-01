# 실행 가이드 (복사/붙여넣기)

이 저장소에서 **논문의 표·그림·통계를 그대로 재생성**하는 방법입니다. 2026-12-17 패스에서
평가 방식이 **합성 트레이스 + 모델링된 전력 프로파일 기반 시뮬레이션**으로 바뀌었습니다.
실측 데이터는 저장소에 없고, 원고도 실측을 주장하지 않습니다.

- 저장소: `https://github.com/leemgs/uatimer`
- 논문: `paper/main.tex` (생성된 표/그림을 `\input`)
- 근거: `data/synthetic_profiles/`(합성·모델링), `tools/gen_trace.py`(합성 트레이스),
  `src/simulate.c`(에너지 회계), `tools/sim_campaign.py`(캠페인)

---

## A. 로컬에서 전부 재현 (권장)

```bash
git clone https://github.com/leemgs/uatimer.git
cd uatimer

make all        # 정책 코어 + 테스트 + replay + ablation + 시뮬레이터
make test       # C 단위 테스트 20건 + Python 설정 테스트
make simulate   # 프로파일 검증 → 설정 생성 → 트레이스 생성 → 캠페인 → 표/그림

# 2027-01-02 Elsevier JSA 전환 후: elsarticle + BibTeX
cd paper && pdflatex main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex
# (구 IEEEtran 시절: pdflatex main.tex x2 — 지금은 bibtex 필수)
```

`make`가 없거나 C 컴파일러가 없는 환경에서는 같은 순서를 직접 실행합니다.

```bash
python3 -m ziglang cc -std=c11 -O2 -Iinclude \
    src/uatimer.c src/lr_baseline.c src/simulate.c -o build/uatimer_simulate -lm
python3 tools/verify_profiles.py
python3 tools/build_sim_configs.py
python3 tools/gen_trace.py --campaign --runs 20 --seed 2026
python3 tools/sim_campaign.py --runs 20
```

## B. 표·그림만 다시 만들기

```bash
python3 tools/sim_campaign.py --runs 20            # 결과/표/그림 + paper/ 복사
python3 tools/sim_campaign.py --runs 20 --skip-sensitivity   # 민감도 스윕 생략(빠름)
```

산출물:

| 파일 | 내용 |
|---|---|
| `results/sim_runs.csv` | (워크로드 × 트레이스 × 조건) 원자료, 540행 |
| `results/sim_summary.csv` | 평균차·95% CI·Wilcoxon·Holm 보정 |
| `results/sim_ablation.csv` | A1−A0, A2−A1, A3−A2, fixedT_be−A0 |
| `results/sim_sensitivity.csv` | E_tr·P_i 스윕 |
| `results/sim_param_sweep.csv` | λ·α 하이퍼파라미터 9설정 × 3워크로드 × 3조건 |
| `results/sim_runs.csv`의 `oracle`, `oracle_dm` 행 | clairvoyant 하한 2종(원고 Table III) |
| `results/table_*.tex`, `fig_tradeoff.tex` | 원고가 `\input` 하는 표/그림 (`paper/`에도 복사) |
| `make jsa-extras` | JSA 개정용 robustness / adversarial / core-analysis 스윕 + 검증기 |
| `python3 tools/make_jsa_tables.py` | `paper/table_jsa_*.tex` 생성 |

## B-2. 정책 오버헤드 측정 (선택)

```bash
tools/measure_overhead.sh          # cc가 없으면 python3 -m ziglang cc 사용
```

산출물: `results/overhead.csv`(sizeof·이벤트당 ns·오브젝트 섹션 크기),
`results/overhead_env.txt`(컴파일러·CPU·명령 기록). 해석과 한계는 `paper/OVERHEAD.md`.

## C. Kaggle / 노트북

`notebooks/`의 두 노트북은 **이전(철회된) 실측 파이프라인**용입니다. 5워크로드 20회 per-run CSV를
전제하므로 현재 원고 재현에는 쓰지 않습니다(`notebooks/README.md` 참고). 실기 캠페인을 시작할 때
`tools/legacy/analyze.py`와 함께 쓰는 것이 맞습니다.

## D. 실측 캠페인을 시작할 때

1. `paper/PLATFORM_SPECS.md` §2의 TODO를 실제 측정값으로 채웁니다.
2. 같은 트레이스(`traces/campaign/`)를 기기에서 재생해 모델과 실기를 비교합니다.
3. 실측 per-run 로그는 `data/raw_runs.csv`(git-ignored) 형식으로 모으고
   `python3 tools/legacy/analyze.py data/raw_runs.csv`로 통계를 냅니다.
4. 실측 결과를 원고에 넣기 전에 `paper/DATA_PROVENANCE_REVIEW.md` §4의 경계를 다시 읽습니다.

---

## E. 실시간 OS 테스트베드 · 하드웨어 실험 하니스 (2026-12-18 추가)

물리 전력계 없이도 **실제 Linux 커널 타이머 위에서 C 정책 코어를 실행한 실측 테스트베드**를
재현하고, PC/보드·Android 폰·Monsoon HVPM·Nordic PPK2를 붙일 때 바로 쓸 수 있는 도구 모음입니다.
상세 사용법은 `tools/hw_bench/README.md`에 있습니다.

> **연구윤리 경계**: Linux OS 테스트베드는 커널 타이머 기상 횟수·active-wait vs sleep 체류·
> 기상 지터·CPU/RSS를 **실제로 측정**합니다. 그러나 **기기 전력(mW/mJ)이나 하드웨어 suspend/resume
> 지연(τ_tr)은 측정하지 않습니다.** 이 수치를 Monsoon/PPK2 실측인 것처럼 쓰지 마세요.

### E-1. 컨테이너/CI 일괄 검증

```bash
make hw-test
```

실시간 C 러너 빌드·짧은 벽시계 재생 → `tools/hw_bench/` unittest(16건) →
`results/linux_os_testbed.csv` 검증 → 기존 C 테스트 15/15 → PDF 8쪽 레이아웃 검사를
차례로 실행합니다. `make`가 없는 환경에서는 같은 명령을 직접 실행합니다.

```bash
python3 -m ziglang cc -std=c11 -O2 -Wall -Wextra -Iinclude -DUA_HAVE_LINUX \
    src/uatimer.c src/lr_baseline.c src/realtime.c -o build/uatimer_realtime -lm
python3 -m unittest discover -s tools/hw_bench/tests -v
python3 tools/hw_bench/verify_os_testbed.py results/linux_os_testbed.csv
./build/uatimer_test && python3 tools/check_pdf_layout.py paper/main.pdf
```

### E-2. 실제 Linux OS 타이머 테스트베드 (`results/linux_os_testbed.csv`)

```bash
make os-testbed          # 3 workloads x 3 traces x 6 policies (~3-4분) 재실행
make verify-os-testbed   # 스키마·카운터 항등식·지터 순서·시뮬레이터 일치 검증
```

직접 실행하려면:

```bash
python3 tools/hw_bench/run_linux_os_testbed.py --traces-per-workload 3 \
    --out results/linux_os_testbed.csv --raw-dir results/linux_os_testbed_raw
```

축척은 `--time-scale`(wall s / trace s)이며 기본값은 web 0.01(100×), arvr 0.05(20×),
sensing 0.01(100×)로 CSV의 `time_scale` 열에 기록됩니다. 정책은 baseline, fixed3,
fixed5, fixed_tbe, lr, uatimer 6종이며, 같은 트레이스·설정에 대한
`build/uatimer_simulate` 모델 값은 `sim_*` 열에 분리되어 있습니다.

### E-3. Linux PC/보드: cpuidle governor·고정 T_be·UATimer 비교

```bash
tools/hw_bench/run_linux_os_baseline.sh \
    --trace traces/campaign/sensing_r01.trace \
    --config config/sim_sensing.cfg \
    --time-scale 0.05 --governors teo,menu
```

cpuidle/RAPL sysfs가 없거나 권한이 없으면 `*_available=0`과 안내를 남기고 계속합니다.
governor 전환은 쓰기 가능할 때만 시도하고, 아니면 `echo teo | sudo tee ...` 명령을 안내합니다.

### E-4. Android 폰(ADB): 트레이스 재생 + Doze/배터리/cpuidle 기록

```bash
tools/hw_bench/run_android_adb.sh --trace traces/campaign/web_r01.trace \
    --action tap --tap-x 540 --tap-y 1200
```

adb 미설치·기기 미연결·unauthorized 상태면 원인과 해결 방법을 출력하고 종료합니다.
스크린·배터리·`dumpsys deviceidle`(Doze) 상태와 입력 주입 지연을 CSV로 저장합니다.
전력은 별도로 Monsoon HVPM으로 측정해야 합니다.

### E-5. Monsoon HVPM / Nordic PPK2 로그 → 스칼라·설정·검증

```bash
python3 tools/hw_bench/extract_scalars.py my_1khz_log.csv \
    --device pixel8_monsoon --workload web
python3 tools/hw_bench/calibrate_and_verify.py config/hw_pixel8_monsoon.cfg --runs 20
```

`extract_scalars.py`는 `timestamp_ms,power_mw` 또는 `current_ma[,voltage_v]` 1 kHz CSV에서
`P_idle`, `P_sleep`, `E_tr`, `tau_tr`, `T_be`를 산출하고 `tools/check_log_provenance.py`를
자동 호출합니다. `SYNTHETIC_SUSPECTED` 로그는 **거부**하고 설정을 쓰지 않습니다.
`calibrate_and_verify.py`는 원고 `tab:params`와의 차이와 시뮬레이터 재실행 결과(모델 투영)를
요약합니다.
