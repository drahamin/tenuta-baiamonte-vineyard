import json
from pathlib import Path
from unittest.mock import patch

from app import main


ROOT = Path(__file__).resolve().parents[1]


def test_atlas_uses_official_cadastral_reference_at_close_zoom():
    source = (ROOT / "app" / "static" / "app.js").read_text()

    assert "wms.cartografia.agenziaentrate.gov.it/inspire/wms/ows01.php" in source
    assert "CP.CadastralParcel,codice_plla,fabbricati" in source
    assert "code:'EPSG:4258'" in source
    assert "version:'1.1.1'" in source
    assert "minZoom:17" in source
    assert "Official cadastral reference" in source
    assert "Baiamonte property boundaries" in source
    assert "let cadastral=null,cadastralFailed=false" in source
    assert "Optional cadastral reference could not initialize" in source
    assert "if(cadastral)overlays['Official cadastral reference']=cadastral" in source


def test_atlas_explains_reference_and_verified_geometry_are_distinct():
    markup = (ROOT / "app" / "static" / "index.html").read_text()

    assert "official Agenzia delle Entrate cadastral reference" in markup
    assert "Dashed gold lines mark saved land boundaries" in markup
    assert "Only sourced planting polygons show where vines are" in markup


def test_atlas_can_trace_and_save_gold_baiamonte_boundaries():
    source = (ROOT / "app" / "static" / "app.js").read_text()
    styles = (ROOT / "app" / "static" / "app.css").read_text()

    assert "setupParcelBoundaryEditor" in source
    assert "Trace Baiamonte boundary" in source
    assert "data-boundary-undo" in source
    assert "color:'#f2cf45'" in source
    assert ".parcel-boundary-editor" in styles


def test_atlas_mobile_map_keeps_saved_land_visible_and_controls_compact():
    source = (ROOT / "app" / "static" / "app.js").read_text()
    performance = (ROOT / "app" / "static" / "assets" / "performance.js").read_text()
    styles = (ROOT / "app" / "static" / "app.css").read_text()
    atlas_styles = (ROOT / "app" / "static" / "control-center.css").read_text()

    assert "function geometryCenter" in performance
    assert "geometryCenter(row.geometry_geojson)" in source
    assert "${boundaryParcels.length}/${parcels.length} official land" in source
    assert "${registeredParcels.length} with registered vineyard area" in source
    assert "<legend>Map layers</legend>" in source
    assert "if(!savedView||compactMap)fitLand()" in source
    assert "attributionControl:false" in source
    assert "prefix:false" in source
    assert ".estate-parcel-map .leaflet-control-attribution" in styles
    assert ".estate-map-panel.atlas-map-expanded" in atlas_styles


def test_legacy_svg_styles_do_not_override_leaflet_parcel_positioning():
    source = (ROOT / "app" / "static" / "app.js").read_text()
    styles = (ROOT / "app" / "static" / "control-center.css").read_text()

    assert "permanent:true" in source
    assert "Land boundary (outline)" in source
    assert ".estate-parcel-map>svg{" in styles
    assert ".estate-parcel-map .leaflet-pane>svg,.estate-parcel-map .leaflet-pane>canvas{max-width:none;max-height:none}" in styles
    assert ".estate-parcel-map svg{" not in styles
    assert ".estate-parcel-map polygon" not in styles


def test_atlas_separates_official_land_parcels_from_building_units():
    backend = (ROOT / "app" / "main.py").read_text()
    prediction_sources = (ROOT / "app" / "prediction_sources.py").read_text()
    migration = (ROOT / "db" / "migrations" / "215_reconcile_cadastral_land_and_buildings.sql").read_text()

    assert '"buildings": buildings' in backend
    assert "record_type='land'" in backend
    assert "record_type='land'" in prediction_sources
    assert "parcel_number IN ('94','95')" in migration
    assert "'83','78','land'" in migration
    assert "contract_protocol,tenure_start" in backend
    assert "Registration / contract protocol" in (ROOT / "app" / "static" / "app.js").read_text()


def test_atlas_uses_distinct_evidence_layers_and_preserves_register_alias():
    source = (ROOT / "app" / "static" / "app.js").read_text()
    performance = (ROOT / "app" / "static" / "assets" / "performance.js").read_text()
    assert "['83/76','83/77','83/78','83/93']" in source
    assert "Registered vine footprints" in source
    assert "New vines · pending registration" in source
    assert "Grenache (Alicante in the register)" in source
    assert "Land boundary · not a vineyard footprint" in source
    assert "vineyardArea:atlas.vineyard_area" in performance
    assert "'Baiamonte property boundaries':landLayer,'Operational blocks':blockLayer" in source
    assert "checkbox.disabled=layerAvailability[name]===false" in source
    assert "event.key==='Escape'" in source


def test_working_boundaries_are_separate_authenticated_layers(tmp_path):
    official = {
        "official_current_area_m2": 9144,
        "parcel_vineyard_area_m2": {"83/76": 1685, "83/77": 93, "83/93": 7366},
        "planting_footprints": {"registered": [], "pending": []},
    }
    fixture = tmp_path / "private-overlay.json"
    polygon = {"type": "Polygon", "coordinates": [[[1, 2], [2, 2], [2, 3], [1, 2]]]}
    features = [
        {"type": "Feature", "id": f"sample-{i}", "geometry": polygon,
         "properties": {"classification": "older_visible_rows" if i < 6 else "pending_registration"}}
        for i in range(7)
    ]
    snapshot = {"revision": "2026-01-01", "purpose": "working_vine_boundaries", "imagery": [], "features": features}
    fixture.write_text(json.dumps(snapshot), encoding="utf-8")
    with patch.object(main, "ATLAS_WORKING_VINES_PATH", fixture), patch.object(main, "fetch_all", return_value=[]), patch.object(main, "fetch_one", return_value={}), patch.object(
        main, "atlas_official_sources", return_value={}
    ), patch.object(main, "authoritative_estate_facts", return_value={"vineyard": official}):
        atlas = main.vineyard_atlas()

    assert atlas["vineyard_area"] == official
    assert atlas["official_facts"]["vineyard"] == official
    assert atlas["working_vine_map"] == snapshot
    assert "imagery_review" not in atlas
    with patch.object(main, "ATLAS_WORKING_VINES_PATH", tmp_path / "absent.json"):
        assert main.load_atlas_working_vines() == {}
    fixture.write_text(json.dumps({**snapshot, "purpose": "imagery_only"}), encoding="utf-8")
    with patch.object(main, "ATLAS_WORKING_VINES_PATH", fixture):
        assert main.load_atlas_working_vines() == {}

    route = next(route for route in main.app.routes if getattr(route, "path", None) == "/api/v1/vineyard/atlas")
    assert route.methods == {"GET"} and route.dependencies[0].dependency is main.authorize
    assert not (ROOT / "app" / "static" / "atlas_working_vines.json").exists()
    assert not (ROOT / "app" / "data" / "atlas_working_vines.json").exists()
    source = (ROOT / "app" / "static" / "app.js").read_text()
    assert "'Older vines · working boundaries':workingOlderLayer" in source
    assert "'Pending registration · working boundaries':workingPendingLayer" in source
    assert "map.createPane('workingVinesPane')" in source
    assert "Imagery Review" not in source


def test_atlas_exposes_one_record_per_mapped_block_and_preserves_unknown_counts():
    polygon = [[[1, 2], [2, 2], [2, 3], [1, 2]]]
    geometry = {"type": "MultiPolygon", "coordinates": [polygon, polygon]}
    blocks = [
        {"id": "a", "code": "A", "varieties": "Grenache", "vine_count": 50, "geometry_geojson": geometry},
        {"id": "b", "code": "B", "varieties": None, "vine_count": None, "geometry_geojson": None},
    ]
    def fetch(sql, _params):
        if "FROM vineyard_blocks b" in sql:
            assert "b.vine_count" in sql and "b.planted_year" in sql
            assert "GROUP_CONCAT(DISTINCT v.name" in sql and "WHERE bv.block_id=b.id" in sql
            return blocks
        return []

    with patch.object(main, "fetch_all", side_effect=fetch), patch.object(main, "fetch_one", return_value={}), patch.object(
        main, "atlas_official_sources", return_value={}
    ), patch.object(main, "authoritative_estate_facts", return_value={"vineyard": {}}):
        assert main.vineyard_atlas()["blocks"] == blocks
