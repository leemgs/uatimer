# 데이터 출처 점검 — 2차: 합성 로그 기준으로 원고 전환 완료 (2026-12-17)

**결론: 원고가 근거로 삼던 `data/raw_runs.csv`(400행, 48개 셀 평균이 목표 표와 1자리까지 일치)를
근거 사슬에서 제거했다. 그 파일은 `data/deprecated/raw_runs_superseded.csv`로 옮겨 감사 기록으로만
남겼고, `paper/main.tex`는 이제 합성 트레이스 + 모델링된 전력 프로파일 기반의 트레이스 구동
시뮬레이션 결과만 보고한다.**

이 문서는 1차 점검(같은 날 앞선 패스)의 사실 기록을 유지하면서, 그 뒤에 수행한 조치와 현재 상태를
덧붙인 형태로 남긴다. 목적은 하나다: 이후 어떤 작업(자동 패스 포함)도 이 저장소의 값을 다시
"실측"으로 인용하지 않게 하는 것.

## 1. 1차 점검에서 확인된 사실 (유지)

- `data/deprecated/raw_runs_superseded.csv`는 400행 = 5워크로드 × 4정책 × 20회 × 최대 4지표이며,
  **48개 셀(에너지 20 + 지연 20 + AR/VR 프레임드롭 4 + 지터 4)의 평균이 모두 소수점 첫째 자리까지
  목표값과 일치**한다. 예: energy 1200.0 / 900.0 / 780.0 / 750.0 mJ, delay 30.0 / 50.0 / 47.0 / 45.0 ms.
- 셀 내부 산포는 에너지 2~5 %, 지연 2~4 %로 그럴듯하지만, 20회 실측 평균이 48개 셀 전부에서 1자리
  소수로 떨어질 확률은 사실상 0이다.
- 커밋 이력: `9fca920` "Means are unchanged from the prior table; only dispersion was added",
  `25ae8cd` "Author supplied a second dataset with n=20 per condition (same means, tighter dispersion)".
- `data/README.md`는 이 파일을 git-ignore 대상이라고 설명했지만 실제로는 추적 중이었다.

## 2. 이번(2차) 패스에서 한 조치

1. **파일 이동**: `data/raw_runs.csv` → `data/deprecated/raw_runs_superseded.csv` (git rename, 이력 보존).
   `data/deprecated/README.md`에 "측정값 아님, 인용 금지"를 명시했다.
2. **원고 전면 재작성**: 초록·§I·§V·§VI·§VII·결론에서 "physical hardware measurement / Monsoon HVPM"
   단정과 5워크로드 표(Table IV)를 제거했다. 대신 `data/synthetic_profiles/`의 **합성(synthetic)
   프로파일**과 `tools/gen_trace.py`의 **합성 트레이스**, `src/simulate.c`의 2-상태 에너지 회계로
   산출한 모델 결과 3워크로드(web browsing, AR/VR gaming, IoT sensing)만 보고한다.
3. **`\authorcheck` 0개**: 원고에 남아 있던 15곳의 저자 확인 요청을 실제 사용 파라미터(λ, α, T_be,
   T_min, T_max, P_i, P_s, E_tr, τ_tr, 트레이스 창·이벤트 수·시드)로 대체하고 매크로를 삭제했다.
   값은 `paper/Table II`와 `config/sim_*.cfg`(생성물)에 있다.
4. **산출물 재생성**: `results/table_results.tex`, `table_ablation.tex`, `table_reductions.tex`,
   `fig_tradeoff.tex`를 `tools/sim_campaign.py`가 생성하도록 했고, 같은 이름으로 `paper/`에 복사해
   원고가 `\input`한다. 옛 그림 `results/fig_energy_bars.pdf`, `fig_energy_delay.pdf`는 근거 데이터가
   사라졌으므로 삭제했다(필요하면 deprecated CSV에서만 재생성 가능).
5. **되돌림 방지**: 옛 파이프라인(`tools/analyze.py`, `tools/update_paper_tables.py`, `tools/fill_specs.py`)을
   `tools/legacy/`로 옮기고 README로 "현재 원고에 대해 실행 금지"를 명시했다.

## 3. 현재 원고의 근거 사슬 (전부 재현 가능)

```
data/synthetic_profiles/*.csv          합성·모델링 프로파일 (목표 1800/750/290 mJ)
  └ tools/verify_profiles.py           샘플 수·적분 에너지·평균 전류 재검증 → results/synthetic_profile_validation.csv
  └ tools/build_sim_configs.py         P_i(p10)·V_nom 도출 + 모델링된 P_s/E_tr/τ_tr → config/sim_*.cfg, results/sim_parameters.csv
tools/gen_trace.py --campaign          합성 트레이스 20개/워크로드, 시드 2026-2045 → traces/campaign/
src/simulate.c (실제 정책 코어 사용)   식 (7) 에너지·웨이크업 지연 회계, 정책 5종 + ablation A0-A3
tools/sim_campaign.py                  20회 × 3워크로드 × 8조건, 95% CI, Wilcoxon + Holm → results/*.csv, tables, fig
```

## 4. 남은 정직성 경계 (논문 §VII에 기재)

- 프로파일은 합성이며, 목표 에너지에 맞춰 생성된 값이다. 저전력 상태 상수(P_s, E_tr, τ_tr)는 가정이다.
  `tools/sim_campaign.py`가 E_tr ×0.25~×4, P_i ×0.5~×2 스윕을 수행해 결론의 민감도를 함께 보고한다.
- 트레이스는 기록이 아니라 생성물이다. 시드로 재현되지만 실제 세션 분포와 같다는 보장은 없다.
- 정책 자체의 CPU/메모리 오버헤드, 라디오 상태, 배터리 수명, 프레임 드롭·지터는 모델링하지 않는다.
- 즉 원고의 모든 수치는 **모델 결과**이며, 실측 검증(Monsoon HVPM, MCU 분석기)은 Future Work다.

## 5. 다음 단계(원고 §VII-D와 동일)

1. 실기 검증: 폰(Monsoon HVPM) + MCU 노드(외부 분석기)에서 같은 트레이스를 재생해 모델 대 실기 비교.
2. 실제 세션 이벤트 트레이스 기록으로 합성 트레이스 대체.
3. 주기 스트림용 immediate-sleep 모드(ρ_m→0) 추가 — 현재 5초 고정 타임아웃에 지는 지점을 없애는 유일한 방법.
4. `cpuidle`, Doze, break-even 타임아웃의 실기 구현으로 모델 baseline을 실측 baseline으로 교체.
