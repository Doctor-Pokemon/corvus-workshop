"""pokegra slot -> Pokemon Essentials 'Generation 9 Pack' picture name (EeveeExpo resource 1101; local copy private/gen9-pack/pack.rar, git-ignored).
Slots follow hg-engine's data/graphics/pokegra.mk numbering (species slot = dex + 50 above 493; form slots from 1076 up). Only slots whose picture was a Bulbasaur placeholder in ROM 0309 are listed (scan: raw front bitmap == Bulbasaur's).
NOT listed on purpose: slots 539-543 (blank unused species slots) and the 34 Gigantamax slots 1393-1426 (the pack has no Gigantamax art; no Dynamax in this game)."""
SPECIES = {983: 'NACLSTACK', 996: 'BRAMBLIN', 997: 'BRAMBLEGHAST', 1039: 'SANDYSHOCKS', 1042: 'IRONHANDS', 1060: 'IRONLEAVES',
           1065: 'MUNKIDORI', 1073: 'IRONCROWN', 1074: 'TERAPAGOS'}
FORMS = {
    1391: 'TERAPAGOS_1', 1392: 'TERAPAGOS_2',                                    # Terastal / Stellar (not placeholders in 0309: they carry the owner's drawings, replaced by the pack's pictures with real back + shiny)
    1150: 'LURANTIS',                                                            # lurantis_large: no large picture in the pack
    1175: 'PIKACHU_2',                                                           # cosplay (the pack's costume pictures are not labelled: best guess)
    1181: 'PIKACHU_8', 1182: 'PIKACHU_9', 1183: 'PIKACHU_10', 1184: 'PIKACHU_11', 1185: 'PIKACHU_12', 1186: 'PIKACHU_13', 1187: 'PIKACHU_14', 1188: 'PIKACHU_15',   # original, hoenn, sinnoh, unova, kalos, alola, partner, world caps (order of the pack's numbering: guess)
    1195: 'DIALGA_1', 1196: 'PALKIA_1',
    1218: 'GRENINJA', 1219: 'GRENINJA_2',                                        # battle bond (no own picture in the pack: the base), ash
    1288: 'MINIOR_7', 1289: 'MINIOR_8', 1290: 'MINIOR_9', 1291: 'MINIOR_10', 1292: 'MINIOR_11', 1293: 'MINIOR_12', 1294: 'MINIOR_13',   # cores red .. violet
    1296: 'NECROZMA_1', 1298: 'NECROZMA_3', 1299: 'NECROZMA_4',                  # dusk mane, ultra (two slots, the pack has two ultra pictures)
    1303: 'CRAMORANT_1', 1304: 'CRAMORANT_2',
    1314: 'ALCREMIE', 1315: 'ALCREMIE',                                          # filler slots
    1318: 'ZACIAN_1', 1319: 'ZAMAZENTA_1', 1320: 'ETERNATUS', 1322: 'ZARUDE_1', 1323: 'CALYREX_1', 1324: 'CALYREX_2',
    1340: 'AVALUGG_1', 1346: 'AVALUGG_1',
    1362: 'GIMMIGHOUL_1',
    1368: 'REVAVROOM', 1369: 'REVAVROOM', 1370: 'REVAVROOM', 1371: 'REVAVROOM', 1372: 'REVAVROOM',     # the pack has one Revavroom picture for all five Starmobile forms
    1449: 'CHANDELURE_1', 1451: 'CHESNAUGHT_1', 1454: 'PYROAR_1', 1455: 'FLOETTE_6', 1456: 'MEOWSTIC_2', 1457: 'MEOWSTIC_3', 1458: 'MALAMAR_1',
    1463: 'CRABOMINABLE_1', 1464: 'GOLISOPOD_1', 1467: 'MAGEARNA_3', 1470: 'SCOVILLAIN_1', 1471: 'GLIMMORA_1',
    1472: 'TATSUGIRI_3', 1473: 'TATSUGIRI_4', 1474: 'TATSUGIRI_5', 1475: 'BAXCALIBUR_1',
}
MAP = {**SPECIES, **FORMS}
FOLDERS = ('Front', 'Front shiny', 'Back', 'Back shiny')
