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
make test       # 단위 테스트 6건
make simulate   # 프로파일 검증 → 설정 생성 → 트레이스 생성 → 캠페인 → 표/그림

cd paper && pdflatex main.tex && pdflatex main.tex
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
| `results/sim_runs.csv`의 `oracle`, `oracle_dm` 행 | clairvoyant 하한 2종(원고 Table IV) |
| `results/table_*.tex`, `fig_tradeoff.tex` | 원고가 `\input` 하는 표/그림 (`paper/`에도 복사) |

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
