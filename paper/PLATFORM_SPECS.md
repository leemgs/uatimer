# 모델 파라미터와 실기 캠페인 기입 양식 (2026-12-17 갱신)

원고에는 더 이상 `\authorcheck{...}` 빈칸이 없다(0개). 이 문서는 두 부분으로 쓰인다.

1. **지금 원고가 쓰는 모델 파라미터** — 전부 `tools/build_sim_configs.py`가 생성하고
   `config/sim_*.cfg`에 남는다. 값의 근거는 "합성 프로파일에서 도출" 또는 "모델 가정"으로 구분된다.
2. **실기 캠페인에서 저자가 채워야 할 사실** — §VII-D의 Future Work를 실행할 때 이 목록이 그대로
   체크리스트가 된다. 채워지기 전까지 원고는 어떤 실측 주장도 하지 않는다.

## 1. 현재 값 (원고 Table II와 동일)

| 기호 | 의미 | Web | AR/VR | Sensing | 성격 |
|---|---|---|---|---|---|
| $V_{nom}$ | 공칭 전압 | 3.80 V | 3.80 V | 2.97 V | 프로파일 값 |
| $P_i$ | idle-wait 전력 (프로파일 p10) | 37.1 mW | 125.1 mW | 9.67 mW | 프로파일에서 도출 |
| $P_s$ | suspend 전력 | 3.8 mW | 3.8 mW | 6.0 µW | **모델 가정** (모바일 1.0 mA@3.8 V / MCU 2 µA@2.97 V 상당) |
| $E_{tr}$ | 전이 1회 에너지 | 8.0 mJ | 8.0 mJ | 0.02 mJ | **모델 가정** |
| $\tau_{tr}$ | 전이 시간 | 120 ms | 120 ms | 2 ms | **모델 가정** |
| $T_{be}$ | 식 (1) 계산값 | 226 ms | 120 ms | 2 ms | 계산값 |
| $\lambda$ | EWMA 계수 | 0.5 | 0.5 | 0.7 | 설정값 |
| $\alpha$ | 모드 스케일 강도 | 0.5 | 0.5 | 0.5 | 설정값 |
| $\hat T_0$ | 초기 추정 | 1 s | 1 s | 5 s | 설정값 |
| $T_{max}$ | 상한 | 30 s | 30 s | 60 s | 설정값 |
| $T_{min}^{(m)}$ | 모드별 바닥 (D/E/B/L) | 226/50/50/100 ms | 120/50/50/100 ms | 2/20/20/100 ms | 설정값, 코어에서 $T_{be}$ 이상으로 클립 |

`t_min_duty`는 `T_be`와 같은 값으로 생성된다. `ρ_m = 0`인 duty-cycled 모드의 `T_eff`가곧 이 바닥이며,
"전이가 자기 비용을 갚을 수 있는 즉시"의 대기 시간이다. sensing 트레이스의 컨텍스트 레이블은 3(duty)이다
(`tools/gen_trace.py`, `tools/build_sim_configs.py`).

민감도: `tools/sim_campaign.py`가 $E_{tr}$ ×0.25/×0.5/×2/×4, $P_i$ ×0.5/×2로 재실행하고
$T_{be}$를 매번 재계산한다(`results/sim_sensitivity.csv`, 원고 §VI-C).

## 2. 실기 캠페인 기입 양식 (TODO)

아래 `TODO`는 **측정을 수행한 뒤에만** 채운다. 채워지지 않은 항목은 원고에 쓰지 않는다.

```specs
# 1) 스마트폰
PHONE_SOC: TODO            # 예: Qualcomm Snapdragon 8 Gen 2
PHONE_ANDROID: TODO        # 예: 14
PHONE_KERNEL: TODO         # 예: 5.15

# 2) Android 통합 (저장소에는 Linux 어댑터만 있음 — 구현 후 기술)
ANDROID_IMPL: TODO         # 예: a user-space daemon observes input and wakelock activity through ... and requests suspend through ...

# 3) IoT 센서 노드
MCU_MODEL: TODO            # 예: STMicroelectronics STM32L476 (Cortex-M4)
NODE_RADIO: TODO           # 예: BLE 5.0
MCU_ENV: TODO              # 예: FreeRTOS / bare-metal
SLEEP_MODE: TODO           # 예: Stop 2
WAKE_SOURCES: TODO         # 예: GPIO and RTC events

# 4) 측정기 (원고에 쓰려면 모델·샘플링 레이트 필수)
METER_MODEL: TODO          # 예: Monsoon HVPM (모바일), 외부 분석기 (노드)
METER_RATE: TODO           # 예: 5 kHz sampling

# 5) 측정 구간 (현재 모델 창: web 300 s, AR/VR 60 s, sensing 600 s)
WINDOW_LENGTH: TODO        # 예: 300 s for web, 60 s for AR/VR, 600 s for sensing

# 6) 관리 대상 저전력 상태
MANAGED_STATE: TODO        # 예: display and peripheral runtime PM and radio idle windows, not a system-wide suspend

# 7) Baseline 정의
BASELINE_DEF: TODO         # 예: stock Android display/idle timeouts (including Doze) and the firmware's default post-transmission behavior

# 8) LR baseline 학습 데이터
LR_TRAIN: TODO             # 예: one model per workload on samples from that workload's recorded trace

# 9) 측정값 출처 (실측 로그를 data/raw_runs.csv 형식으로 넣은 뒤에만)
DATA_PROVENANCE: TODO      # 예: the per-run values were logged by the measurement harness and are archived unchanged
```

## 3. 기입 후 확인

```sh
# 실측 per-run 로그가 준비되면 (legacy 도구; 현재 원고에는 자동 주입하지 않음)
python3 tools/legacy/analyze.py data/raw_runs.csv      # 통계·표·그림 재계산
```

실측 결과는 먼저 `results/sim_*.csv`(모델 결과)와 **직접 비교**한다. 모델과 실기가 어긋나는 지점이
논문의 Discussion에 쓸 가장 값진 정보이고, 그 비교 없이 실측 수치만 표에 넣으면 §VII-C의
Threats to Validity가 다시 무너진다.
