# 검색 처리와 캐시

## 도로 그래프와 공간 조회 최적화

- `generate_route_candidates`는 검색마다 `prepare_route`를 한 번 실행해 최단·맞춤 후보가 같은 그래프와 스냅 좌표를 공유합니다. 숨겨진 균형 후보나 다양성 penalty를 추가하지 않습니다.
- `ROUTE_GRAPH_CACHE_SECONDS=300` (기본 5분, `0`이면 비활성화): 프로세스 메모리에 도로 source별 읽기 전용 `RoadGraph`와 보행/교차로 메타데이터를 보관해, 반복 검색마다 `road_segments` 전체(약 16,587개 구간)를 PostGIS에서 GeoJSON으로 변환·재구축하지 않습니다.
- `get_osm_road_viewbox()` 역시 `ROUTE_GRAPH_CACHE_SECONDS` 동안 경계 상자(bounding box)를 메모리에 보관해, 건물/장소 검색 시 `road_segments` 전체 범위 계산이 매번 반복되지 않게 합니다.
- `find_nearest_road_node()`는 먼저 기존 GiST 공간 인덱스(`ix_road_segments_geom_gist`)를 타는 반경 600m(`ST_DWithin`) 조건으로 가장 가까운 노드를 찾고, 600m 안에 도로가 없을 때만 전체 테이블 조회로 fallback해 기존 스냅 거리 초과 오류(`SnapDistanceExceededError`)를 그대로 유지합니다.
- 그래프·경계 캐시는 잠금(`Lock`)으로 보호하며 빈 결과나 DB 오류는 저장하지 않습니다. 도로망 데이터를 갱신한 뒤에는 `ROUTE_GRAPH_CACHE_SECONDS` 경과 또는 백엔드 재시작으로 새 데이터를 반영합니다.

현재 보행 우선/시설·계단·건널목 비용은 [routing.md](routing.md)를 따릅니다.

## 문장 해석 캐시

- OLLAMA_KEEP_ALIVE=10m: 검색 사이 모델 유지 시간.
- OLLAMA_INTENT_CACHE_SECONDS=300: 검증된 해석만 프로세스 메모리에 저장, 0이면 비활성화.
- 최대 128개, 재시작 시 초기화. 장소/도로/추천/사용자 선호 결과는 이 캐시에 포함하지 않습니다.
- 문장·모델·주소·지시문을 구분하고 실패는 저장하지 않습니다.
- 반환 객체를 복사하고 캐시 접근은 잠금으로 보호합니다.
- 같은 문장의 동시 첫 요청은 각각 모델 호출을 할 수 있습니다.
- 로그에는 적중/처리시간만 남기며 문장·장소·user_id를 기록하지 않습니다.

새 문장/모델 초기 로딩은 별도 시간이 필요합니다. 예전 PC/모델의 초 단위 수치를
현재 서버 성능 보장으로 사용하지 않습니다. 측정할 때 모델 준비 상태,
해석·장소 조회·그래프·후보 탐색·집계를 분리하고 같은 데이터/문장 조건에서 비교합니다.

## 선택 저장

후보 선택은 기존 route-selections API를 사용합니다.
지원되는 지표만 학습하고 알 수 없는 필드의 방향을 임의 생성하지 않습니다.
브라우저의 제한된 재시도와 같은 선택 payload를 사용하며 마지막 사용자의 선택을 유지합니다.

[테스트](testing.md), [자연어 해석](natural-language.md).
