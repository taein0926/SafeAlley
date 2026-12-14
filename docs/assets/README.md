# 서비스 구성도

[서비스 구성도 SVG](service-architecture.svg)는 브라우저의 웹·OSM 타일 요청, 서비스 VM의 API·DB, VM 전용 SSH 터널로 연결된 GPU 서버의 추론 흐름을 보여줍니다. 별도 작업 환경의 `data_pipeline/`은 도로망·건물·안전시설 데이터를 VM의 PostgreSQL·PostGIS에 적재합니다. VM의 날씨 배치도 같은 DB를 갱신합니다. 세 모델 API의 포트 매핑과 운영 절차는 [서버 AI 연결](../ai-setup.md)과 [분리형 서버 운영 안내](../../deployment/server-operations.md)에 기록합니다.

## 로고 출처

- [React 공식 웹사이트 로고 컴포넌트](https://github.com/reactjs/react.dev/blob/main/src/components/Logo.tsx)
- [FastAPI 공식 문서 아이콘](https://fastapi.tiangolo.com/img/favicon.png)
- [PostgreSQL 17 공식 프레스 키트](https://www.postgresql.org/about/press/presskit17/#images-and-logos)
- [Docker 공식 브랜드 가이드](https://www.docker.com/company/newsroom/media-resources/)
- [Ollama 공식 이미지](https://ollama.com/public/ollama.png)
- [Python Software Foundation 공식 로고](https://www.python.org/community/logos/)
- OpenStreetMap 공식 로고는 Ken Vermette의 [원본](https://wiki.openstreetmap.org/wiki/File:Openstreetmap_logo.svg)을 사용합니다. [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)

브라우저·날씨·받아쓰기·조건 카드에는 기능을 나타내는 아이콘을 사용합니다. 로고는 SVG에 포함되어 있어 이미지를 외부에서 불러오지 않습니다.
