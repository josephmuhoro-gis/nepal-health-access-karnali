// P2-01: Terrain and land cover for Jajarkot / Rukum West / Salyan
// Exports DEM, slope and land cover on the common 100 m UTM 44N grid.
// Population is exported by P2_01b_worldpop_export_sumpreserving.js.
var palikas = ee.FeatureCollection('projects/gisworld-483801/assets/nepal_study_palikas'); // 23 palikas
var study = palikas.geometry();
// Edge effect: model area extends 25 km beyond the study area
var aoi = study.buffer(25000).bounds();

print('Palikas loaded (expect 23):', palikas.size());
Map.centerObject(study, 9);
Map.addLayer(palikas.style({color: 'red', fillColor: '00000000'}), {}, 'Study palikas');
Map.addLayer(ee.FeatureCollection([ee.Feature(aoi)]).style({color: 'blue', fillColor: '00000000'}), {}, 'Model area (25 km buffer)');

// --- Terrain: Copernicus GLO-30 ---
var demCol = ee.ImageCollection('COPERNICUS/DEM/GLO30').select('DEM');
var dem = demCol.mosaic().setDefaultProjection(demCol.first().select(0).projection()).clip(aoi);
var slope = ee.Terrain.slope(dem);
Map.addLayer(dem, {min: 100, max: 5000, palette: ['green', 'yellow', 'brown', 'white']}, 'DEM', false);
Map.addLayer(slope, {min: 0, max: 45}, 'Slope (deg)', false);

// --- Land cover: ESA WorldCover 2021 ---
var lc = ee.Image('ESA/WorldCover/v200/2021').select('Map').clip(aoi);

// --- Exports (UTM 44N, 100 m, same grid for every layer) ---
var common = {region: aoi, crs: 'EPSG:32644', scale: 100, maxPixels: 1e10, folder: 'gis_portfolio_p2'};
Export.image.toDrive(Object.assign({image: dem.rename('dem_m').toFloat(), description: 'dem_glo30_100m'}, common));
Export.image.toDrive(Object.assign({image: slope.rename('slope_deg').toFloat(), description: 'slope_100m'}, common));
Export.image.toDrive(Object.assign({image: lc.toByte(), description: 'worldcover_2021_100m'}, common));
