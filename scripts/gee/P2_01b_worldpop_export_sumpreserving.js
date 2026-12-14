// P2_01b  WorldPop 2020 age-sex -> 100 m UTM grid, POPULATION-PRESERVING export (v2)
// Project 2: Health access after the Jajarkot earthquake (Karnali, Nepal)
//
// Method: convert counts to density (people per m2) on the native grid, average the
// density onto the 100 m UTM grid (area-weighted mean), then multiply by the 100 m cell
// area (10,000 m2). This conserves the total. The check below compares study-area totals.
//
// Output grid matches the other rasters: EPSG:32644, 100 m,
// origin (547300, 3248700), 1453 columns x 1576 rows.

var palikas = ee.FeatureCollection('projects/gisworld-483801/assets/nepal_study_palikas');

var col = ee.ImageCollection('WorldPop/GP/100m/pop_age_sex')
  .filter(ee.Filter.eq('country', 'NPL'))
  .filter(ee.Filter.eq('year', 2020));
var proj = col.first().select('population').projection();   // native WorldPop grid
var wp = col.mosaic().setDefaultProjection(proj);

// Three analysis bands (same names as the first export)
var total = wp.select('population');
var women = wp.select(['F_15','F_20','F_25','F_30','F_35','F_40','F_45']).reduce(ee.Reducer.sum());
var kids  = wp.select(['F_0','F_1','M_0','M_1']).reduce(ee.Reducer.sum());
var native = ee.Image.cat([total.rename('pop_total'),
                           women.rename('women_15_49'),
                           kids.rename('children_u5')]).setDefaultProjection(proj);

// Counts -> density (people per m2) on the native grid
var nativeArea = ee.Image.pixelArea().reproject(proj);
var density = native.divide(nativeArea).setDefaultProjection(proj);

// Area-weighted mean density on the 100 m UTM grid, times the cell area
var grid100 = density
  .reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 1024})
  .reproject({crs: 'EPSG:32644', crsTransform: [100, 0, 547300, 0, -100, 3248700]})
  .multiply(10000);

// Check: study-area totals should agree within a few percent
var nativeSum = native.reduceRegion({reducer: ee.Reducer.sum(), geometry: palikas.geometry(),
                                     crs: proj, scale: proj.nominalScale(), maxPixels: 1e10});
var gridSum = grid100.reduceRegion({reducer: ee.Reducer.sum(), geometry: palikas.geometry(),
                                    crs: 'EPSG:32644', scale: 100, maxPixels: 1e10});
print('Study-area totals, native WorldPop grid:', nativeSum);
print('Study-area totals, new 100 m grid:', gridSum);

// Export (run it from the Tasks tab once the totals agree)
var region = ee.Geometry.Rectangle([547300, 3091100, 692600, 3248700], 'EPSG:32644', false);
Export.image.toDrive({
  image: grid100.toFloat(),
  description: 'worldpop_2020_age_sex_100m_v2',
  fileNamePrefix: 'worldpop_2020_age_sex_100m_v2',
  region: region,
  crs: 'EPSG:32644',
  crsTransform: [100, 0, 547300, 0, -100, 3248700],
  maxPixels: 1e10,
  fileFormat: 'GeoTIFF'
});
