# Laya 조건 미리보기

조건 미리보기 모델은 **Laya 4차**입니다. 체크포인트 `Laya4_best3300`은 4차 학습의 3,300번째 업데이트에서 선택했습니다.

Laya는 사용자가 문장을 입력하는 동안 거리·안전시설·가로등·CCTV·계단·건널목·육교·시간대 8개 조건을 해석합니다. FastAPI가 결과를 검증·보정해 조건 카드로 돌려줍니다. 최종 길찾기 요청의 문장 해석은 Gemma가 담당합니다.

## 동작 확인

1. `GET /api/agent/intent-preview/status`에서 `enabled`, `configured`, `available`이 모두 `true`인지 확인합니다.
2. `POST /api/agent/intent-preview`에 테스트 문장을 보내 응답의 `model`과 `conditions` 8개를 확인합니다. HTTP 503은 모델 연결이나 응답 확인이 필요한 상태입니다.

이전 PC 모델 구성, 연결 절차 및 평가 결과는 [전환 이력](https://github.com/taein0926/SafeAlley/blob/bdb6a1745ff06b6586802f636f3f77b2aa011597/docs/laya-preview-provider.md)에 기록되어 있습니다. [서비스 구성도](architecture.md)
