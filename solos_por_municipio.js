/**
 * BioCrédito Agro — médias de solo por município (SoilGrids 2.0 + MapBiomas Solo Coleção 3)
 *
 * Como usar:
 *   1. Abra https://code.earthengine.google.com (conta Google registrada no Earth Engine).
 *   2. Cole este script inteiro no editor e clique em "Run".
 *   3. Confira o painel "Console" (nomes das bandas e uma amostra de 5 municípios).
 *   4. Na aba "Tasks", clique em "RUN" na tarefa "solos_por_municipio_BR" e confirme.
 *   5. O CSV aparece no seu Google Drive, na pasta "BioCredito_Agro". Envie esse CSV.
 *
 * Saída: um CSV com uma linha por município e as colunas descritas em COLUNAS DE SAÍDA, no fim.
 * Fontes: SoilGrids 2.0 (Poggio et al., 2021, CC BY 4.0) e MapBiomas Solo Coleção 3 beta
 * (MapBiomas, CC BY-SA). Citar as duas no app e no artigo.
 */

// ===================================================================== CONFIGURAÇÃO
// Limites municipais. Padrão: FAO GAUL 2015 nível 2 (já está no Earth Engine).
// Melhor opção: subir a Malha Municipal do IBGE como asset (Assets > NEW > Shape files) e
// colocar o caminho abaixo, com os nomes das colunas do IBGE.
var ASSET_IBGE = null;                 // ex.: 'users/SEU_USUARIO/BR_Municipios_2024'
var COL_IBGE_CODIGO = 'CD_MUN';        // código IBGE do município (7 dígitos)
var COL_IBGE_NOME = 'NM_MUN';
var COL_IBGE_UF = 'SIGLA_UF';

// Resolução da agregação (m). 250 = resolução nativa do SoilGrids; 500 roda mais rápido.
var ESCALA = 250;

// MapBiomas Solo Coleção 3 (caminhos da página oficial de download).
var MB_DIR = 'projects/mapbiomas-public/assets/brazil/soil/collection3/';
var MB_CARBONO = MB_DIR + 'mapbiomas_brazil_collection3_soil_carbon_v1';
var MB_ARGILA = MB_DIR + 'mapbiomas_brazil_collection3_soil_clay_fraction_v1';
// Bandas a usar. null = automático: carbono -> última banda (ano mais recente);
// argila -> duas primeiras bandas (camadas 0-10 e 10-20 cm). Confira no Console.
var MB_BANDA_CARBONO = null;           // ex.: 'organic_carbon_stock_2024'
var MB_BANDAS_ARGILA = null;           // ex.: ['clay_000_010cm', 'clay_010_020cm']

// ===================================================================== LIMITES MUNICIPAIS
var municipios, propCodigo, propNome, propUf;
if (ASSET_IBGE) {
  municipios = ee.FeatureCollection(ASSET_IBGE);
  propCodigo = COL_IBGE_CODIGO; propNome = COL_IBGE_NOME; propUf = COL_IBGE_UF;
} else {
  municipios = ee.FeatureCollection('FAO/GAUL/2015/level2')
    .filter(ee.Filter.eq('ADM0_NAME', 'Brazil'));
  propCodigo = 'ADM2_CODE'; propNome = 'ADM2_NAME'; propUf = 'ADM1_NAME';
}
municipios = municipios.map(function (f) {
  return ee.Feature(f.geometry(), {
    codigo: f.get(propCodigo), municipio: f.get(propNome), uf: f.get(propUf),
    fonte_limites: ASSET_IBGE ? 'IBGE' : 'FAO GAUL 2015'
  });
});
print('Municípios encontrados:', municipios.size());

// ===================================================================== SOILGRIDS 2.0 (0-20 cm)
// Média ponderada por espessura: 0-5 cm (5), 5-15 cm (10) e 5 cm da camada 15-30 cm.
function sg020(nome) {
  var img = ee.Image('projects/soilgrids-isric/' + nome + '_mean');
  return img.select(nome + '_0-5cm_mean').multiply(5)
    .add(img.select(nome + '_5-15cm_mean').multiply(10))
    .add(img.select(nome + '_15-30cm_mean').multiply(5))
    .divide(20);
}
var soilgrids = ee.Image.cat([
  sg020('phh2o').divide(10).rename('ph_sg_0_20'),          // pH x10 -> pH
  sg020('clay').divide(10).rename('argila_sg_pct_0_20'),   // g/kg -> %
  sg020('soc').divide(10).rename('corg_sg_gkg_0_20'),      // dg/kg -> g/kg
  sg020('cec').divide(10).rename('ctc_sg_cmolc_0_20'),     // mmol(c)/kg -> cmol(c)/kg
  sg020('bdod').divide(100).rename('densidade_sg_0_20')    // cg/cm3 -> g/cm3
]);

// ===================================================================== MAPBIOMAS SOLO COLEÇÃO 3
function comoImagem(id) {
  var tipo = ee.data.getAsset(id).type;  // 'IMAGE' ou 'IMAGE_COLLECTION'
  return (tipo === 'IMAGE_COLLECTION') ? ee.ImageCollection(id).toBands() : ee.Image(id);
}
var mbCarbono = comoImagem(MB_CARBONO);
var mbArgila = comoImagem(MB_ARGILA);
var bandasCarbono = mbCarbono.bandNames().getInfo();
var bandasArgila = mbArgila.bandNames().getInfo();
print('MapBiomas carbono — bandas:', bandasCarbono);
print('MapBiomas argila — bandas:', bandasArgila);

var bandaC = MB_BANDA_CARBONO || bandasCarbono[bandasCarbono.length - 1];
var bandasA = MB_BANDAS_ARGILA || bandasArgila.slice(0, Math.min(2, bandasArgila.length));
print('Usando carbono:', bandaC, '| argila:', bandasA);

var mapbiomas = ee.Image.cat([
  mbCarbono.select(bandaC).rename('cos_mb_t_ha_0_30'),
  mbArgila.select(bandasA).reduce(ee.Reducer.mean()).rename('argila_mb_bruto_0_20')
]);

// ===================================================================== MÉDIAS POR MUNICÍPIO
var pilha = soilgrids.addBands(mapbiomas);

var resultado = pilha.reduceRegions({
  collection: municipios,
  reducer: ee.Reducer.mean(),
  scale: ESCALA,
  tileScale: 8
}).map(function (f) {
  return f.setGeometry(null).set('ano_carbono_mb', bandaC);
});

print('Amostra (5 municípios):', resultado.limit(5));

Export.table.toDrive({
  collection: resultado,
  description: 'solos_por_municipio_BR',
  folder: 'BioCredito_Agro',
  fileNamePrefix: 'solos_por_municipio_BR',
  fileFormat: 'CSV',
  selectors: ['codigo', 'uf', 'municipio', 'fonte_limites',
              'ph_sg_0_20', 'argila_sg_pct_0_20', 'corg_sg_gkg_0_20', 'ctc_sg_cmolc_0_20',
              'densidade_sg_0_20', 'cos_mb_t_ha_0_30', 'argila_mb_bruto_0_20',
              'ano_carbono_mb']
});

// ===================================================================== MAPA DE CONFERÊNCIA
Map.setCenter(-51, -15, 4);
Map.addLayer(soilgrids.select('ph_sg_0_20'), {min: 4.5, max: 7, palette: ['d7191c', 'ffffbf', '1a9641']},
             'pH 0-20 cm (SoilGrids)');
Map.addLayer(mapbiomas.select('cos_mb_t_ha_0_30'), {min: 0, max: 80, palette: ['ffffe5', 'fe9929', '662506']},
             'Estoque de C 0-30 cm (MapBiomas)', false);
Map.addLayer(municipios.style({color: '555555', fillColor: '00000000', width: 0.3}), {}, 'Municípios', false);

/*
 * COLUNAS DE SAÍDA
 *   codigo                código do município (IBGE, ou GAUL se ASSET_IBGE = null)
 *   uf, municipio         nomes (GAUL vem sem acentos em alguns casos; o app faz a correspondência)
 *   ph_sg_0_20            pH em água, 0-20 cm (SoilGrids)
 *   argila_sg_pct_0_20    argila, %, 0-20 cm (SoilGrids)
 *   corg_sg_gkg_0_20      carbono orgânico, g/kg, 0-20 cm (SoilGrids)
 *   ctc_sg_cmolc_0_20     CTC a pH 7, cmolc/kg, 0-20 cm (SoilGrids)
 *   densidade_sg_0_20     densidade do solo, g/cm3, 0-20 cm (SoilGrids)
 *   cos_mb_t_ha_0_30      estoque de carbono orgânico, t/ha, 0-30 cm, ano mais recente (MapBiomas)
 *   argila_mb_bruto_0_20  argila do MapBiomas na unidade original (conferida no app)
 *   ano_carbono_mb        banda/ano do carbono do MapBiomas usado
 *   (célula vazia = município sem dado naquela base)
 *
 * Observação: nenhuma das duas bases traz saturação por bases (V%). O app estima o V% a
 * partir do pH com uma relação calibrada nos perfis do BDsolos e marca a confiança como
 * "média" ou "baixa" nesses municípios.
 */
