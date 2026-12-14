from contextlib import contextmanager

import psycopg
import pytest

from app.core.config import Settings
from app.repositories import place_repository, road_repository
from app.repositories.road_repository import NearestRoadNode, RoutingRoadSegment
from app.services import route_service


@pytest.fixture(autouse=True)
def isolated_search_caches():
    route_service.clear_road_graph_cache()
    place_repository.clear_osm_road_viewbox_cache()
    yield
    route_service.clear_road_graph_cache()
    place_repository.clear_osm_road_viewbox_cache()


def _sample_segments() -> list[RoutingRoadSegment]:
    return [
        RoutingRoadSegment(
            id=1,
            source_id="seg-1",
            name="테스트길",
            source_node_id=101,
            target_node_id=102,
            forward_allowed=True,
            reverse_allowed=True,
            length_m=100.0,
            streetlight_score=50.0,
            cctv_score=50.0,
            population_score=50.0,
            safety_score=50.0,
            streetlight_data_available=True,
            walkability_factor=1.0,
            crossing_node_ids=(),
            is_steps=False,
            sidewalk_confirmed=True,
            incline_percent=None,
            source_x=100.0,
            source_y=200.0,
            target_x=200.0,
            target_y=200.0,
            coordinates=((126.67, 37.46), (126.68, 37.46)),
            pedestrian_version="ped-v1",
            pedestrian_reference_version="pedestrian-reference-v1",
        )
    ]


def test_prepare_route_caches_graph_across_requests_and_respects_ttl(monkeypatch):
    settings = Settings(route_graph_cache_seconds=60)
    monkeypatch.setattr(route_service, "get_settings", lambda: settings)
    clock = [0.0]
    monkeypatch.setattr(route_service, "monotonic", lambda: clock[0])

    load_calls = []

    def fake_segments(*, source=None):
        load_calls.append(source)
        return _sample_segments()

    snap_start = NearestRoadNode(101, 100.0, 200.0, 126.67, 37.46, 5.0)
    snap_end = NearestRoadNode(102, 200.0, 200.0, 126.68, 37.46, 5.0)
    monkeypatch.setattr(
        route_service,
        "find_nearest_road_node",
        lambda lon, lat, source=None: snap_start if lon < 126.675 else snap_end,
    )
    monkeypatch.setattr(route_service, "list_routing_road_segments", fake_segments)

    first = route_service.prepare_route(126.67, 37.46, 126.68, 37.46, source="osm")
    second = route_service.prepare_route(126.67, 37.46, 126.68, 37.46, source="osm")
    assert first.graph is second.graph
    assert first.intersection_data_available is True
    assert load_calls == ["osm"]

    # Distinct source keeps a separate cache entry.
    route_service.prepare_route(126.67, 37.46, 126.68, 37.46, source=None)
    assert load_calls == ["osm", None]

    # Expired TTL reloads from repository.
    clock[0] = 61.0
    third = route_service.prepare_route(126.67, 37.46, 126.68, 37.46, source="osm")
    assert third.graph is not first.graph
    assert load_calls == ["osm", None, "osm"]

    # Setting TTL to 0 disables caching.
    settings.route_graph_cache_seconds = 0
    route_service.prepare_route(126.67, 37.46, 126.68, 37.46, source="osm")
    route_service.prepare_route(126.67, 37.46, 126.68, 37.46, source="osm")
    assert len(load_calls) == 5


def test_prepare_route_does_not_cache_empty_road_graph(monkeypatch):
    monkeypatch.setattr(
        route_service,
        "find_nearest_road_node",
        lambda *_args, **_kwargs: NearestRoadNode(101, 0.0, 0.0, 126.67, 37.46, 5.0),
    )
    calls = [0]

    def fake_segments(*, source=None):
        calls[0] += 1
        return [] if calls[0] == 1 else _sample_segments()

    monkeypatch.setattr(route_service, "list_routing_road_segments", fake_segments)

    with pytest.raises(route_service.RoutingDataNotFoundError):
        route_service.prepare_route(126.67, 37.46, 126.68, 37.46)
    prepared = route_service.prepare_route(126.67, 37.46, 126.68, 37.46)
    assert len(prepared.graph.nodes) == 2
    assert calls[0] == 2


def test_find_nearest_road_node_uses_spatial_prefilter_and_falls_back(monkeypatch):
    executed = []
    responses = [
        {"node_id": 10, "x": 1.0, "y": 2.0, "longitude": 126.67, "latitude": 37.46, "distance_m": 12.0},
    ]

    class Cursor:
        def execute(self, query, params):
            executed.append((query, params))

        def fetchone(self):
            return responses.pop(0) if responses else None

    class Connection:
        @contextmanager
        def cursor(self, **_):
            yield Cursor()

    @contextmanager
    def connect():
        yield Connection()

    monkeypatch.setattr(road_repository, "connect_database", connect)

    node = road_repository.find_nearest_road_node(126.67, 37.46, source="osm")
    assert node is not None and node.node_id == 10
    assert len(executed) == 1
    assert "ST_DWithin(road_segments.geom, input_point.geom, %s)" in executed[0][0]
    assert executed[0][1][-1] == road_repository._SNAP_PREFILTER_RADIUS_M

    # When nothing is inside 2 km, fall back to unbounded search to preserve exact snap error distance.
    executed.clear()
    responses.extend([
        None,
        {"node_id": 20, "x": 3.0, "y": 4.0, "longitude": 126.70, "latitude": 37.50, "distance_m": 4200.0},
    ])
    far_node = road_repository.find_nearest_road_node(126.60, 37.40, source="osm")
    assert far_node is not None and far_node.distance_m == 4200.0
    assert len(executed) == 2
    assert "ST_DWithin" in executed[0][0]
    assert "ST_DWithin" not in executed[1][0]


def test_get_osm_road_viewbox_caches_bounds_and_skips_errors(monkeypatch):
    settings = Settings(route_graph_cache_seconds=60)
    monkeypatch.setattr(place_repository, "get_settings", lambda: settings)
    clock = [0.0]
    monkeypatch.setattr(place_repository, "monotonic", lambda: clock[0])

    db_calls = [0]

    class Cursor:
        def execute(self, _query):
            db_calls[0] += 1

        def fetchone(self):
            if db_calls[0] == 1:
                raise psycopg.OperationalError("temporary error")
            return {"min_lon": 126.6, "min_lat": 37.4, "max_lon": 126.7, "max_lat": 37.5}

    class Connection:
        @contextmanager
        def cursor(self, **_):
            yield Cursor()

    @contextmanager
    def connect():
        yield Connection()

    monkeypatch.setattr(place_repository, "connect_database", connect)

    with pytest.raises(place_repository.PlaceRepositoryError):
        place_repository.get_osm_road_viewbox()
    assert db_calls[0] == 1

    bounds1 = place_repository.get_osm_road_viewbox()
    bounds2 = place_repository.get_osm_road_viewbox()
    assert bounds1 == (126.6, 37.4, 126.7, 37.5)
    assert bounds2 == bounds1
    assert db_calls[0] == 2

    clock[0] = 61.0
    place_repository.get_osm_road_viewbox()
    assert db_calls[0] == 3
