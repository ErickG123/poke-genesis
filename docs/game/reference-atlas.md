# Atlas de referência — FireRed

Este documento contém apenas fatos da fonte de referência citada. Não é atlas observado e não foi entregue ao agente.
A compatibilidade com a ROM local permanece **não verificada**.

- Catálogo: `firered-en-source-initial-v1`
- Fonte: [pret-pokefirered](https://github.com/pret/pokefirered)
- Commit: `ce6406d8c2eaf46d543c8a2606de0c3cb1951982`
- Licença declarada no metadata do GitHub: `not_declared`
- Denominadores: desconhecidos, salvo documentação futura compatível.

## Entradas curadas

| Categoria | ID | Status na fonte | Fatos curados | Evidência | Compatibilidade |
|---|---|---|---|---|---|
| maps | `MAP_PALLET_TOWN` | VERIFIED | display_name=PalletTown; map_type=MAP_TYPE_TOWN | [data/maps/PalletTown/map.json:509–536](https://github.com/pret/pokefirered/blob/ce6406d8c2eaf46d543c8a2606de0c3cb1951982/data/maps/PalletTown/map.json) | source_profile_only |
| maps | `MAP_ROUTE1` | VERIFIED | display_name=Route1; map_type=MAP_TYPE_ROUTE | [data/maps/Route1/map.json:312–339](https://github.com/pret/pokefirered/blob/ce6406d8c2eaf46d543c8a2606de0c3cb1951982/data/maps/Route1/map.json) | source_profile_only |
| maps | `MAP_VIRIDIAN_CITY` | VERIFIED | display_name=ViridianCity; map_type=MAP_TYPE_TOWN | [data/maps/ViridianCity/map.json:734–761](https://github.com/pret/pokefirered/blob/ce6406d8c2eaf46d543c8a2606de0c3cb1951982/data/maps/ViridianCity/map.json) | source_profile_only |
| map_connections | `MAP_PALLET_TOWN:up:MAP_ROUTE1` | VERIFIED | direction=up; from_map=MAP_PALLET_TOWN; to_map=MAP_ROUTE1 | [data/maps/PalletTown/map.json:538–560](https://github.com/pret/pokefirered/blob/ce6406d8c2eaf46d543c8a2606de0c3cb1951982/data/maps/PalletTown/map.json) | source_profile_only |
| map_connections | `MAP_ROUTE1:up:MAP_VIRIDIAN_CITY` | VERIFIED | direction=up; from_map=MAP_ROUTE1; to_map=MAP_VIRIDIAN_CITY | [data/maps/Route1/map.json:341–363](https://github.com/pret/pokefirered/blob/ce6406d8c2eaf46d543c8a2606de0c3cb1951982/data/maps/Route1/map.json) | source_profile_only |
| map_connections | `MAP_ROUTE1:down:MAP_PALLET_TOWN` | VERIFIED | direction=down; from_map=MAP_ROUTE1; to_map=MAP_PALLET_TOWN | [data/maps/Route1/map.json:341–363](https://github.com/pret/pokefirered/blob/ce6406d8c2eaf46d543c8a2606de0c3cb1951982/data/maps/Route1/map.json) | source_profile_only |
| map_connections | `MAP_VIRIDIAN_CITY:down:MAP_ROUTE1` | VERIFIED | direction=down; from_map=MAP_VIRIDIAN_CITY; to_map=MAP_ROUTE1 | [data/maps/ViridianCity/map.json:763–794](https://github.com/pret/pokefirered/blob/ce6406d8c2eaf46d543c8a2606de0c3cb1951982/data/maps/ViridianCity/map.json) | source_profile_only |

## Lacunas

Tiles/geometria, layouts completos, warps internos, NPCs/scripts, encontros, espécies, itens, trainers, quests, UI, mecânicas e limites permanecem sem cobertura inicial. O catálogo lista esses denominadores como unknown; ausência de entrada não significa ausência no jogo.
