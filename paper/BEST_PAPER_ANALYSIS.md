# IEEE IoT-J Best Paper / ComSoc Outstanding Paper 분석과 UATimer 적용 (2026-12-18)

목적: IEEE Internet of Things Journal (IoT-J) 최근 수상작의 공통 패턴을 확인하고, UATimer 원고를
"IoT-J Accept"에서 "Accept + Best Paper" 수준으로 끌어올리기 위한 서사·서류·로드맵을 정리한다.
(수상작 정보는 2026-12-18 기준 공개 페이지에서 확인한 사실만 기록한다. 수상작의 주장·수치는 각
논문의 공개 abstract/초록 기준이며, 우리 원고에 가져다 쓰는 실측 수치는 없다.)

## 1. 최근 IoT-J 수상작 (공개 기록)

| 연도/상 | 논문 | 확인한 핵심 특성 | 출처 |
|---|---|---|---|
| 2026 IoT-J Best Paper | A. Parsay, M. Torun, P. R. Delio, Y. Mostofi, "Gait Disorder Assessment Based on a Large-Scale Clinical Trial: WiFi vs. Video vs. Doctor's Visual Inspection," IoT-J, 2025 | 대규모 임상시험, 기존 표준(의사 육안검사·비디오)과의 직접 비교, 상용 WiFi | IEEE Sensors Council 수상 발표(LinkedIn, 2026-11), Mostofi 홈페이지 |
| 2025 ComSoc Outstanding Paper (IoT-J) | B. Korany, Y. Mostofi, "Nocturnal Seizure Detection Using Off-the-Shelf WiFi," IoT-J, vol. 9, no. 9, pp. 6996–7008, 1 May 2022 | 새로운 수학적 프레임워크(대역폭-속도 관계), 의학 문헌 기반 경계 도출, 7개 침실형 환경에서의 엄격한 실험 검증, 기성 WiFi | ComSoc 2025 수상자 페이지; UCSB 보도자료 |
| 2025 IoT-J Best Paper | V. Mothukuri et al., "Federated-Learning-Based Anomaly Detection for IoT Security Attacks," IoT-J, vol. 9, no. 4, pp. 2545–2554, 2022 (doi:10.1109/JIOT.2021.3077803) | 온디바이스 연합학습, 프라이버시 보존, 중앙집중 ML과 비교한 정확도 우위, 높은 인용 | IEEE Sensors Council 2025 발표; Crossref |
| 2024 ComSoc Outstanding Paper (IoT-J) | Y. Liu et al., "Deep Anomaly Detection for Time-Series Data in Industrial IoT: A Communication-Efficient On-Device Federated Learning Approach," IoT-J, vol. 8, no. 8, pp. 6348–6358, 2021 | 산업 IoT, 온디바이스 상의 통신 효율, 실제 제약(대역폭·프라이버시) 중심 평가 | ComSoc 2024 수상자 페이지 |
| 2023 IoT-J Best Paper | P. Escobedo, M. Bhattacharjee, F. Nikbakhtnasrabadi, R. Dahiya, "Smart Bandage With Wireless Strain and Temperature Sensors and Batteryless NFC Tag," IoT-J, vol. 8, no. 6, pp. 5093–5100, 2021 (doi:10.1109/JIOT.2020.3048282) | 센서 소재·회로·안테나 통합, 완전한 시스템(스마트폰 앱 포함), 배터리리스·초저전력/NFC, 상세한 물성·거리 특성화, 실제 응용 proof-of-concept | ieee-iotj.org/awards |
| 2023 IoT-J Best Paper Runner-Up | Y. Yang et al., "Lab-on-a-Fish," IoT-J, vol. 9, no. 13, pp. 10751–10762, 2022 | 소형·완전 통합 이식형 태그, 실생활(수중 동물) in vivo 모니터링 | ieee-iotj.org/awards |
| 2022 IoT-J Best Paper | Y. Sun, L. Zhang, G. Feng, B. Yang, B. Cao, M. A. Imran, "Blockchain-Enabled Wireless Internet of Things: Performance Analysis and Optimal Communication Node Deployment," IoT-J, vol. 6, no. 3, pp. 5791–5802, 2019 | 분석적 성능 모델(PPP·SINR·throughput), 최적 노드 배치 알고리즘·복잡도, 해석 vs 시뮬레이션 4% 이내 검증, 보안 공격 분석 | ieee-iotj.org/awards; IEEE Xplore |
| 2022 Best Paper Runner-Up | S. Yu et al., "When Deep Reinforcement Learning Meets Federated Learning..." IoT-J, vol. 8, no. 4, pp. 2238–2251, 2021 | DRL+FL 자원관리, 5G 초고밀도 | ieee-iotj.org/awards |
| 2021 IoT-J Best Paper | X. Chen et al., "Optimized Computation Offloading Performance in Virtual Edge Computing Systems Via DRL," IoT-J, vol. 6, no. 3, pp. 4005–4018, 2019 | 최적화 문제 정식화 + 학습 해법 + 비교 평가 | ieee-iotj.org/awards |
| 2020 IoT-J Best Paper | F. Zhang et al., "WiSpeed: A Statistical Electromagnetic Approach for Device-Free Indoor Speed Estimation," IoT-J, vol. 5, no. 3, pp. 2163–2177, 2018 | 통계적 전자기 모델 + 상용 WiFi 상 실험 | ieee-iotj.org/awards |

## 2. 공통점 (수상작에서 반복되는 5+1가지)

1. **뾰족한 문제 + 큰 파급**: 하나의 구체적이지만 보편적인 IoT 문제(헬스케어 모니터링, 보안, 배치,
   배터리리스 웨어러블)를 잡고, 측정 가능한 지표(정확도·에너지·수명·통신량·비용)로 결말을 낸다.
2. **이론적 토대·명확한 원리**: 단순 heuristic이 아니라 분석 모델·최적화 정식화·새로운 수학적
   프레임워크나 **경계(bound)** 를 제시하고 그것이 설계를 강제한다. 수상작 대부분이 "왜 이 방식이
   최적인가/어디까지 보장되는가"에 답한다.
3. **실제 구현·실물 검증과의 일체화**: 이론이 실제 기기(기성 WiFi, 배터리리스 NFC, 온디바이스 FL,
   프로토타입 태그)에서 end-to-end로 동작함을 보인다. 또는 해석 모델과 시뮬레이션을 교차검증하고
   차이를 정량화한다(예: 4% 이내).
4. **엄격한 다중 검증 + 강한 baseline + 정직한 한계**: 여러 환경/시나리오, 기존 표준·강한 경쟁
   기법과의 비교, 민감도/스트레스 테스트, 보안·실패 모드·한계 공개.
5. **극한 제약에서의 즉시 배포성**: 배터리리스, 온디바이스·통신 효율, 초소형·저전력 — "논문용
   장난감이 아니라 바로 쓸 수 있는 것"이라는 메시지와 수치(메모리, 전력, 지연, 코드 크기).
6. **명료한 이름과 서사**: 기억하기 쉬운 이름, 그림 1에서 전체 시스템이 한눈에 보이고, abstract와
   conclusion이 같은 원리로 처음-끝을 닫는다.

## 3. UATimer 현황 대비와 이번(8차 최종) 패스에서 반영한 것

| 특성 | UATimer가 이미 가진 근거 (검증된 값) | 이번 패스 반영 |
|---|---|---|
| 문제·파급 | IoT·모바일·MCU의 idle 전력; 3 워크로드; break-even 2→226 ms, suspend power 633× | Title·Abstract·§I 서두에 "IoT 스펙트럼 전역을 하나의 경계 원리로" 명시 |
| 이론 경계 | Eq.(1) break-even, Eq.(2) bound, Prop.1 monotone mode ordering, duty-cycled mode ρ=0, period-amortized floor(실패 시 floor 복원) | Title에 **Break-Even-Bounded**, Abstract/§I 기여 1에 원리→모드→floor→fail-safe 사슬로 재진술 |
| 구현·경량 | 264 B state (80 B mutable), 1,084 B Cortex-M4 Thumb `-Os`, 5.58 ns/event, 0 malloc, Linux 2.0–2.2 MB RSS, 54-run timerfd/epoll 실측 | Title에 264-Byte C Core; Abstract/§I/§III-A/§IV-A/Fig.1/§VIII에 allocation-free·single core·실측 수치 통합 서술 |
| 교차검증 | 780-run 시뮬레이션(3×20×13), oracle 하한 2종, E_tr/P_i 민감도, λ/α 9설정, 0–30% jitter sweep, 54-run OS testbed(49/54 정확 일치), `check_log_provenance` 12-case | §I 기여 3, §VI-A 780-run 명시, §VIII 결론, `REVIEWER_ACCEPT_TODO §14` |
| 정직한 한계 | §VII-C/D: 하드웨어 전력(mW/mJ) 미측정·합성 트레이스·모델 상수 가정 | 유지; Best Paper용 물리 실측 로드맵을 `REVIEWER_ACCEPT_TODO §14`에 정리 |
| 구현 재현성 | 공개 GitHub `leemgs/uatimer`, make 타깃, 검증 스크립트, 시드 고정 | Abstract·Conclusion에 명시; repo README 갱신 |

## 4. Best Paper까지 남은 결정적 격차 (로드맵)

Best Paper 수상작들이 예외 없이 가진 "실물 end-to-end 검증"이 UATimer의 유일한 큰 격차다.

- **H1 (최우선)**: 스마트폰 1대 + MCU 1대에서 같은 트레이스를 실제로 재생하면서 Monsoon HVPM /
  PPK2로 $P_i, P_s, E_{tr}, \tau_{tr}$를 실측하여 Table I의 4 스칼라 교체, §VI 수치를 실측
  결과로 재생성. `tools/hw_bench/`의 `extract_scalars.py`·`calibrate_and_verify.py`가 이미 이
  교체 경로를 실행 가능하게 준비해 둔다.
- **H3**: 동일 기기에서 Linux `cpuidle`(`menu`/`teo`) 및 Android Doze/break-even timeout 실측
  baseline과의 비교 (`run_linux_os_baseline.sh`, `run_android_adb.sh`).
- **H4**: 실제 사용 세션에서 기록한 inter-event 트레이스로 synthetic 트레이스 대체, 같은
  캠페인 재실행(그리고 §VI-C jitter sweep을 실제 트래픽 jitter로 재검증).
- **H6**: MCU 2–3종 + BLE/LoRa/NB-IoT PSM·eDRX 워크로드로 "이기종 IoT" 스펙트럼을 실측으로 확장.
- **H7**: 실기 tail latency·frame drop (시뮬레이터의 이산 상한 모델을 실측 분포로 대체).
- **현장 배포·아티팩트**: 실제 응용(예: 센서 노드·모바일 앱에 UATimer 데몬 탑재) 데모, Zenodo
  DOI로 코드·데이터·트레이스 아카이브, 독립 재현 보고서.

=> 위 H1＋H3이 닫히면 주요 수상작의 최소 조건(이론＋실물 검증)이 충족되고, H4·H6까지 확장하면
Best Paper 후보 수준의 설득력이 갖춰진다. 이번 패스는 그 로드맵을 문서(`REVIEWER_ACCEPT_TODO §14`)와
원고 서사에 반영하되, **측정하지 않은 전력 수치(mW/mJ)는 전혀 만들지 않았다.**

## 5. 출처

- IEEE IoT-J Awards: <https://ieee-iotj.org/awards/>
- IEEE ComSoc 2024 Paper Awards Recipients: <https://www.comsoc.org/about/news/2024-ieee-communications-society-paper-awards-recipients>
- IEEE ComSoc 2025 Paper Awards Recipients: <https://www.comsoc.org/about/news/2025-ieee-communications-society-paper-awards-recipients>
- IEEE ComSoc Outstanding Paper Award: <https://www.comsoc.org/engagement-community/awards/paper/ieee-communications-society-outstanding-paper-award>
- UC Santa Barbara ECE 뉴스(2025 ComSoc Outstanding Paper): <https://www.ece.ucsb.edu/news/all/2025/mostofi-korany-ieee-comsoc-outstanding-paper-award>
- IEEE Sensors Council 2025·2026 IoT-J Best Paper 발표(LinkedIn, 2025-12/2026-11)
- Crossref 레코드: doi:10.1109/JIOT.2020.3048282, doi:10.1109/JIOT.2019.2905743,
  doi:10.1109/JIOT.2021.3077803
