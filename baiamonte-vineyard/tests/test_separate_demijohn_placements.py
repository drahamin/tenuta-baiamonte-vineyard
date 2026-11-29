from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_grecanico_demijohns_are_three_physical_palmento_vessels():
    migration = (ROOT / "db/migrations/237_separate_grecanico_demijohn_placements.sql").read_text(encoding="utf-8")
    for code in ("DJ-GRC-T-01", "DJ-GRC-T-02", "DJ-GRC-T-03"):
        assert code in migration
    assert "CREATE TABLE IF NOT EXISTS cellar_lot_placements" in migration
    assert "'DJ-GRC-T-SET' AND c.active=1" in migration
    assert "c.status='retired',c.active=0" in migration
    assert "'Baiamonte Palmento'" in migration
    assert "51.300,'provisional'" in migration
    assert "w.volume_l=153.900" in migration
    assert "fill_pct_each',95" in migration


def test_palmento_records_keep_other_physical_vessels_separate():
    migration = (ROOT / "db/migrations/237_separate_grecanico_demijohn_placements.sql").read_text(encoding="utf-8")
    assert "c.code='T-04'" in migration
    assert "c.capacity_l=300.00" in migration
    assert "'PAL-NM-T-300'" in migration
    assert "'NM-2026-01-T'" in migration
    assert "'NM-2026-01-T'" in migration
    assert "volume_l=200.000" in migration
    assert "recorded_volume_l=200.000" in migration
    assert "nerello_2026_tail_fill_pct',66.7" in migration


def test_cellar_reads_placement_volume_without_copying_whole_lot_volume():
    dashboard = (ROOT / "app/domains/cellar_routes.py").read_text(encoding="utf-8")
    display = (ROOT / "app/display_data.py").read_text(encoding="utf-8")
    for source in (dashboard, display):
        assert "LEFT JOIN cellar_lot_placements lp" in source
        assert "CASE WHEN lp.id IS NOT NULL THEN COALESCE(lp.recorded_volume_l,cp.manual_volume_l)" in source
        assert "lp.volume_status placement_volume_status" in source
    assert "UPDATE cellar_lot_placements SET recorded_volume_l" in dashboard


def test_assigned_vessels_with_unknown_fill_remain_visible():
    main = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
    tv = (ROOT / "app/static/display.js").read_text(encoding="utf-8")
    assert "assigned=Boolean(tank.wine_lot_id)" in main
    assert "tank.wine_lot_id&&String(tank.status||'').toLowerCase()==='in_use'" in tv


def test_vineyard_records_describe_each_physical_vessel():
    html = (ROOT / "app/static/index.html").read_text(encoding="utf-8")
    javascript = (ROOT / "app/static/assets/cellar.js").read_text(encoding="utf-8")
    assert "every physical vessel has its own record and code" in html
    assert "Each tank, barrel or demijohn has its own physical record" in javascript
