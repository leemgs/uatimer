# 플랫폼 사양 기입 양식 (논문의 마지막 빈칸)

논문 `main.tex`에는 저자만 알 수 있는 하드웨어/측정 사실이 빨간색
`\authorcheck{...}`로 남아 있습니다(현재 16곳). 아래 `TODO`를 **실제 값으로
바꾼 뒤** `python tools/fill_specs.py`를 실행하면 논문에 자동으로 채워지고
빨간 표시와 `\authorcheck` 매크로가 함께 사라집니다.

> 형식: `KEY: 값` (콜론 뒤 한 칸). KEY는 바꾸지 마세요. 값만 바꾸세요.
> 값에 LaTeX 특수문자(%, &, _, #)가 있으면 백슬래시로 이스케이프하세요 (\%).
> 값은 논문 문장 안에 그대로 들어가므로, 문장이 자연스럽게 읽히도록 완전한
> 구/절로 적으세요 (예: `PARAMS`는 "we used λ = 0.5 ..."처럼 이어지는 문장).

```specs
# 1) 컨텍스트 규칙표 (§III-D, "Examples are ..." 뒤에 들어감)
RULE_TABLE: In the evaluation the mapping was AR/VR gaming$\rightarrow$latency-critical; periodic IoT sensing$\rightarrow$energy-conservative; and web browsing, video playback, and AI inference$\rightarrow$balanced.

# 2) 실험에 쓴 정책 파라미터 (§III-G, "must be confirmed" 뒤에 들어감)
PARAMS: the values used were $\lambda=0.5$, $\alpha=0.5$, $\hat T_0=1$~s, $T_{be}=50$~ms, $T_{min}^{(m)}=50/50/100$~ms, and $T_{max}=30$~s (mobile); and $\lambda=0.7$, $\hat T_0=5$~s, $T_{be}=200$~ms, $T_{max}=60$~s (IoT node)

# 3) 스마트폰
PHONE_SOC: TODO            # 예: Qualcomm Snapdragon 8 Gen 2
PHONE_ANDROID: TODO        # 예: 14
PHONE_KERNEL: TODO         # 예: 5.15

# 3b) Android 통합 (§IV-A, "On Android, " 뒤에 들어감; 저장소에는 Linux 어댑터만 있음)
ANDROID_IMPL: TODO         # 예: a user-space daemon observes input and wakelock activity through ... and requests suspend through ... (실제 구현을 기술)

# 4) 태블릿 (측정에 포함되지 않았다면 이 문장을 지우라는 안내까지 함께 사라집니다)
TABLET: TODO               # 예: 그 문장을 남길 경우: we additionally deployed the policy on it as a portability check   /  측정이 없으면 문장 삭제

# 5) IoT 센서 노드
MCU_MODEL: TODO            # 예: STMicroelectronics STM32L4 (Cortex-M4)
NODE_RADIO: TODO           # 예: BLE 5.0
MCU_ENV: TODO              # 예: FreeRTOS  (RTOS 또는 bare-metal)
SLEEP_MODE: TODO           # 예: Stop 2  (MCU 저전력 모드 이름)
WAKE_SOURCES: TODO         # 예: GPIO and RTC events

# 6) RISC-V 이식 확인
RISCV_CHECK: TODO          # 예: a firmware build and trace replay (에너지 측정은 아님)

# 7) 측정기
METER_MODEL: TODO          # 예: Monsoon HVPM  (IoT 노드에 쓴 외부 계측기)
METER_RATE: TODO           # 예: 5 kHz sampling

# 8) 측정 구간 (§V-A: "over a fixed measurement window per run" 뒤에 "of ..."로 이어짐)
WINDOW_LENGTH: TODO        # 예: 60~s for the mobile workloads and 300~s for sensing

# 9) 워크로드별 측정 기기 (§V-B 첫 문장 뒤에 들어감)
WORKLOAD_DEVICE: all four mobile workloads were measured on the smartphone and the sensing workload on the Cortex-M4 node   # 실제 사실로 수정

# 10) 관리 대상 저전력 상태 (§V-B 마지막 문장)
MANAGED_STATE: display and peripheral runtime-power-management states and radio idle windows entered between frames or inference batches, rather than a system-wide suspend

# 11) Baseline 정의 (§V-C 첫 항목)
BASELINE_DEF: the default Android display and idle timeouts (including Doze) on the mobile devices and the firmware's default post-transmission behavior on the node

# 12) LR baseline 학습 데이터 (§IV-C)
LR_TRAIN: one model was fitted per workload on samples drawn from that workload's recorded event trace

# 13) 기록된 이벤트 트레이스 공개 여부 (§VII-E)
TRACES: are archived in the same repository under \texttt{traces/}

# 14) per-run 측정값의 출처 (§V-A) — `paper/DATA_PROVENANCE_REVIEW.md`를 먼저 읽으세요.
#     현재 data/raw_runs.csv는 셀 평균이 목표 표 값과 정확히 일치해 측정값이 아닌 것으로 보입니다.
#     실측 로그로 교체한 뒤에만 아래 문장을 채우세요.
DATA_PROVENANCE: TODO      # 예: The per-run values in \texttt{data/raw\_runs.csv} were logged by the measurement harness and are archived unchanged.
```

기입 후:

```bash
python tools/fill_specs.py                 # main.tex에 주입 + 매크로 제거
grep -c "authorcheck{" paper/main.tex      # 0 이 나오면 완료
cd paper && pdflatex -interaction=nonstopmode main.tex   # 다시 컴파일
```

> 페이지 수 주의: 현재 컴파일 결과는 **8페이지**이고 8페이지는 거의 꽉 차
> 있습니다. 위 값을 채우면 8페이지를 넘어 9페이지(=USD 175 초과 페이지
> 요금)가 될 수 있으니, 채운 뒤 반드시 페이지 수를 확인하고 필요하면
> `paper/SUBMISSION_CHECKLIST.md`의 절감 항목을 참고하세요.
