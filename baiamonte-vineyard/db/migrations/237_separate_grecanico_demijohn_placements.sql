-- A wine lot can occupy more than one physical vessel. The legacy
-- current_container_id remains a compatibility pointer, while active
-- placements are the authoritative vessel-by-vessel record.
CREATE TABLE IF NOT EXISTS cellar_lot_placements (
  id CHAR(36) PRIMARY KEY,
  estate_id CHAR(36) NOT NULL,
  wine_lot_id CHAR(36) NOT NULL,
  container_id CHAR(36) NOT NULL,
  placed_at DATETIME(6) NOT NULL,
  released_at DATETIME(6) NULL,
  recorded_volume_l DECIMAL(12,3) NULL,
  volume_status ENUM('unknown','provisional','measured') NOT NULL DEFAULT 'unknown',
  notes TEXT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  KEY ix_cellar_placement_container_active (estate_id,container_id,released_at,placed_at),
  KEY ix_cellar_placement_lot_active (estate_id,wine_lot_id,released_at,placed_at),
  UNIQUE KEY uq_cellar_placement_event (wine_lot_id,container_id,placed_at),
  CONSTRAINT fk_cellar_placement_estate FOREIGN KEY (estate_id) REFERENCES estates(id) ON DELETE CASCADE,
  CONSTRAINT fk_cellar_placement_lot FOREIGN KEY (wine_lot_id) REFERENCES wine_lots(id) ON DELETE CASCADE,
  CONSTRAINT fk_cellar_placement_container FOREIGN KEY (container_id) REFERENCES cellar_containers(id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Replace the non-physical 275 L aggregate with three separately identified
-- glass vessels. "L54" is the owner's source notation. It is used as a
-- provisional 54 L capacity and must be verified from each vessel marking;
-- no fill volume is inferred from the old combined lot record.
INSERT INTO cellar_containers
  (id,estate_id,code,name,container_type,material,capacity_l,location,status,notes,active)
SELECT x.id,e.id,x.code,x.name,'demijohn','glass',54.00,'Baiamonte Palmento','in_use',
       'Separate physical demijohn for GRC-2026-01-T. Provisional 54 L capacity derived from the owner notation "L54"; verify the vessel marking. Owner confirmed 95% full on 29 November 2026.',1
FROM estates e
JOIN (
  SELECT '23700000-0000-4000-8000-000000000001' id,'DJ-GRC-T-01' code,'Grecanico tail · demijohn 1' name
  UNION ALL SELECT '23700000-0000-4000-8000-000000000002','DJ-GRC-T-02','Grecanico tail · demijohn 2'
  UNION ALL SELECT '23700000-0000-4000-8000-000000000003','DJ-GRC-T-03','Grecanico tail · demijohn 3'
) x
JOIN seasons s ON s.estate_id=e.id AND s.vintage_year=2026
JOIN wine_lots w ON w.season_id=s.id AND w.code='GRC-2026-01-T'
WHERE 1=1
ON DUPLICATE KEY UPDATE name=VALUES(name),container_type='demijohn',material='glass',
  capacity_l=54.00,location='Baiamonte Palmento',status='in_use',notes=VALUES(notes),active=1;

INSERT INTO cellar_lot_placements
  (id,estate_id,wine_lot_id,container_id,placed_at,recorded_volume_l,volume_status,notes)
SELECT x.placement_id,w.estate_id,w.id,c.id,'2026-09-28 00:00:00',51.300,'provisional',
       'Owner-confirmed placement in one of three separate L54 demijohns and owner-confirmed 95% fill. 51.3 L is derived from provisional 54 L capacity; verify each vessel marking. Do not divide or copy the former 275 L aggregate.'
FROM seasons s
JOIN wine_lots w ON w.season_id=s.id AND w.code='GRC-2026-01-T'
JOIN (
  SELECT '23700000-0000-4000-8000-000000000011' placement_id,'DJ-GRC-T-01' code
  UNION ALL SELECT '23700000-0000-4000-8000-000000000012','DJ-GRC-T-02'
  UNION ALL SELECT '23700000-0000-4000-8000-000000000013','DJ-GRC-T-03'
) x
JOIN cellar_containers c ON c.estate_id=w.estate_id AND c.code=x.code
WHERE s.vintage_year=2026
ON DUPLICATE KEY UPDATE released_at=NULL,recorded_volume_l=51.300,volume_status='provisional',notes=VALUES(notes);

INSERT INTO cellar_control_profiles
  (id,estate_id,container_id,reading_mode,sensor_status,manual_contents,manual_volume_l,manual_stage,manual_reading_at,manual_updated_at,updated_by)
SELECT x.profile_id,c.estate_id,c.id,'manual','not_configured','Grecanico 2026 tail wine',51.300,
       'aging_no_intervention','2026-09-28 00:00:00','2026-09-28 00:00:00','Owner vessel correction 2026-11-29'
FROM (
  SELECT '23700000-0000-4000-8000-000000000021' profile_id,'DJ-GRC-T-01' code
  UNION ALL SELECT '23700000-0000-4000-8000-000000000022','DJ-GRC-T-02'
  UNION ALL SELECT '23700000-0000-4000-8000-000000000023','DJ-GRC-T-03'
) x
JOIN cellar_containers c ON c.code=x.code
WHERE 1=1
ON DUPLICATE KEY UPDATE manual_contents=VALUES(manual_contents),manual_volume_l=51.300,
  manual_stage=VALUES(manual_stage),manual_temp_c=NULL,manual_density_sg=NULL,manual_brix=NULL,
  manual_babo=NULL,manual_ph=NULL,manual_reading_at=VALUES(manual_reading_at),
  manual_updated_at=VALUES(manual_updated_at),updated_by=VALUES(updated_by);

INSERT INTO cellar_operations
  (id,estate_id,season_id,wine_lot_id,container_id,operation_at,operation_type,amount,unit,notes)
SELECT x.operation_id,w.estate_id,s.id,w.id,c.id,'2026-09-28 00:00:00',
       'Racking to Baiamonte Palmento demijohn',51.300,'L',
       'One of three separately recorded demijohn destinations. Owner confirmed 95% fill; 51.3 L is derived from provisional 54 L capacity pending vessel-mark verification.'
FROM seasons s
JOIN wine_lots w ON w.season_id=s.id AND w.code='GRC-2026-01-T'
JOIN (
  SELECT '23700000-0000-4000-8000-000000000031' operation_id,'DJ-GRC-T-01' code
  UNION ALL SELECT '23700000-0000-4000-8000-000000000032','DJ-GRC-T-02'
  UNION ALL SELECT '23700000-0000-4000-8000-000000000033','DJ-GRC-T-03'
) x
JOIN cellar_containers c ON c.estate_id=w.estate_id AND c.code=x.code
WHERE s.vintage_year=2026
ON DUPLICATE KEY UPDATE container_id=VALUES(container_id),amount=51.300,unit='L',notes=VALUES(notes);

UPDATE cellar_containers c
SET c.status='retired',c.active=0,
    c.notes=CONCAT_WS('\n',NULLIF(c.notes,''),'Superseded 29 November 2026 by three physical demijohn records DJ-GRC-T-01 through DJ-GRC-T-03. This aggregate is not a vessel and must not appear as occupied.')
WHERE c.code='DJ-GRC-T-SET' AND c.active=1;

UPDATE cellar_control_profiles cp
JOIN cellar_containers c ON c.id=cp.container_id AND c.code='DJ-GRC-T-SET'
SET cp.manual_volume_l=NULL,cp.manual_contents=NULL,cp.manual_stage='retired',
    cp.manual_temp_c=NULL,cp.manual_density_sg=NULL,cp.manual_brix=NULL,cp.manual_babo=NULL,cp.manual_ph=NULL,
    cp.manual_updated_at='2026-11-29 00:00:00',cp.updated_by='Owner vessel correction 2026-11-29';

UPDATE cellar_operations o
JOIN cellar_containers c ON c.id=o.container_id AND c.code='DJ-GRC-T-SET'
SET o.notes=CONCAT_WS('\n',NULLIF(o.notes,''),'Historical aggregate transfer record only; superseded by three physical destination operations. It is not a fourth vessel.')
WHERE o.id='19400000-0000-4000-8000-000000000002';

UPDATE wine_lots w
JOIN seasons s ON s.id=w.season_id AND s.vintage_year=2026
JOIN cellar_containers c ON c.estate_id=w.estate_id AND c.code='DJ-GRC-T-01'
SET w.current_container_id=c.id,w.volume_l=153.900,
    w.notes=CONCAT_WS('\n',NULLIF(w.notes,''),'29 November 2026 vessel correction: the wine occupies three separate demijohns at Baiamonte Palmento. Each is owner-confirmed 95% full; 51.3 L per vessel and 153.9 L total are derived from provisional 54 L capacities pending vessel-mark verification. Active cellar_lot_placements are authoritative.')
WHERE w.code='GRC-2026-01-T'
  AND COALESCE(w.notes,'') NOT LIKE '%29 November 2026 vessel correction:%';

INSERT INTO audit_events (estate_id,actor,action,entity_type,entity_id,after_data)
SELECT e.id,'migration-237','separate_grecanico_demijohn_placements','wine_lot','GRC-2026-01-T',
       JSON_OBJECT('physical_vessels',JSON_ARRAY('DJ-GRC-T-01','DJ-GRC-T-02','DJ-GRC-T-03'),
                   'fill_pct_each',95,'derived_volume_l_each',51.3,'combined_volume_l',153.9,
                   'capacity_l_each',54,'capacity_status','provisional_from_L54_notation','location','Baiamonte Palmento',
                   'retired_aggregate','DJ-GRC-T-SET')
FROM estates e WHERE NOT EXISTS (
  SELECT 1 FROM audit_events a WHERE a.estate_id=e.id AND a.actor='migration-237'
  AND a.action='separate_grecanico_demijohn_placements'
);

-- Owner location/capacity correction for the separate 2025 Grenache vessel.
UPDATE cellar_containers c
JOIN wine_lots w ON w.current_container_id=c.id AND w.code='2025-GRN-C01'
SET c.capacity_l=300.00,c.location='Baiamonte Palmento',c.status='in_use',c.active=1,
    c.name='Tank 4 · Grenache 2025 · 300 L',
    c.notes=CONCAT_WS('\n',NULLIF(c.notes,''),'Owner correction 29 November 2026: physical 300 L tank located in Baiamonte Palmento.')
WHERE c.code='T-04';

UPDATE cellar_control_profiles cp
JOIN cellar_containers c ON c.id=cp.container_id AND c.code='T-04'
SET cp.manual_contents='Grenache 2025',cp.manual_volume_l=225.000,cp.manual_stage='aging',
    cp.manual_updated_at='2026-11-29 00:00:00',cp.updated_by='Owner location correction 2026-11-29';

-- The Nerello tail is a distinct fraction in an additional physical 300 L
-- tank at the Palmento. The owner confirmed 200 L; the physical tank number,
-- material and transfer date were not supplied.
INSERT INTO cellar_containers
  (id,estate_id,code,name,container_type,material,capacity_l,location,status,notes,active)
SELECT '23700000-0000-4000-8000-000000000004',e.id,'PAL-NM-T-300',
       'Nerello Mascalese 2026 tail · 300 L tank','tank',NULL,300.00,
       'Baiamonte Palmento','in_use',
       'Separate physical 300 L tank holding 200 L of the 2026 Nerello tail at 66.7% fill. Physical tank number, material and transfer date were not supplied.',1
FROM estates e
WHERE 1=1
ON DUPLICATE KEY UPDATE name=VALUES(name),capacity_l=300.00,location=VALUES(location),status='in_use',notes=VALUES(notes),active=1;

INSERT INTO wine_lots
  (id,estate_id,season_id,code,name,stage,volume_l,variety_summary,current_container_id,started_at,notes)
SELECT '23700000-0000-4000-8000-000000000041',s.estate_id,s.id,'NM-2026-01-T',
       'Nerello Mascalese 2026 · tail','aging',200.000,'Nerello Mascalese',c.id,NULL,
       'Owner-confirmed separate 2026 Nerello tail fraction: 200 L in an additional 300 L tank at Baiamonte Palmento. Physical tank number and transfer date remain unknown.'
FROM seasons s
JOIN cellar_containers c ON c.estate_id=s.estate_id AND c.code='PAL-NM-T-300'
WHERE s.vintage_year=2026
ON DUPLICATE KEY UPDATE name=VALUES(name),stage='aging',volume_l=200.000,variety_summary=VALUES(variety_summary),
  current_container_id=VALUES(current_container_id),notes=VALUES(notes);

INSERT INTO cellar_lot_placements
  (id,estate_id,wine_lot_id,container_id,placed_at,recorded_volume_l,volume_status,notes)
SELECT '23700000-0000-4000-8000-000000000014',w.estate_id,w.id,c.id,
       '2026-11-29 00:00:00',200.000,'measured',
       'Current location and 200 L volume confirmed 29 November 2026. Actual transfer date was not supplied; placed_at records the confirmation date, not a claimed transfer time.'
FROM wine_lots w
JOIN seasons s ON s.id=w.season_id AND s.vintage_year=2026
JOIN cellar_containers c ON c.estate_id=w.estate_id AND c.code='PAL-NM-T-300'
WHERE w.code='NM-2026-01-T'
ON DUPLICATE KEY UPDATE released_at=NULL,recorded_volume_l=200.000,volume_status='measured',notes=VALUES(notes);

INSERT INTO cellar_control_profiles
  (id,estate_id,container_id,reading_mode,sensor_status,manual_contents,manual_volume_l,manual_stage,manual_reading_at,manual_updated_at,updated_by)
SELECT '23700000-0000-4000-8000-000000000024',c.estate_id,c.id,'manual','not_configured',
       'Nerello Mascalese 2026 tail',200.000,'aging',NULL,'2026-11-29 00:00:00','Owner volume/location confirmation 2026-11-29'
FROM cellar_containers c WHERE c.code='PAL-NM-T-300'
ON DUPLICATE KEY UPDATE manual_contents=VALUES(manual_contents),manual_volume_l=200.000,manual_stage='aging',
  manual_reading_at=NULL,manual_updated_at=VALUES(manual_updated_at),updated_by=VALUES(updated_by);

INSERT INTO audit_events (estate_id,actor,action,entity_type,entity_id,after_data)
SELECT e.id,'migration-237','record_palmento_cellar_placements','cellar_location','Baiamonte Palmento',
       JSON_OBJECT('grecanico_demijohns',3,'grenache_2025_tank_l',300,'grenache_2025_recorded_volume_l',225,
                   'nerello_2026_tail_tank_l',300,'nerello_2026_tail_volume_l',200,'nerello_2026_tail_fill_pct',66.7)
FROM estates e WHERE NOT EXISTS (
  SELECT 1 FROM audit_events a WHERE a.estate_id=e.id AND a.actor='migration-237'
  AND a.action='record_palmento_cellar_placements'
);
