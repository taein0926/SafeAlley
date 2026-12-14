# 아키텍처

안전골목길은 브라우저의 React·CesiumJS 화면, FastAPI, PostgreSQL·PostGIS로 구성합니다. 브라우저는 API를 통해 경로와 공간 데이터를 조회합니다.

## 서비스 구성

![SafeAlley 서비스 구성도](assets/service-architecture.svg)

| 실행 위치 | 구성 | 역할 |
| --- | --- | --- |
| 사용자 브라우저 | React·CesiumJS | 지도 렌더링, OSM 타일 직접 요청, 조건 입력, 경로 비교 |
| 서비스 VM | Nginx·FastAPI | HTTPS 화면 제공, 조건 검증, 장소·공간 데이터 조회, 경로 계산 |
| 서비스 VM | PostgreSQL·PostGIS, 날씨 배치 | 보행 도로망·건물·안전시설 저장, 예보·일출·일몰 캐시 |
| 서비스 VM | Docker 내부 전달기와 SSH 터널 | FastAPI의 모델 요청을 GPU 서버 내부 포트로 전달 |
| GPU 서버 | Ollama·Whisper·Laya | Gemma `gemma4:e4b-it-q8_0`는 최종 요청 해석, Whisper `small`은 음성 인식, Laya `Laya4_best3300`은 입력 중 조건 미리보기 |

브라우저는 HTTPS로 VM의 Nginx에 접속합니다. Nginx는 화면을 제공하고 `/api/*`를 FastAPI로 전달합니다. FastAPI가 PostGIS에서 공간 데이터를 조회하고, 모델 호출은 Docker 내부 전달기와 VM 전용 SSH 터널을 거쳐 GPU 서버의 루프백 API로 보냅니다. 모델 실행과 터널은 systemd에서 관리합니다. [AI 연결과 복구](ai-setup.md) · [2026-12-14 검증](vm-gpu-deployment-2026-12-14.md)

외부 공간 데이터는 `data_pipeline/`에서 수집·정제해 적재합니다. 공간 연산은 DB의 EPSG:5179, API와 GeoJSON 응답은 WGS84(EPSG:4326)를 사용합니다. Cesium은 API가 내려준 건물 GeoJSON을 브라우저에서 3D로 그립니다. [데이터 구축](data-pipeline.md) · [경로 탐색](routing.md)

2026년 10월 29일 PC 모델 구성과 당시 운영 절차는 [이전 아키텍처 문서](https://github.com/taein0926/SafeAlley/blob/bdb6a1745ff06b6586802f636f3f77b2aa011597/docs/architecture.md)에 기록되어 있습니다.
