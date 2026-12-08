# Laya 4차 모델 구성

안전골목길의 입력 중 조건 미리보기 구성 모델은 **Laya 4차**다. 체크포인트는 `Laya4_best3300`이다. 입력 문장에서 거리, 안전시설, 가로등, CCTV, 계단, 건널목, 육교, 시간대 등 8개 조건을 해석한다. 최종 길찾기 요청의 문장 해석은 Gemma가 담당한다.

[아키텍처](architecture.md)와 [Laya 제공자 문서](laya-preview-provider.md)에 나오는 PC Laya 설명은 이전 구성 기록이다.
