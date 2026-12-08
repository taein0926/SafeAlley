# 아키텍처

안전골목길은 브라우저의 React·CesiumJS 화면, FastAPI, PostgreSQL·PostGIS로 구성합니다. 브라우저는 API를 통해 경로와 공간 데이터를 조회합니다.

## 서비스 구성

![SafeAlley 서비스 구성도](assets/service-architecture.svg)

| 구성 | 역할 |
| --- | --- |
| 브라우저 | 지도 표시, 조건 입력, 경로 비교 |
| FastAPI | 조건 검증, 공간 데이터 조회, 경로 계산 |
| PostgreSQL·PostGIS | 보행 도로망, 건물, 안전시설, 날씨 데이터 저장 |
| GPU 모델 서비스 | Gemma E2B는 최종 요청 해석, Laya 4차는 입력 중 조건 미리보기, faster-whisper는 음성 인식 |

FastAPI는 서버 배치 구성에서 내부 API로 GPU 모델 서비스를 호출합니다. 조건 미리보기 모델은 **Laya 4차**이며 체크포인트는 `Laya4_best3300`입니다. [Laya 모델과 확인 방법](laya-preview-provider.md)

외부 공간 데이터는 `data_pipeline/`에서 수집·정제해 적재합니다. API와 GeoJSON 응답은 WGS84(EPSG:4326)를 사용합니다. [데이터 구축](data-pipeline.md) · [경로 탐색](routing.md)

2026년 10월 29일 PC 모델 구성과 당시 운영 절차는 [이전 아키텍처 문서](https://github.com/taein0926/SafeAlley/blob/bdb6a1745ff06b6586802f636f3f77b2aa011597/docs/architecture.md)에 기록되어 있습니다.
