# 안전골목길 · SafeAlley

인천 미추홀구에서 이동 조건에 맞는 보행 경로와 최단 경로를 비교하는 서비스입니다. 가로등·CCTV·안전시설은 등록 위치를 기준으로 표시합니다.

## 서비스 구성도

![안전골목길 서비스 구성도. 브라우저, FastAPI, PostGIS와 Laya 4차를 포함한 GPU 모델 서비스의 연결](docs/assets/service-architecture.svg)

## 주요 기능

- **조건 입력** · 문장이나 음성으로 요청하거나 지도에서 출발지·도착지와 경로 조건을 직접 설정합니다. Laya 4차는 입력 중 조건을 미리 보여줍니다.
- **경로 비교** · 가로등·CCTV·안전시설 우선, 계단·건널목 회피 등의 조건을 반영하고 최단·맞춤 경로의 거리와 예상 시간을 비교합니다.
- **지도** · 2D·3D로 경로, 건물, 시설 위치를 확인하고 출발 시각의 날씨를 봅니다.

## 로컬 실행

Docker Compose v2가 필요합니다. 저장소 루트에서 `.env`가 없으면 `.env.example`을 복사해 DB 설정을 채운 뒤 실행합니다.

```bash
docker compose up -d --build
```

실행 후 [로컬 서비스](http://localhost:3000)를 엽니다. 경로 검색과 AI 기능을 사용하려면 공간 데이터와 모델을 별도로 준비합니다. [데이터 구축](docs/data-pipeline.md) · [Laya 구성과 확인 방법](docs/laya-preview-provider.md)

## 담당 작업

학교 현장실습에서 공간정보 처리, 지도와 경로 API 연결, 기존 AI 모델의 기능 연동, VM 배포 검증을 수행했습니다. 개발에 Codex를 활용했습니다. [배포 검증 기록](docs/vm-deployment-2026-11-03.md)

## 문서

[전체 문서](docs/README.md) · [아키텍처](docs/architecture.md) · [테스트](docs/testing.md) · [데이터 출처와 라이선스](NOTICE.md)

[이전 실행·배포 기록](https://github.com/taein0926/SafeAlley/blob/7a127846fc2384d7be235d78bf54a960d99c904c/README.md)
