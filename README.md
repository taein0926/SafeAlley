# 안전골목길 · SafeAlley

**안전골목길**은 인천 미추홀구에서 가로등·CCTV·안전시설과 보행 조건을 고려해 **최단 경로와 맞춤 경로**를 비교하는 길찾기 서비스입니다.

![안전골목길 실제 서비스의 야간 3D 지도와 최단·맞춤 경로 비교 카드](docs/assets/safealley-night-3d.jpg)

*실제 서비스 화면 · 밤 9시 기준 야간 3D 지도에서 최단·맞춤 경로를 비교한 예시.*

## 도입 배경

늦은 시간 귀갓길을 고를 때는 거리뿐 아니라 가로등이나 CCTV가 있는지, 계단이나 건널목을 얼마나 지나야 하는지도 중요합니다. 대검찰청 「2025 범죄분석」의 2024년 전국 폭행·상해 시간대별 집계에서 밤(20:00~다음 날 03:59)의 비중은 44.6%였습니다. [범죄분석 61쪽 그림 48](https://spo.go.kr/site/spo/crimeAnalysis.do)

안전골목길에서는 “가로등과 CCTV가 많은 길로, 건널목은 줄여줘”처럼 요청할 수 있습니다. 지도에서 최단·맞춤 경로의 거리, 예상 시간, 통과 시설을 나란히 확인합니다. 시설 지표는 등록 위치를 바탕으로 계산합니다.

## 유사 서비스 벤치마크

| 서비스 | 확인한 기능 | 비교한 관점 |
| --- | --- | --- |
| 네이버지도 | 추천·큰길우선·계단회피 도보 경로 | 보행 선호를 설정하는 방식 [안내](https://help.naver.com/service/5637/contents/8285) |
| 카카오맵 | 지도와 도보 경로 상세를 함께 표시 | 지도에서 경로 결과를 읽는 방식 [안내](https://kakaomap.tistory.com/451) |
| 서울 안심이 | 안심시설 기반 귀갓길 추천·귀가 모니터링 | 주변 시설을 경로 선택에 활용하는 방식 [안내](https://news.seoul.go.kr/welfare/archives/517373) |
| 생활안전지도 | 치안·교통·재난 등 안전정보 지도 | 시설과 안전정보를 지도에 표시하는 방식 [안내](https://www.mois.go.kr/frt/sub/a06/b10/safemap/screen.do) |

안전골목길의 핵심은 **여러 조건을 문장으로 조합**하고, 같은 출발지·도착지에서 **조건을 반영했을 때 경로가 어떻게 달라지는지** 확인하는 것입니다.

## 서비스 구성도

![안전골목길 서비스 구성도. 브라우저에서 서비스 VM으로 접속하고, 별도 작업 환경에서 PostGIS에 공간 데이터를 적재하며, VM은 SSH 터널로 GPU 서버를 호출합니다.](docs/assets/service-architecture.svg)

브라우저는 서비스 VM의 웹 화면을 열고, FastAPI는 PostGIS의 도로망·건물·안전시설을 조회해 지도 데이터를 제공하고 보행 경로를 계산합니다. 공간 데이터는 별도 작업 환경의 `data_pipeline/`에서 정제해 PostGIS에 적재합니다.

Gemma의 길찾기 요청 해석, Whisper의 음성 인식, Laya 4차의 조건 미리보기는 별도 GPU 서버에서 실행합니다. FastAPI는 VM 전용 SSH 터널을 통해 모델을 호출합니다. [아키텍처](docs/architecture.md) · [운영 모델과 연결 포트](docs/ai-setup.md)

## 로컬 실행

Docker Compose v2가 필요합니다. 저장소 루트에서 `.env`가 없으면 `.env.example`을 복사해 DB 설정을 채운 뒤 실행합니다.

```bash
docker compose up -d --build
```

실행 후 [로컬 서비스](http://localhost:3000)를 엽니다. 경로 검색과 AI 기능을 사용하려면 공간 데이터와 모델을 별도로 준비합니다. [데이터 구축](docs/data-pipeline.md) · [Laya 설정 확인](docs/laya-preview-provider.md)

## 담당 작업

학교 현장실습에서 공간정보 처리, 지도와 경로 API 연결, 기존 AI 모델의 기능 연동, VM 배포 검증을 수행했습니다. 개발에 Codex를 활용했습니다. [GPU 서버 전환 검증](docs/vm-gpu-deployment-2026-12-14.md) · [이전 VM 배포 기록](docs/vm-deployment-2026-11-03.md)

## 문서

[서버 배포](deployment/README.md) · [전체 문서](docs/README.md) · [테스트](docs/testing.md) · [데이터 출처와 라이선스](NOTICE.md) · [이전 실행·배포 기록](https://github.com/taein0926/SafeAlley/blob/7a127846fc2384d7be235d78bf54a960d99c904c/README.md)
